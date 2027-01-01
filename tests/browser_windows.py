"""Optional Windows Chromium/Edge checks using invented files and the real app.

Run only on Windows with the pinned optional browser requirements installed.
FileChooser events are handled by automation; native Open/Save dialog clicks
are deliberately not claimed. All artifacts contain invented evidence only.
"""
import argparse
import copy
import hashlib
import json
import os
import platform
import re
import sys
import tempfile
import traceback
import zipfile
from pathlib import Path
from urllib.parse import unquote, urlsplit

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from browser_fixture import running_fixture
from test_evidence_packet import SUBJECT, OTHER


def choose_file(page, control, path):
    with page.expect_file_chooser() as pending:control.click()
    pending.value.set_files([] if path is None else str(path))


def save_download(page, control, path):
    with page.expect_download() as pending:control.click()
    download=pending.value
    if download.failure() is not None:raise AssertionError('Browser download failed: '+str(download.failure()))
    download.save_as(path)
    if not path.is_file() or not path.stat().st_size:raise AssertionError('Browser did not save a completed file')
    return download.suggested_filename


def check_packet(path, notes, originals):
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None
        manifest=json.loads(archive.read('manifest.json'))
        assert set(archive.namelist())==set(manifest['files'])|{'manifest.json'}
        for name,identity in manifest['files'].items():
            raw=archive.read(name)
            assert {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}==identity
            assert Path(name).name==name
        assert archive.read('user_notes.json')==notes
        for name,raw in originals.items():assert archive.read(name)==raw
        assert b'&lt;b&gt;plain text&lt;/b&gt;' in archive.read('packet.html')
        extracted=path.parent/'extracted-évidence';archive.extractall(extracted)
    return extracted,manifest


def exercise(page, fixture, output, report, expect):
    checks=report['checks']
    page.goto(fixture.origin)
    expect(page.get_by_role('button',name='Find parcels',exact=True)).to_be_enabled()
    page.locator('#address').fill('001-2345-678')
    page.get_by_role('button',name='Find parcels',exact=True).click()
    expect(page.locator('#search-results-heading')).to_contain_text('1 match')
    page.locator('#search-results button').click()
    expect(page.locator('#property-identity')).to_have_text('Parcel '+SUBJECT)
    expect(page.locator('.selected-home-label')).to_contain_text(SUBJECT)
    page.locator('#build-selected-report').click()
    expect(page.locator('#workspace')).to_be_visible()
    expect(page.locator('#report-context')).to_contain_text('2026 sales')
    originals={}
    for name in ('Open property report','Read complete JSON audit'):
        href=page.get_by_role('link',name=name,exact=True).get_attribute('href')
        path=fixture.app.file_path(unquote(urlsplit(href).path.removeprefix('/files/')))
        originals[path.name]=path.read_bytes()
    original_context=page.locator('#report-context').inner_text()
    checks.append('map_search_exact_selection_and_report')
    page.get_by_role('button',name='Prepare notes editor',exact=True).click()
    frame=page.frame_locator('#notes-frame')
    expect(frame.locator('#purpose')).to_be_visible()
    purpose='INVENTED Windows browser import 😀 <b>plain text</b>'
    frame.locator('#purpose').fill(purpose)
    frame.get_by_role('button',name='Add observation',exact=True).click()
    frame.locator('#observation-0-taxkey').select_option(OTHER)
    frame.locator('#observation-0-observed_on').fill('2026-12-01')
    frame.locator('#observation-0-time_context').select_option('current')
    frame.locator('#observation-0-reference').fill('INVENTED browser-test reference, page 2')
    frame.locator('#observation-0-statement').fill('INVENTED statement 😀 with <b>plain text</b>.')
    frame.get_by_role('button',name='Check notes',exact=True).click()
    expect(frame.locator('#status')).to_contain_text('Ready to download')
    downloaded=output/'downloaded-notes.json'
    suggested=save_download(page,frame.get_by_role('button',name='Download notes JSON',exact=True),downloaded)
    assert suggested==f'notes_{SUBJECT}_sales_2026.json'
    notes=json.loads(downloaded.read_bytes())
    assert notes['purpose']==purpose and notes['observations'][0]['taxkey']==OTHER
    assert chr(0x1f600) in notes['purpose'] and chr(0x1f600) in notes['observations'][0]['statement']
    expect(frame.locator('#save-state')).to_contain_text('unconfirmed changes')
    assert frame.locator('#observations b').count()==0
    report['notes_download']={'bytes':downloaded.stat().st_size,'sha256':hashlib.sha256(downloaded.read_bytes()).hexdigest()}
    checks.append('completed_browser_notes_download_unicode_and_warning')
    bom=output/'import-bom-crlf.json'
    bom.write_bytes(b'\xef\xbb\xbf'+downloaded.read_bytes().replace(b'\n',b'\r\n'))
    control=frame.locator('#import-notes')
    frame.locator('#purpose').fill('INVENTED UNSAVED TEXT TO KEEP')
    choose_file(page,control,bom)
    expect(frame.locator('#replacement')).to_be_visible()
    expect(frame.locator('#purpose')).to_have_value('INVENTED UNSAVED TEXT TO KEEP')
    frame.get_by_role('button',name='Keep editing',exact=True).click()
    expect(frame.locator('#replacement')).to_be_hidden()
    expect(frame.locator('#purpose')).to_have_value('INVENTED UNSAVED TEXT TO KEEP')
    choose_file(page,control,bom)
    expect(frame.locator('#replacement')).to_be_visible()
    frame.get_by_role('button',name='Replace form',exact=True).click()
    expect(frame.locator('#purpose')).to_have_value(purpose)
    expect(frame.locator('#save-state')).to_contain_text('matches the imported notes copy')
    frame.locator('#purpose').fill('INVENTED SECOND SAME-FILE CHECK')
    choose_file(page,control,bom)
    expect(frame.locator('#replacement')).to_be_visible()
    frame.get_by_role('button',name='Replace form',exact=True).click()
    expect(frame.locator('#purpose')).to_have_value(purpose)
    checks.append('file_chooser_import_bom_crlf_keep_replace_and_same_file_repeat')
    frame.locator('#purpose').fill('INVENTED EMPTY SELECTION MUST KEEP THIS')
    choose_file(page,control,None)
    expect(frame.locator('#purpose')).to_have_value('INVENTED EMPTY SELECTION MUST KEEP THIS')
    expect(frame.locator('#replacement')).to_be_hidden()
    choose_file(page,control,bom)
    expect(frame.locator('#replacement')).to_be_visible()
    frame.get_by_role('button',name='Replace form',exact=True).click()
    expect(frame.locator('#purpose')).to_have_value(purpose)
    checks.append('automated_empty_file_selection_preserves_notes')
    invalids={'malformed':b'{bad','oversize':b' '*(2*1024*1024+1)}
    for name,field,value in [('wrong-subject','subject_taxkey','9999999999'),('wrong-year','sales_year',2025)]:
        wrong=copy.deepcopy(notes);wrong[field]=value;wrong['purpose']='UNEXPECTED REPLACEMENT'
        invalids[name]=json.dumps(wrong).encode('utf-8')
    excluded=copy.deepcopy(notes);excluded['observations'][0]['taxkey']='9999999999'
    invalids['excluded-parcel']=json.dumps(excluded).encode('utf-8')
    invalids['invalid-utf8']=json.dumps(notes,ensure_ascii=False).encode('utf-8').replace(b'INVENTED',b'INVENTED\xff',1)
    for name,raw in invalids.items():
        path=output/(name+'.json');path.write_bytes(raw)
        frame.locator('#purpose').fill('INVENTED RESET ERROR DISPLAY');frame.locator('#purpose').fill(purpose)
        expect(frame.locator('#errors')).to_be_hidden()
        choose_file(page,control,path)
        expect(frame.locator('#errors')).to_be_visible()
        expect(frame.locator('#status')).to_have_text('Import rejected; current form kept.')
        expect(frame.locator('#purpose')).to_have_value(purpose)
        expect(frame.locator('#replacement')).to_be_hidden()
        checks.append('rejected_'+name.replace('-','_')+'_preserves_notes')
    choose_file(page,page.locator('#packet-notes'),bom)
    expect(page.locator('#notes-selection')).to_contain_text('import-bom-crlf.json')
    page.get_by_role('button',name='Build evidence packet',exact=True).click()
    expect(page.locator('#packet-result')).to_contain_text('Download packet ZIP')
    packet_link=page.get_by_role('link',name='Download packet ZIP',exact=True)
    packet_href=packet_link.get_attribute('href')
    packet=output/'browser-downloaded-packet.zip'
    assert save_download(page,packet_link,packet)=='packet.zip'
    extracted,manifest=check_packet(packet,bom.read_bytes(),originals)
    report['packet_download']={'bytes':packet.stat().st_size,'sha256':hashlib.sha256(packet.read_bytes()).hexdigest(),
                               'manifest_files':len(manifest['files'])}
    packet_page=page.context.new_page()
    packet_page.goto((extracted/'packet.html').as_uri())
    expect(packet_page.locator('.purpose')).to_contain_text(purpose)
    expect(packet_page.locator('[aria-labelledby="notes-title"]')).to_contain_text(notes['observations'][0]['statement'])
    assert packet_page.locator('.purpose b').count()==0
    assert packet_page.locator('[aria-labelledby="notes-title"] b').count()==0
    packet_page.get_by_role('link',name='Full property report',exact=True).click()
    expect(packet_page).to_have_url(re.compile(r'property_'+SUBJECT+r'_sales_2026\.html$'))
    assert packet_page.locator('h1').count()==1
    packet_page.close()
    checks.append('completed_browser_zip_exact_notes_manifest_and_extracted_relative_link')
    packets_before=set((fixture.app.output/'packets').iterdir())
    choose_file(page,page.locator('#packet-notes'),output/'wrong-subject.json')
    page.get_by_role('button',name='Build evidence packet',exact=True).click()
    expect(page.locator('#status')).to_contain_text('Notes belong to another parcel or sales year')
    assert packet_link.get_attribute('href')==packet_href
    assert set((fixture.app.output/'packets').iterdir())==packets_before
    checks.append('rejected_packet_file_preserves_previous_packet')
    for width in (390,320):
        page.set_viewport_size({'width':width,'height':844})
        assert page.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth')
        assert frame.locator('#purpose').input_value()==purpose
        page.screenshot(path=output/f'phone-{width}.png',full_page=True)
    page.set_viewport_size({'width':1280,'height':800})
    checks.append('phone_390_320_containment_and_note_preservation')
    page.locator('#address').fill('001-2345-679')
    page.get_by_role('button',name='Find parcels',exact=True).click()
    expect(page.locator('#search-results button')).to_be_visible()
    page.locator('#search-results button').click()
    expect(page.locator('#report-switch')).to_be_visible()
    page.get_by_role('button',name='Keep current report',exact=True).click()
    expect(frame.locator('#purpose')).to_have_value(purpose)
    expect(page.locator('#report-context')).to_have_text(original_context)
    checks.append('browser_property_switch_cancel_preserves_editor_and_packet_inputs')
    for name,raw in originals.items():
        matches=list((fixture.app.output/'reports').glob('*/'+name))
        assert len(matches)==1 and matches[0].read_bytes()==raw
    page.screenshot(path=output/'desktop.png',full_page=True)


def run(browser_channel,output):
    output.mkdir(parents=True,exist_ok=False)
    result={'status':'failed','platform':platform.platform(),'python':platform.python_version(),
            'browser_channel':browser_channel,'headless':True,'commit':os.environ.get('GITHUB_SHA'),
            'native_os_dialogs_verified':False,'fixture':'invented evidence only','checks':[]}
    context=page=None
    try:
        from playwright.sync_api import sync_playwright,expect
        with tempfile.TemporaryDirectory(prefix='red-line-win-browser-') as folder, running_fixture(Path(folder)) as fixture:
            with sync_playwright() as automation:
                browser=automation.chromium.launch(channel=browser_channel,headless=True)
                result['browser_version']=browser.version
                context=browser.new_context(accept_downloads=True,viewport={'width':1280,'height':800})
                context.set_default_timeout(15000);context.tracing.start(screenshots=True,snapshots=True,sources=True)
                blocked=[];errors=[]
                def route(request):
                    url=request.request.url
                    if url.startswith(fixture.origin+'/') or urlsplit(url).scheme in {'file','blob','data'}:request.continue_()
                    else:blocked.append(url);request.abort()
                context.route('**/*',route)
                page=context.new_page();page.on('pageerror',lambda error:errors.append(str(error)))
                try:
                    exercise(page,fixture,output,result,expect)
                    assert not blocked,blocked
                    assert not errors,errors
                    result['status']='passed'
                finally:
                    result['blocked_external_requests']=blocked;result['page_errors']=errors
                    if result['status']!='passed':
                        try:page.screenshot(path=output/'failure.png',full_page=True)
                        except Exception:pass
                    context.tracing.stop(path=output/'trace.zip');context.close();browser.close()
    except Exception:
        result['error']=traceback.format_exc()
    finally:
        (output/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0 if result['status']=='passed' else 1


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--browser',choices=('chromium','msedge'),required=True)
    parser.add_argument('--output-dir',type=Path,required=True)
    args=parser.parse_args()
    if platform.system()!='Windows':parser.error('Run this Windows browser check on a Windows runner')
    return run(args.browser,args.output_dir.resolve())


if __name__=='__main__':raise SystemExit(main())
