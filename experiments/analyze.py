"""Fit thresholds/fusion using calibration only, then evaluate held-out test records."""
import argparse,csv
from collections import defaultdict
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from .common import read_json,write_json,metrics,threshold_at_fpr,digest

METHODS=['camprints','quality_weighted','mwdcnn','multiview']

def fusion_features(rows):
    return np.asarray([[r['scores']['camprints'],np.sign(r['scores']['mwdcnn'])*np.log1p(abs(r['scores']['mwdcnn']))] for r in rows])

def fusion_score(rows,model):
    x=(fusion_features(rows)-np.array(model['mean']))/np.array(model['scale'])
    return (x@np.array(model['coef'])+model['intercept']).reshape(-1)

def bootstrap_auc(rows,scores,repeats,seed=123):
    # Resample camera devices as clusters; do not treat edited copies as independent images.
    from sklearn.metrics import roc_auc_score
    groups=defaultdict(list)
    for i,r in enumerate(rows):groups[r['query_device']].append(i)
    keys=list(groups);rng=np.random.default_rng(seed);aucs=[];y=np.array([r['same'] for r in rows])
    for _ in range(repeats):
        ids=np.concatenate([groups[k] for k in rng.choice(keys,len(keys),replace=True)])
        if len(np.unique(y[ids]))==2:aucs.append(float(roc_auc_score(y[ids],np.asarray(scores)[ids])))
    return np.quantile(aucs,[.025,.975]).tolist() if aucs else None

def analyze(run,target_fpr=.01,bootstrap=200):
    run=Path(run);manifest=read_json(run/'manifest.json');rows=[]
    for scene in manifest['settings']['scenarios']:
        if not (run/scene/'complete.json').exists():raise ValueError(f'Incomplete scene {scene}; resume evaluation first')
        rows.extend(read_json(p) for p in sorted((run/scene/'records').glob('*.json')))
    cal=[r for r in rows if r['split']=='calibration'];test=[r for r in rows if r['split']=='test']
    if not cal or not test:raise ValueError('Analysis requires calibration and test in same run. Legacy runs are descriptive only.')
    if {r['query'] for r in cal}&{r['query'] for r in test}:raise ValueError('Calibration/test image overlap')
    if any(r['query'] in r['references'] for r in rows):raise ValueError('Query/reference overlap')
    if any(set(r['scores'])!=set(rows[0]['scores']) for r in rows):raise ValueError('Method mismatch')
    yc=np.array([r['same'] for r in cal]);yt=np.array([r['same'] for r in test])
    if len(set(yc))<2 or len(set(yt))<2:raise ValueError('Both splits need both labels')
    # Separate disjoint query-image subsets for fitting the fusion and choosing its threshold.
    # No test labels enter either step.
    fit_mask=np.array([int(digest(r['query'])[:8],16)%2==0 for r in cal])
    if len(set(yc[fit_mask]))<2 or len(set(yc[~fit_mask]))<2:raise ValueError('Too few calibration queries for independent fusion-fit/threshold halves; increase --limit')
    scaler=StandardScaler().fit(fusion_features(cal)[fit_mask]);clf=LogisticRegression(C=1,random_state=0,max_iter=1000).fit(scaler.transform(fusion_features(cal)[fit_mask]),yc[fit_mask])
    model=dict(mean=scaler.mean_.tolist(),scale=scaler.scale_.tolist(),coef=clf.coef_[0].tolist(),intercept=float(clf.intercept_[0]),feature_names=['negative_squared_distance','signed_log1p_pce_div5'])
    cf=fusion_score(cal,model);tf=fusion_score(test,model)
    artifact=dict(run_fingerprint=manifest['fingerprint'],settings=manifest['settings'],target_fpr=target_fpr,fusion=model,thresholds={},note='All positive scores mean same camera. Fusion is a linear ranking score, not calibrated probability. Calibration/test cameras may overlap; query images do not.')
    for method in list(rows[0]['scores'])+['fusion']:
        cs=cf if method=='fusion' else np.array([r['scores'][method] for r in cal])
        ts=tf if method=='fusion' else np.array([r['scores'][method] for r in test])
        threshold=threshold_at_fpr(yc[~fit_mask] if method=='fusion' else yc,cs[~fit_mask] if method=='fusion' else cs,target_fpr)
        artifact['thresholds'][method]=threshold
        for r,s in zip(test,ts):r.setdefault('analysis_scores',{})[method]=float(s)
    write_json(run/'calibration.json',artifact)
    summary=[]
    for scene in ['ALL_POOLED']+list(manifest['settings']['scenarios']):
        subset=[r for r in test if scene=='ALL_POOLED' or r['scene']==scene]
        for method,threshold in artifact['thresholds'].items():
            scores=[r['analysis_scores'][method] for r in subset];m=metrics([r['same'] for r in subset],scores,threshold)
            ci=bootstrap_auc(subset,scores,bootstrap) if bootstrap else None
            summary.append(dict(scene=scene,method=method,**m,auc_device_bootstrap_ci95=ci))
    write_json(run/'metrics.json',summary)
    write_json(run/'test_predictions.json',test)
    flat=[{k:v for k,v in r.items() if k not in ['roc_fpr','roc_tpr']} for r in summary]
    with (run/'metrics.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(flat[0]));w.writeheader();w.writerows(flat)
    with (run/'test_predictions.csv').open('w',encoding='utf-8-sig',newline='') as f:
        fields=['sample_id','scene','query','query_device','reference_device','same','method','score','threshold','prediction','outcome','artifact_path']
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for r in test:
            for method,score in r['analysis_scores'].items():
                t=artifact['thresholds'][method];pred=int(score>=t);outcome=('TP' if pred else 'FN') if r['same'] else ('FP' if pred else 'TN')
                w.writerow({**{k:r[k] for k in fields if k in r},'method':method,'score':score,'threshold':t,'prediction':pred,'outcome':outcome})
    print(f'Analyzed {len(test)} test records; independent calibration records={len(cal)}; outputs in {run}')
    return summary

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',required=True,type=Path);p.add_argument('--target-fpr',type=float,default=.01);p.add_argument('--bootstrap',type=int,default=200);a=p.parse_args()
    analyze(a.run,a.target_fpr,a.bootstrap)
if __name__=='__main__':main()
