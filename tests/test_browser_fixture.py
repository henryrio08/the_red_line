"""Keep the optional browser fixture temporary, owner-free and publisher-independent."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from browser_fixture import running_fixture
from test_evidence_packet import SUBJECT


class BrowserFixtureTests(unittest.TestCase):
    def test_fixture_uses_checked_invented_sources_and_blocks_acquisition(self):
        with tempfile.TemporaryDirectory() as folder, patch('local_app.download',side_effect=AssertionError('No publishers')):
            with running_fixture(Path(folder)) as fixture:
                self.assertTrue(fixture.origin.startswith('http://127.0.0.1:'))
                state={item['dataset']:item['state'] for item in fixture.app.data_status()['datasets']}
                self.assertEqual(state['mprop'],'ready');self.assertEqual(state['sales_2026'],'ready')
                selected=fixture.app.map_property({'taxkey':SUBJECT})
                self.assertEqual(selected['taxkey'],SUBJECT)
                self.assertEqual(selected['geometry']['features'][0]['properties'],{'taxkey':SUBJECT})
                for action,payload in ((fixture.app.refresh,{'dataset':'mprop'}),(fixture.app.refresh_rates,{}),
                                       (fixture.app.prepare_context,{}),(fixture.app.build_historical_rates,{})):
                    with self.assertRaisesRegex(ValueError,'disabled'):action(payload)
                report=fixture.app.create_report({'taxkey':SUBJECT,'sales_year':2026})
                self.assertTrue(fixture.app.checked_report(report['report']).is_relative_to(Path(folder).resolve()))
