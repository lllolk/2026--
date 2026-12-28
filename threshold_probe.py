
import json,sys,glob
from pathlib import Path
import numpy as np
sys.path.insert(0,'.')
from experiments.common import read_json,digest
from experiments.analyze import fusion_score
run=Path('runs/standard_clean_s42')
manifest=read_json(run/'manifest.json');calib=read_json(run/'calibration.json')
rows=[]
for scene in manifest['settings']['scenarios']:
    for p in sorted((run/scene/'records').glob('*.json')):
        r=json.load(open(p,encoding='utf-8'));rows.append(r)
print('total',len(rows),'cal',sum(r['split']=='calibration' for r in rows),'test',sum(r['split']=='test' for r in rows))
cal=[r for r in rows if r['split']=='calibration'];test=[r for r in rows if r['split']=='test']
fit_mask=np.array([int(digest(r['query'])[:8],16)%2==0 for r in cal])
for r in cal+test:
    r['analysis_scores']=dict(r['scores']);r['analysis_scores']['fusion']=float(fusion_score([r],calib['fusion'])[0])
def th_at_fpr(y,s,t):
    s=np.asarray(s,float);y=np.asarray(y,int);neg=np.sort(s[y==0])[::-1];allowed=int(np.floor(t*len(neg)));return float(np.nextafter(neg[allowed],np.inf))
methods=['camprints','quality_weighted','mwdcnn','multiview','fusion']
print('method,target_fpr,threshold,cal_FPR,test_TPR,test_FPR')
for m in methods:
    cy=np.array([r['same'] for r in cal]);ty=np.array([r['same'] for r in test])
    cs=np.array([r['analysis_scores'][m] for r in cal]);ts=np.array([r['analysis_scores'][m] for r in test])
    mask=~fit_mask if m=='fusion' else np.ones(len(cal),bool)
    for t in [.01,.05,.10,.20]:
        th=th_at_fpr(cy[mask],cs[mask],t)
        print(f'{m},{t:.2f},{th:.6f},{(cs[~mask] if m=="fusion" else cs)[cy[~mask] if m=="fusion" else cy] if False else 0:.6f},{(ts[ty==1]>=th).mean():.6f},{(ts[ty==0]>=th).mean():.6f}')
# per-demo-camera pass at candidate thresholds
print('PER_CAMERA')
for m in ['camprints','multiview','fusion']:
    tx=[r for r in test if r['same']]
    for dev in ['101','102','103']:
        vals=np.array([r['analysis_scores'][m] for r in tx if r['query_device']==dev])
        if not len(vals):continue
        line=[m,dev,f'n={len(vals)}',f'med={np.median(vals):.3f}',f'p90={np.quantile(vals,.9):.3f}']
        cy=np.array([r['same'] for r in cal]);ty=np.array([r['same'] for r in test]);cs=np.array([r['analysis_scores'][m] for r in cal]);mask=~fit_mask if m=='fusion' else np.ones(len(cal),bool)
        for t in [.01,.10,.20]:
            th=th_at_fpr(cy[mask],cs[mask],t);line.append(f'pass{t:.2f}={(vals>=th).mean():.3f}')
        print(' '.join(line))
