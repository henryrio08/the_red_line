"""Check browser-download publication/failure boundaries without opening a browser or accepting terms."""

import asyncio
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import download_retr_monthly as downloader
from test_retr_import import raw
from test_retr_monthly import november


class FakeDownload:
    suggested_filename='RETRHistoricalReport202611.xml'

    def __init__(self, data):
        self.data,self.cancelled,self.failure_message,self.delay=data,False,None,0

    async def save_as(self,path):
        if self.delay:await asyncio.sleep(self.delay)
        Path(path).write_bytes(self.data)

    async def failure(self):return self.failure_message
    async def cancel(self):self.cancelled=True


class FakeEvent:
    def __init__(self, download):self.download=download
    async def __aenter__(self):return self
    async def __aexit__(self,*args):return False
    @property
    def value(self):
        async def result():return self.download
        return result()


class FakeLocator:
    def __init__(self,page,kind):self.page,self.kind=page,kind
    def filter(self,**kwargs):return self
    def get_by_role(self,role,**kwargs):
        assert role=='link' and kwargs=={'name':'November','exact':True}
        return FakeLocator(self.page,'month')
    async def count(self):return self.page.year_count if self.kind=='year' else self.page.month_count
    async def is_checked(self):return self.page.xml_checked
    async def click(self,**kwargs):
        self.page.clicks.append(self.kind)


class FakePage:
    url='https://tap.revenue.wi.gov/mta/_/#2'

    def __init__(self,download):
        self.download,self.clicks,self.year_count,self.month_count,self.xml_checked=download,[],1,1,True
    def locator(self,selector):
        assert selector=='[id^="vc_Dc-a1-"]'
        return FakeLocator(self,'year')
    def get_by_role(self,role,**kwargs):
        assert (role,kwargs['name']) in [('heading','2026'),('radio','XML Report')]
        return FakeLocator(self,'year' if role=='heading' else 'xml')
    def get_by_text(self,text,**kwargs):
        assert text=='XML Report'
        return FakeLocator(self,'xml')
    def expect_download(self,**kwargs):return FakeEvent(self.download)


class MonthlyDownloadTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.raw_root=self.root/'raw';self.selected=self.root/'selected'
        self.download=FakeDownload(raw(november()));self.page=FakePage(self.download)

    async def fetch(self):
        return await downloader.download_month(self.page,'202611',self.raw_root,self.selected)

    async def test_validated_archive_and_selected_data_share_the_original_identity(self):
        archive,selected,snapshot=await self.fetch()
        audit=json.loads((archive/'acquisition.json').read_bytes())
        self.assertEqual(audit['source_xml_sha256'],snapshot['source_xml_sha256'])
        self.assertEqual(audit['source_size_bytes'],len(self.download.data))
        self.assertEqual((archive/self.download.suggested_filename).read_bytes(),self.download.data)
        self.assertNotIn('PRIVATE',selected.read_text())
        self.assertEqual(self.page.clicks,['xml','month'])
        self.assertNotIn('url',audit)
        self.assertFalse(self.download.cancelled)

    async def test_wrong_filename_cancels_without_archiving_or_importing(self):
        self.download.suggested_filename='../unexpected.csv'
        with self.assertRaisesRegex(ValueError,'filename'):await self.fetch()
        self.assertTrue(self.download.cancelled)
        self.assertFalse(self.selected.exists());self.assertFalse(self.raw_root.exists())

    async def test_invalid_xml_preserves_previous_pointer_and_archive(self):
        archive,_,_=await self.fetch()
        pointer=(self.selected/'latest.json').read_bytes()
        self.download.data=self.download.data[:-20]
        with self.assertRaises(ValueError):await self.fetch()
        self.assertEqual((self.selected/'latest.json').read_bytes(),pointer)
        self.assertEqual(list(self.raw_root.iterdir()),[archive])
        self.assertTrue(self.download.cancelled)

    async def test_unavailable_year_month_or_unchecked_xml_does_not_request_download(self):
        for field,value in [('year_count',0),('year_count',2),('month_count',0),('xml_checked',False)]:
            with self.subTest(field=field,value=value):
                self.page=FakePage(self.download);setattr(self.page,field,value)
                with self.assertRaises(ValueError):await self.fetch()
                self.assertNotIn('month',self.page.clicks)
                self.assertFalse(self.raw_root.exists())

    async def test_failed_and_timed_out_downloads_leave_no_new_selection(self):
        self.download.failure_message='failed'
        with self.assertRaisesRegex(ValueError,'failed monthly'):await self.fetch()
        self.assertFalse(self.selected.exists());self.assertEqual(list(self.raw_root.iterdir()),[])
        self.download.failure_message=None;self.download.delay=.05
        with patch.object(downloader,'SAVE_SECONDS',.001):
            with self.assertRaisesRegex(ValueError,'save exceeded.*no selected data was published'):await self.fetch()
        self.assertTrue(self.download.cancelled)
        self.assertFalse(self.selected.exists());self.assertEqual(list(self.raw_root.iterdir()),[])

    async def test_other_origins_and_invalid_months_fail_before_browser_work(self):
        self.page.url='https://example.org/mta/_/'
        with self.assertRaisesRegex(ValueError,'expected public DOR'):await self.fetch()
        self.assertEqual(self.page.clicks,[])
        for month in ([],['202611'],'202613','2026-11',None):
            with self.subTest(month=month),self.assertRaises(ValueError):
                await downloader.run_download(month,'chrome')


if __name__ == '__main__':unittest.main()
