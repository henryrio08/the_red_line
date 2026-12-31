"""Check the rendered report's data, display rules, and safe labels."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
from build_map import build, style_feature
from hmda import COHORT_ID, decision_summary, file_sha256, write_json
from test_boundaries import feature


class MapTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.data=self.root/'joined.geojson'
        self.audit_path=self.root/'audit.json'
        self.features=[]
        for geoid,counts,status in [('55079000100',Counter({'1':2,'3':1}),'enough_data'),
                                    ('55079000200',Counter({'3':1}),'low_count'),
                                    ('55079000300',Counter(),'no_eligible_decisions')]:
            f=feature(geoid)
            summary=decision_summary(counts)
            f['properties']={'geoid':geoid,'year':'2024','cohort_id':COHORT_ID,'name':'<script>alert(1)</script>',
                             **summary,'display_status':status,
                             'display_denial_rate':summary['denial_rate'] if status=='enough_data' else None}
            self.features.append(f)
        self.write_data()
        self.audit={'format_version':1,'cohort_id':COHORT_ID,'year':'2024','county_code':'55079','boundary_joined':True,
                    'joined_geojson_sha256':file_sha256(self.data),'minimum_display_decisions':3,'boundary_count':3,
                    'display_status_counts':{'enough_data':1,'low_count':1,'no_eligible_decisions':1},
                    'mapped_summary':decision_summary(Counter({'1':2,'3':2})),
                    'unmatched_summary':decision_summary(Counter()),'unlocated_summary':decision_summary(Counter({'3':1})),
                    'county_summary':decision_summary(Counter({'1':2,'3':3}))}
        write_json(self.audit_path,self.audit)

    def write_data(self):
        write_json(self.data,{'type':'FeatureCollection','features':self.features})

    def test_report_contains_counts_and_distinct_missing_data_states(self):
        path=build(self.data,self.audit_path,self.root/'reports')
        rendered=path.read_text()
        self.assertIn('60.00%',rendered)
        self.assertIn('33.33%',rendered)
        self.assertIn('fewer than 3 decisions',rendered)
        self.assertIn('No eligible decisions reported',rendered)
        self.assertIn('redline-table',rendered)
        self.assertNotIn('<script>alert(1)</script>',rendered)
        self.assertNotIn('"denial_rate":',rendered)
        metadata=json.loads((path.parent/'lending_map_2024.metadata.json').read_text())
        self.assertEqual(metadata['html_sha256'],file_sha256(path))

    def test_styles_distinguish_low_counts_and_no_decisions(self):
        self.assertNotEqual(style_feature(self.features[1])['fillColor'],style_feature(self.features[2])['fillColor'])
        from build_map import COLORS
        for rate,bucket in [(0,0),(.0499,0),(.05,1),(.10,2),(.15,3),(.20,4),(1,4)]:
            feature = {'properties': {'display_status':'enough_data','display_denial_rate':rate}}
            self.assertEqual(style_feature(feature)['fillColor'],COLORS[bucket])

    @unittest.skipUnless(shutil.which('node'), 'Node is optional for map controls')
    def test_filter_and_map_fallback_preserve_tract_rows(self):
        result = subprocess.run([shutil.which('node'), str(Path(__file__).with_name('check_lending_map.cjs'))],
                                text=True, capture_output=True, check=True)
        self.assertIn('lending map controls passed', result.stdout)

    def test_modified_join_is_rejected(self):
        self.data.write_text(self.data.read_text()+'\n')
        with self.assertRaisesRegex(ValueError,'does not match'):
            build(self.data,self.audit_path,self.root/'reports')

    def test_incorrect_display_rate_is_rejected_even_with_a_new_checksum(self):
        self.features[1]['properties']['display_denial_rate']=1
        self.write_data()
        write_json(self.audit_path,self.audit|{'joined_geojson_sha256':file_sha256(self.data)})
        with self.assertRaisesRegex(ValueError,'display fields'):
            build(self.data,self.audit_path,self.root/'reports')


if __name__=='__main__':
    unittest.main()
