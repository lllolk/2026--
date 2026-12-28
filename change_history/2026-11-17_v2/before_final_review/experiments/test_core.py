import tempfile,unittest
from pathlib import Path
import numpy as np
from PIL import Image
from .common import threshold_at_fpr,metrics,aggregate,set_distance,digest
from .scenarios import catalog,transform,center
from .analyze import fusion_features,fusion_score

class EvaluationTests(unittest.TestCase):
    def test_threshold_ties(self):
        y=[0,0,0,0,1,1];s=np.array([1,1,2,3,4,5.])
        for fpr in [0,.25,.5]:
            t=threshold_at_fpr(y,s,fpr);self.assertLessEqual(metrics(y,s,t)['fpr'],fpr)
    def test_direction(self):
        self.assertEqual(metrics([1,1,0,0],[-1,-2,-10,-20])['auc'],1)
    def test_reference_outlier(self):
        e=np.array([[0.,0.],[.1,.1],[100.,100.]])
        self.assertLess(np.linalg.norm(aggregate(e,[1,1,1],True)),np.linalg.norm(aggregate(e,[1,1,1])))
    def test_view_permutation(self):
        e=np.array([[0.,1.],[10.,20.]])
        self.assertEqual(set_distance(e,e[::-1]),0)
    def test_transform_replay(self):
        image=Image.fromarray(np.random.default_rng(2).integers(0,256,(512,512,3),dtype=np.uint8))
        for name,specs in catalog().items():
            a,pa=transform(image,specs,42);b,pb=transform(image,specs,42)
            self.assertEqual(a.size,(512,512),name);self.assertEqual(pa,pb,name);self.assertTrue(np.array_equal(a,b),name)
    def test_padding(self):
        self.assertEqual(center(Image.new('RGB',(100,200))).size,(512,512))
    def test_no_probability_claim(self):
        rows=[{'scores':{'camprints':-3,'mwdcnn':-2}}];model={'mean':[0,0],'scale':[1,1],'coef':[1,1],'intercept':0}
        self.assertLess(fusion_score(rows,model)[0],0)
    def test_protocol_disjoint(self):
        from .common import ROOT,read_json
        path=ROOT/'runs/protocol_v2.json'
        if not path.exists():self.skipTest('protocol not yet generated')
        p=read_json(path);sets={name:set(x for pool in p['pools'].values() for x in pool[name]) for name in ['reference','calibration','test']}
        self.assertFalse(sets['reference']&sets['test']);self.assertFalse(sets['calibration']&sets['test']);self.assertFalse(sets['reference']&sets['calibration'])
        self.assertEqual(len({r['sample_id'] for r in p['pairs']}),len(p['pairs']))
        self.assertTrue(all(r['query'] not in r['references'] for r in p['pairs']))
if __name__=='__main__':unittest.main()
