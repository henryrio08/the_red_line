"""Download selected public monthly XML after the operator accepts DOR's agreement in the browser."""

import argparse
import asyncio
import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from hmda import PROJECT_ROOT
from import_retr import DEFAULT_RETR
from import_retr_monthly import SOURCE_URL, import_monthly, read_monthly, recording_month


RAW_ROOT = PROJECT_ROOT/'data/raw/retr_monthly'
SAVE_SECONDS = 600
MONTH_NAMES = ('January','February','March','April','May','June',
               'July','August','September','October','November','December')


async def download_month(page, month, raw_root=RAW_ROOT, selected_root=DEFAULT_RETR):
    """Use verified public controls; validate a completed file before archiving and importing it."""
    recording_month(month,datetime.now(timezone.utc).date())
    location = urlsplit(page.url)
    if location.scheme != 'https' or location.netloc != 'tap.revenue.wi.gov' or location.path != '/mta/_/':
        raise ValueError('The browser is not at the expected public DOR tool')
    year = page.locator('[id^="vc_Dc-a1-"]').filter(
        has=page.get_by_role('heading',name=month[:4],exact=True))
    if await year.count() != 1:
        raise ValueError('Requested year is not uniquely available in the historical tool')
    link = year.get_by_role('link',name=MONTH_NAMES[int(month[4:])-1],exact=True)
    if await link.count() != 1:
        raise ValueError('Requested month is not available; no file was downloaded')
    await page.get_by_text('XML Report',exact=True).click(timeout=10000)
    if not await page.get_by_role('radio',name='XML Report',exact=True).is_checked():
        raise ValueError('XML report selection could not be verified')
    requested = datetime.now(timezone.utc)
    print(f'{month}: requesting the public XML report.',flush=True)
    async with page.expect_download(timeout=30000) as event:
        await link.click(timeout=10000)
    download = await event.value
    filename = f'RETRHistoricalReport{month}.xml'
    try:
        if download.suggested_filename != filename:
            raise ValueError('Unexpected source filename; no historical XML was imported')
        raw_root.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='.retr-download-',dir=raw_root) as directory:
            staging = Path(directory)
            source = staging/filename
            print(f'{month}: download started; allowing up to {SAVE_SECONDS} seconds to save the file.',flush=True)
            try:
                await asyncio.wait_for(download.save_as(str(source)),timeout=SAVE_SECONDS)
            except TimeoutError as error:
                raise ValueError(f'Monthly XML save exceeded {SAVE_SECONDS} seconds; no selected data was published') from error
            if await download.failure():
                raise ValueError('The browser reported a failed monthly download')
            completed = datetime.now(timezone.utc)
            print(f'{month}: download completed; validating the statewide XML.',flush=True)
            _,digest,size,audit = read_monthly(source,month,completed.date())
            acquisition = {'format_version':1,'source_page':SOURCE_URL,'source_filename':filename,
                'requested_at_utc':requested.isoformat(),'download_completed_at_utc':completed.isoformat(),
                'source_xml_sha256':digest,'source_size_bytes':size,'monthly_source_audit':audit,
                'note':'Observed public browser download after operator agreement acceptance; completion is not source publication time or certified completeness.'}
            (staging/'acquisition.json').write_text(json.dumps(acquisition,indent=2,sort_keys=True)+'\n',encoding='utf-8')
            archive = raw_root/(month+'_'+completed.strftime('%Y%m%dT%H%M%S%fZ'))
            staging.rename(archive)
        # Recheck the archived bytes before publishing. A failed import retains the archive for recovery.
        selected,snapshot = import_monthly(archive/filename,month,selected_root)
        print(f'{month}: archived and imported the checked city selection.',flush=True)
        return archive,selected,snapshot
    except BaseException:
        try:await download.cancel()
        except Exception:pass
        raise


async def run_download(month, channel):
    """Open an isolated visible browser and wait for a human to reach the public historical controls."""
    recording_month(month,datetime.now(timezone.utc).date())
    try:
        from playwright.async_api import async_playwright
    except ImportError as error:
        raise ValueError('Install requirements-retr-browser.txt to use the optional browser helper') from error
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(channel=channel,headless=False,timeout=30000)
        try:
            context = await browser.new_context(accept_downloads=True)
            page = await context.new_page()
            await page.goto(SOURCE_URL,wait_until='domcontentloaded',timeout=30000)
            print('Read DOR\'s agreement in the opened browser and decide whether to accept it. '
                  'After you reach Real Estate Historical Data, the selected XML download will start. '
                  'The helper waits up to five minutes; Ctrl+C cancels.')
            await page.get_by_role('heading',name='Real Estate Historical Data',exact=True).wait_for(state='visible',timeout=300000)
            archive,selected,snapshot = await download_month(page,month)
            print(f'{month}: {snapshot["return_count"]} city returns. Download audit: {archive/"acquisition.json"}. Selected data: {selected}')
        except Exception as error:
            raise RuntimeError(f'Public monthly download stopped: {str(error) or type(error).__name__}') from error
        finally:
            await browser.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--month',required=True,help='One completed recording month as YYYYMM')
    parser.add_argument('--browser',choices=('chrome','msedge'),default='chrome',help='Use an already installed Chrome or Edge browser')
    args = parser.parse_args()
    try:
        asyncio.run(run_download(args.month,args.browser))
    except (OSError,ValueError,RuntimeError) as error:
        parser.exit(1,f'Could not complete monthly downloads: {error}\n')
    except KeyboardInterrupt:
        parser.exit(1,'Monthly download cancelled; previously checked selections remain available.\n')


if __name__ == '__main__':main()
