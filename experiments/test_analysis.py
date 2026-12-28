import tempfile,unittest
from pathlib import Path
import numpy as np
from .common import write_json,read_json,digest
from .analyze import analyze

class AnalysisIntegration(unittest.TestCase):
    def test_calibration_test_separation_and_exports(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);settings={'scenarios':{'base_0':[]},'refs':10,'seed':42,'protocol_id':'synthetic-test'}
            write_json(root/'manifest.json',{'fingerprint':'test','settings':settings})
            write_json(root/'base_0/complete.json',{'n':160})
            for split in ['calibration','test']:
                for q in range(40):
                    for same in [0,1]:
                        identifier=f'{split}_{q}_{same}';score=(-1 if same else -10)+q*.001
                        r={'sample_id':identifier,'scene':'base_0','query':f'{split}_{q}.jpg','query_device':str(q%5),'reference_device':str(q%5 if same else (q+1)%5),'references':['reference.jpg'],'same':same,'split':split,'artifact_path':None,'scores':{'camprints':score,'quality_weighted':score,'multiview':score,'mwdcnn':10+q*.001 if same else 1+q*.001}}
                        write_json(root/'base_0/records'/f'{identifier}.json',r)
            out=analyze(root,.01,10)
            self.assertTrue(all(r['auc']==1 for r in out))
            self.assertTrue((root/'test_predictions.csv').exists())
            original=read_json(root/'calibration.json')
            # Modify test-only labels. Calibration artifact must remain identical.
            for p in (root/'base_0/records').glob('test_*.json'):
                r=read_json(p);r['same']=1-r['same'];write_json(p,r)
            analyze(root,.01,0)
            self.assertEqual(original,read_json(root/'calibration.json'))
    def test_refuse_incomplete(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);write_json(root/'manifest.json',{'settings':{'scenarios':{'missing':[]}}})
            with self.assertRaisesRegex(ValueError,'Incomplete'):analyze(root)
if __name__=='__main__':unittest.main()
