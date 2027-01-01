"""Exercise real Windows file dialogs in an owned, headed browser profile.

No FileChooser.set_files, Download.save_as or headless fallback is used.
The first capability check opens and cancels native Open and Save As dialogs.
All browser state, files and screenshots belong to an invented test fixture.
"""
import argparse
import json
import os
import platform
import socket
import subprocess
import sys
import tempfile
import time
import traceback
from contextlib import closing
from pathlib import Path
from threading import Thread

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from browser_fixture import running_fixture
from test_evidence_packet import SUBJECT


def edge_executable():
    for variable in ('ProgramFiles(x86)','ProgramFiles'):
        path=Path(os.environ.get(variable,''))/'Microsoft/Edge/Application/msedge.exe'
        if path.is_file():return path
    raise RuntimeError('Installed Microsoft Edge was not found')


def ownership(window, browser_pid):
    """Accept only the launched browser, an owned window or its descendant process."""
    import win32con,win32gui,win32process
    handle=window.handle;owners=[];seen=set()
    while handle and handle not in seen:
        seen.add(handle);owners.append(win32process.GetWindowThreadProcessId(handle)[1])
        if owners[-1]==browser_pid:return {'browser_pid':browser_pid,'owner_pids':owners,'relation':'window_owner'}
        handle=win32gui.GetWindow(handle,win32con.GW_OWNER)
    raw=subprocess.check_output(['pwsh','-NoProfile','-Command',
        'Get-CimInstance Win32_Process | Select-Object ProcessId,ParentProcessId | ConvertTo-Json -Compress'],text=True,timeout=8)
    rows=json.loads(raw);rows=rows if isinstance(rows,list) else [rows]
    parents={row['ProcessId']:row['ParentProcessId'] for row in rows}
    chain=[];current=window.process_id()
    while current and current not in chain:
        chain.append(current)
        if current==browser_pid:return {'browser_pid':browser_pid,'owner_pids':owners,'process_chain':chain,'relation':'process_descendant'}
        current=parents.get(current)
    return None


def native_action(pid, output, name, trigger, action='cancel', path=None, download=False):
    """Handle only a visible common dialog owned by this test's browser process."""
    events=[];failures=[]
    def worker():
        import comtypes
        comtypes.CoInitializeEx(0)
        try:
            from pywinauto import Desktop
            deadline=time.monotonic()+20;matches=[];download_panel=None
            while not matches:
                if download and download_panel is None:
                    # Edge asks in its browser panel before presenting Windows Save As.
                    # Scope this real UI click to the exact browser we launched.
                    for browser_window in Desktop(backend='uia').windows(process=pid,visible_only=True):
                        buttons=[button for button in browser_window.descendants(control_type='Button')
                                 if button.window_text()=='Save as' and button.is_visible() and button.is_enabled()]
                        if buttons:
                            assert len(buttons)==1,'Multiple browser Save as buttons need review'
                            button=buttons[0]
                            download_panel={'title':button.window_text(),'browser_pid':pid,'handle':int(browser_window.handle)}
                            button.click_input()
                            break
                for candidate in Desktop(backend='win32').windows(class_name='#32770',visible_only=True):
                    if candidate.window_text() not in ('Open','Save As') or not candidate.is_enabled():continue
                    proof=ownership(candidate,pid)
                    if proof:matches.append((candidate,proof))
                if matches:break
                if time.monotonic()>=deadline:raise TimeoutError('No visible native file dialog belongs to the owned browser')
                time.sleep(.2)
            assert len(matches)==1,'Multiple owned native dialogs need review'
            window,proof=matches[0]
            dialog=Desktop(backend='win32').window(handle=window.handle)
            title=window.window_text()
            assert title in ('Open','Save As'),repr(title)
            controls=[]
            for control in window.descendants()[:150]:
                info=control.element_info
                controls.append({'name':info.name,'type':getattr(info,'control_type',''),'control_id':control.control_id(),
                    'automation_id':getattr(info,'automation_id',''),'class':info.class_name})
            record={'name':name,'action':action,'title':title,'handle':int(window.handle),'pid':window.process_id(),
                    'visible':window.is_visible(),'enabled':window.is_enabled(),'ownership':proof,'controls':controls}
            if download_panel:record['browser_download_panel']=download_panel
            image=window.capture_as_image()
            assert image is not None and any(high>low for low,high in image.convert('RGB').getextrema()),'Native dialog capture was blank'
            image.save(output/(name+'.png'))
            (output/(name+'-controls.json')).write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
            if action=='cancel':dialog.child_window(control_id=2,class_name='Button').click_input()
            else:
                assert path is not None
                dialog.child_window(control_id=1148,class_name='Edit').set_edit_text(str(path))
                dialog.child_window(control_id=1,class_name='Button').click_input()
            dialog.wait_not('visible',timeout=10)
            events.append({key:value for key,value in record.items() if key!='controls'})
        except Exception:
            failures.append(traceback.format_exc())
            try:
                from pywinauto import Desktop
                snapshots={}
                for backend in ('uia','win32'):
                    snapshots[backend]=[]
                    for candidate in Desktop(backend=backend).windows(visible_only=False):
                        if candidate.process_id()==pid or candidate.class_name()=='#32770':
                            snapshots[backend].append({'title':candidate.window_text(),'class':candidate.class_name(),
                                'pid':candidate.process_id(),'handle':int(candidate.handle),'visible':candidate.is_visible(),
                                'enabled':candidate.is_enabled()})
                (output/(name+'-windows.json')).write_text(json.dumps(snapshots,indent=2)+'\n',encoding='utf-8')
                if os.environ.get('GITHUB_ACTIONS')=='true':
                    from PIL import ImageGrab
                    ImageGrab.grab(all_screens=True).save(output/(name+'-runner-desktop.png'))
            except Exception:pass
        finally:comtypes.CoUninitialize()
    thread=Thread(target=worker,daemon=True);thread.start()
    try:trigger()
    finally:thread.join(timeout=35)
    if thread.is_alive():raise RuntimeError('Native dialog worker did not complete')
    if failures:raise AssertionError(failures[0])
    assert len(events)==1
    return events[0]


def run(channel,output):
    output.mkdir(parents=True,exist_ok=False)
    result={'status':'failed','platform':platform.platform(),'python':platform.python_version(),'browser_channel':channel,
            'headless':False,'commit':os.environ.get('GITHUB_SHA'),'fixture':'invented evidence only',
            'native_dialog_events':[],'checks':[],'file_chooser_api_used':False,'download_save_as_api_used':False}
    process=browser=None
    try:
        sys.coinit_flags=0
        from playwright.sync_api import sync_playwright,expect
        with tempfile.TemporaryDirectory(prefix='red-line-native-') as folder, running_fixture(Path(folder)/'fixture') as fixture:
            root=Path(folder);profile=root/'profile';(profile/'Default').mkdir(parents=True)
            saves=output/'native-saves';saves.mkdir()
            preferences={'download':{'prompt_for_download':True,'default_directory':str(saves),'directory_upgrade':True},
                         'savefile':{'default_directory':str(saves)}}
            (profile/'Default/Preferences').write_text(json.dumps(preferences),encoding='utf-8')
            report=fixture.app.create_report({'taxkey':SUBJECT,'sales_year':2026})
            editor=fixture.app.create_editor({'report':report['report']})
            with closing(socket.socket()) as reserved:
                reserved.bind(('127.0.0.1',0));port=reserved.getsockname()[1]
            with sync_playwright() as automation:
                executable=edge_executable() if channel=='msedge' else Path(automation.chromium.executable_path)
                log=(output/'browser-process.log').open('w',encoding='utf-8')
                try:
                    process=subprocess.Popen([str(executable),'--remote-debugging-address=127.0.0.1',f'--remote-debugging-port={port}',
                        '--user-data-dir='+str(profile),'--no-first-run','--no-default-browser-check','about:blank'],stdout=log,stderr=log)
                    endpoint=f'http://127.0.0.1:{port}'
                    deadline=time.monotonic()+20
                    while True:
                        assert process.poll() is None,'Owned browser process exited before connection'
                        try:
                            browser=automation.chromium.connect_over_cdp(endpoint,no_defaults=True,timeout=1500);break
                        except Exception:
                            if time.monotonic()>=deadline:raise
                            time.sleep(.2)
                    result['browser_version']=browser.version;result['browser_pid']=process.pid
                    context=browser.contexts[0];context.set_default_timeout(10000)
                    page=context.pages[0] if context.pages else context.new_page()
                    page.goto(fixture.origin+editor['editor_url'])
                    page.locator('#purpose').fill('INVENTED native dialog preservation check 😀')
                    expect(page.locator('#save-state')).to_contain_text('unconfirmed changes')
                    event=native_action(process.pid,output,'open-cancel',lambda:page.locator('#import-notes').click(no_wait_after=True))
                    result['native_dialog_events'].append(event)
                    expect(page.locator('#purpose')).to_have_value('INVENTED native dialog preservation check 😀')
                    result['checks'].append('native_open_cancel_preserves_notes')
                    event=native_action(process.pid,output,'save-as-cancel',lambda:page.locator('#download-notes').click(no_wait_after=True),download=True)
                    result['native_dialog_events'].append(event)
                    expect(page.locator('#purpose')).to_have_value('INVENTED native dialog preservation check 😀')
                    expect(page.locator('#save-state')).to_contain_text('unconfirmed changes')
                    assert list(saves.iterdir())==[],'Cancel unexpectedly produced a saved file'
                    result['checks'].append('native_save_as_cancel_preserves_notes_and_saves_nothing')
                    result['status']='passed'
                finally:
                    if browser:
                        try:browser.close()
                        except Exception:pass
                    if process:
                        subprocess.run(['taskkill','/PID',str(process.pid),'/T','/F'],capture_output=True,timeout=10)
                        try:process.wait(timeout=5)
                        except subprocess.TimeoutExpired:process.kill();process.wait(timeout=5)
                    log.close()
    except Exception:result['error']=traceback.format_exc()
    (output/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0 if result['status']=='passed' else 1


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--browser',choices=('chromium','msedge'),default='msedge')
    parser.add_argument('--output-dir',type=Path,required=True)
    args=parser.parse_args()
    if platform.system()!='Windows':parser.error('Native dialog checks require a Windows desktop')
    return run(args.browser,args.output_dir.resolve())


if __name__=='__main__':raise SystemExit(main())
