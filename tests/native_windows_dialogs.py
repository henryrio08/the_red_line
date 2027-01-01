"""Exercise real Windows file dialogs in an owned, headed browser profile.

No FileChooser.set_files, Download.save_as or headless fallback is used.
Native clicks cancel/select files and save real JSON/ZIP downloads.
All browser state, files and screenshots belong to an invented test fixture.
"""
import argparse
import copy
import hashlib
import json
import os
import platform
import re
import socket
import subprocess
import sys
import tempfile
import time
import traceback
from contextlib import closing
from pathlib import Path
from threading import Thread
from urllib.parse import unquote, urlsplit

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from browser_fixture import running_fixture
from browser_windows import check_packet
from test_evidence_packet import SUBJECT, OTHER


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
            assert title==('Save As' if download else 'Open'),repr(title)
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
                assert path.resolve().is_relative_to(output.resolve()),'Only invented artifact paths may be selected'
                assert path.is_file() if not download else not path.exists(),'Unexpected source or destination'
                # pywinauto 0.6.9 sizes its edit buffer by Python characters;
                # a supplementary Unicode character needs two Windows UTF-16 units.
                # Let pywin32 marshal the full Unicode string, then read it back.
                import win32con,win32gui
                edit=dialog.child_window(control_id=1001 if download else 1148,class_name='Edit').wrapper_object()
                edit.select()
                win32gui.SendMessage(edit.handle,win32con.EM_REPLACESEL,True,str(path))
                entered=edit.text_block()  # WM_GETTEXT reads an Edit in another process.
                record['filename_entered']=entered
                (output/(name+'-controls.json')).write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
                assert entered==str(path),'Native filename field differs from the intended path: '+repr(entered)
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


def exercise(page, fixture, output, result, pid, expect):
    """Use app controls, native file dialogs and completed filesystem bytes."""
    events=result['native_dialog_events'];checks=result['checks']
    def choose(control,path,name):
        events.append(native_action(pid,output,name,lambda:control.click(no_wait_after=True),action='select',path=path))
    def save(control,path,name):
        events.append(native_action(pid,output,name,lambda:control.click(no_wait_after=True),action='save',path=path,download=True))
        deadline=time.monotonic()+15;previous=None
        while True:
            raw=path.read_bytes() if path.is_file() else None
            if raw and raw==previous and not Path(str(path)+'.crdownload').exists():break
            if time.monotonic()>=deadline:raise TimeoutError('Native Save As did not complete the chosen file; found '+repr([p.name for p in path.parent.iterdir()]))
            previous=raw;time.sleep(.3)
        return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
    page.goto(fixture.origin)
    page.locator('#address').fill('001-2345-678')
    page.get_by_role('button',name='Find parcels',exact=True).click()
    expect(page.locator('#search-results button')).to_be_visible()
    page.locator('#search-results button').click()
    page.locator('#build-selected-report').click()
    expect(page.locator('#workspace')).to_be_visible()
    originals={}
    for name in ('Open property report','Read complete JSON audit'):
        href=page.get_by_role('link',name=name,exact=True).get_attribute('href')
        path=fixture.app.file_path(unquote(urlsplit(href).path.removeprefix('/files/')))
        originals[path.name]=path.read_bytes()
    page.get_by_role('button',name='Prepare notes editor',exact=True).click()
    frame=page.frame_locator('#notes-frame')
    purpose='INVENTED native Windows notes 😀 <b>plain text</b>'
    frame.locator('#purpose').fill(purpose)
    frame.get_by_role('button',name='Add observation',exact=True).click()
    frame.locator('#observation-0-taxkey').select_option(OTHER)
    frame.locator('#observation-0-observed_on').fill('2026-12-01')
    frame.locator('#observation-0-time_context').select_option('current')
    frame.locator('#observation-0-reference').fill('INVENTED native check, page 2')
    frame.locator('#observation-0-statement').fill('INVENTED statement 😀 <b>plain text</b>.')
    control=frame.locator('#import-notes')
    events.append(native_action(pid,output,'open-cancel',lambda:control.click(no_wait_after=True)))
    expect(frame.locator('#purpose')).to_have_value(purpose)
    expect(frame.locator('#replacement')).to_be_hidden()
    checks.append('native_open_cancel_preserves_notes')
    download=frame.locator('#download-notes')
    saves=output/'native-saves'
    downloaded=saves/'évidence notes 😀.json'
    result['notes_download']=save(download,downloaded,'save-notes')
    notes=json.loads(downloaded.read_bytes())
    assert notes['purpose']==purpose and notes['observations'][0]['taxkey']==OTHER
    assert '😀' in notes['observations'][0]['statement']
    expect(frame.locator('#save-state')).to_contain_text('unconfirmed changes')
    checks.append('native_save_as_completed_unicode_notes_and_warning')
    bom=output/'import évidence 😀.json'
    bom.write_bytes(b'\xef\xbb\xbf'+downloaded.read_bytes().replace(b'\n',b'\r\n'))
    frame.locator('#purpose').fill('INVENTED UNSAVED TEXT TO KEEP')
    choose(control,bom,'open-keep')
    expect(frame.locator('#replacement')).to_be_visible()
    frame.get_by_role('button',name='Keep editing',exact=True).click()
    expect(frame.locator('#purpose')).to_have_value('INVENTED UNSAVED TEXT TO KEEP')
    for name in ('open-replace','open-repeat'):
        frame.locator('#purpose').fill('INVENTED SAME FILE CHECK')
        choose(control,bom,name)
        expect(frame.locator('#replacement')).to_be_visible()
        frame.get_by_role('button',name='Replace form',exact=True).click()
        expect(frame.locator('#purpose')).to_have_value(purpose)
        expect(frame.locator('#save-state')).to_contain_text('matches the imported notes copy')
    checks.append('native_open_unicode_bom_crlf_keep_replace_and_same_file_repeat')
    invalids={'malformed':b'{bad','oversize':b' '*(2*1024*1024+1)}
    for name,field,value in [('wrong-subject','subject_taxkey','9999999999'),('wrong-year','sales_year',2025)]:
        wrong=copy.deepcopy(notes);wrong[field]=value;wrong['purpose']='UNEXPECTED REPLACEMENT'
        invalids[name]=json.dumps(wrong).encode('utf-8')
    excluded=copy.deepcopy(notes);excluded['observations'][0]['taxkey']='9999999999'
    invalids['excluded-parcel']=json.dumps(excluded).encode('utf-8')
    invalids['invalid-utf8']=json.dumps(notes,ensure_ascii=False).encode('utf-8').replace(b'INVENTED',b'INVENTED\xff',1)
    for name,raw in invalids.items():
        path=output/(name+'.json');path.write_bytes(raw)
        frame.locator('#purpose').fill('INVENTED RESET ERROR');frame.locator('#purpose').fill(purpose)
        expect(frame.locator('#errors')).to_be_hidden()
        choose(control,path,'open-'+name)
        expect(frame.locator('#status')).to_have_text('Import rejected; current form kept.')
        expect(frame.locator('#purpose')).to_have_value(purpose)
        expect(frame.locator('#replacement')).to_be_hidden()
        checks.append('native_open_rejected_'+name.replace('-','_')+'_preserves_notes')
    choose(page.locator('#packet-notes'),bom,'open-packet-notes')
    expect(page.locator('#notes-selection')).to_contain_text(bom.name)
    page.get_by_role('button',name='Build evidence packet',exact=True).click()
    link=page.get_by_role('link',name='Download packet ZIP',exact=True)
    expect(link).to_be_visible();packet_href=link.get_attribute('href')
    packet=saves/'évidence packet 😀.zip'
    result['packet_download']=save(link,packet,'save-packet')
    extracted,manifest=check_packet(packet,bom.read_bytes(),originals)
    result['packet_download']['manifest_files']=len(manifest['files'])
    packet_page=page.context.new_page()
    packet_page.goto((extracted/'packet.html').as_uri())
    expect(packet_page.locator('.purpose')).to_contain_text(purpose)
    expect(packet_page.locator('[aria-labelledby="notes-title"]')).to_contain_text(notes['observations'][0]['statement'])
    assert packet_page.locator('.purpose b').count()==0
    packet_page.get_by_role('link',name='Full property report',exact=True).click()
    expect(packet_page).to_have_url(re.compile(r'property_'+SUBJECT+r'_sales_2026\.html$'))
    packet_page.close()
    checks.append('native_save_as_completed_zip_exact_bytes_manifest_and_extracted_link')
    before=set((fixture.app.output/'packets').iterdir())
    choose(page.locator('#packet-notes'),output/'wrong-subject.json','open-rejected-packet')
    expect(page.locator('#notes-selection')).to_contain_text('wrong-subject.json')
    page.get_by_role('button',name='Build evidence packet',exact=True).click()
    expect(page.locator('#status')).to_contain_text('Notes belong to another parcel or sales year')
    assert link.get_attribute('href')==packet_href
    assert set((fixture.app.output/'packets').iterdir())==before
    for name,raw in originals.items():
        matches=list((fixture.app.output/'reports').glob('*/'+name))
        assert len(matches)==1 and matches[0].read_bytes()==raw
    assert set(saves.iterdir())=={downloaded,packet,extracted}
    checks.append('native_wrong_context_packet_keeps_previous_packet_and_originals')
    # Edge can retain an unfinished .crdownload after native cancellation.
    # Run this last, distinguish partial browser state from a completed save,
    # and let shutdown of the owned browser clean up its pending transfer.
    frame.locator('#purpose').fill(purpose+' INVENTED UNSAVED CANCELLATION CHECK')
    events.append(native_action(pid,output,'save-as-cancel',lambda:download.click(no_wait_after=True),download=True))
    expect(frame.locator('#purpose')).to_have_value(purpose+' INVENTED UNSAVED CANCELLATION CHECK')
    expect(frame.locator('#save-state')).to_contain_text('unconfirmed changes')
    time.sleep(.5)
    completed={path for path in saves.iterdir() if path.is_file() and path.suffix!='.crdownload'}
    assert completed=={downloaded,packet},'Cancel unexpectedly produced a completed file'
    result['cancelled_download_partials']=[{'name':path.name,'bytes':path.stat().st_size}
                                         for path in saves.glob('*.crdownload')]
    checks.append('native_save_as_cancel_preserves_notes_and_creates_no_completed_file')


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
                    exercise(page,fixture,output,result,process.pid,expect)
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
