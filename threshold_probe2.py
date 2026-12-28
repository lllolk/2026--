
import json,sys,glob,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.insert(0,'.')
from experiments.common import read_json,digest
from experiments.analyze import fusion_score
run=Path('runs/standard_clean_s42')
manifest=read_json(run/'manifest.json');calib=read_json(run/'calibration.json')
paths=[]
for scene in manifest['settings']['scenarios']:
    paths += glob.glob(str(run/scene/'records'/'*.json'))
print('record_files',len(paths),flush=True)
def load(p):
    with open(p,encoding='utf-8') as f:return json.load(f)
t0=time.time()
with ThreadPoolExecutor(max_workers=32) as ex:
    allrows=list(ex.map(load,paths))
cal=[r for r in allrows if r['split']=='calibration']
print('loaded',len(allrows),'cal',len(cal),'sec',round(time.time()-t0,1),flush=True)
test=json.load(open(run/'test_predictions.json',encoding='utf-8'))
print('test',len(test),flush=True)
for r in cal:
    r['analysis_scores']=dict(r['scores']);r['analysis_scores']['fusion']=float(fusion_score([r],calib['fusion'])[0])
fit_mask=np.array([int(digest(r['query'])[:8],16)%2==0 for r in cal])
def th_at_fpr(y,s,t):
    s=np.asarray(s,float);y=np.asarray(y,int);neg=np.sort(s[y==0])[::-1];allowed=int(np.floor(t*len(neg)));return float(np.nextafter(neg[allowed],np.inf))
methods=['camprints','quality_weighted','mwdcnn','multiview','fusion']
print('method,target_fpr,threshold,threshold_used_cal,heldout_test_TPR,heldout_test_FPR',flush=True)
for m in methods:
    cy=np.array([r['same'] for r in cal]);ty=np.array([r['same'] for r in test])
    cs=np.array([r['analysis_scores'][m] for r in cal]);ts=np.array([r['analysis_scores'][m] for r in test])
    mask=~fit_mask if m=='fusion' else np.ones(len(cal),bool)
    for t in [.01,.05,.10,.20]:
        th=th_at_fpr(cy[mask],cs[mask],t)
        print(f'{m},{t:.2f},{th:.6f},{int(mask.sum())},{(ts[ty==1]>=th).mean():.6f},{(ts[ty==0]>=th).mean():.6f}',flush=True)
print('PER_CAMERA',flush=True)
for m in ['camprints','multiview','fusion']:
    tx=[r for r in test if r['same']]
    cy=np.array([r['same'] for r in cal]);cs=np.array([r['analysis_scores'][m] for r in cal]);mask=~fit_mask if m=='fusion' else np.ones(len(cal),bool)
    for dev in ['101','102','103']:
        vals=np.array([r['analysis_scores'][m] for r in tx if r['query_device']==dev])
        if not len(vals):continue
        line=[m,dev,f'n={len(vals)}',f'med={np.median(vals):.3f}',f'p90={np.quantile(vals,.9):.3f}']
        for t in [.01,.10,.20]:
            th=th_at_fpr(cy[mask],cs[mask],t);line.append(f'pass{t:.2f}={(vals>=th).mean():.3f}')
        print(' '.join(line),flush=True)
print('DONE',flush=True)
