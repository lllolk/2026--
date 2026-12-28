"""Compare runs without treating pooled edits as independent repeated experiments."""
import argparse,csv
from pathlib import Path
from collections import defaultdict
import numpy as np
from sklearn.metrics import roc_auc_score
from .common import read_json,write_json

def paired_delta(rows,method,repeats=500):
    groups=defaultdict(list)
    for i,r in enumerate(rows):groups[r['query_device']].append(i)
    keys=list(groups);rng=np.random.default_rng(123);deltas=[]
    y=np.array([r['same'] for r in rows]);base=np.array([r['analysis_scores']['camprints'] for r in rows]);score=np.array([r['analysis_scores'][method] for r in rows])
    for _ in range(repeats):
        ids=np.concatenate([groups[k] for k in rng.choice(keys,len(keys),replace=True)])
        if len(np.unique(y[ids]))==2:deltas.append(roc_auc_score(y[ids],score[ids])-roc_auc_score(y[ids],base[ids]))
    return {'delta_auc':float(roc_auc_score(y,score)-roc_auc_score(y,base)), 'paired_device_bootstrap_ci95':np.quantile(deltas,[.025,.975]).tolist() if deltas else None}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--runs',nargs='+',required=True,type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--bootstrap',type=int,default=500);a=p.parse_args()
    combined=[];deltas=[]
    for run in a.runs:
        manifest=read_json(run/'manifest.json');settings=manifest['settings'];metrics=read_json(run/'metrics.json');rows=read_json(run/'test_predictions.json')
        for metric in metrics:
            combined.append(dict(run=str(run),refs=settings['refs'],seed=settings['seed'],protocol_id=settings['protocol_id'],attack_policy=settings['attack_policy'],**{k:v for k,v in metric.items() if not isinstance(v,list)}))
        for scene in settings['scenarios']:
            subset=[r for r in rows if r['scene']==scene]
            for method in ['quality_weighted','multiview','fusion']:
                if method not in subset[0]['analysis_scores']:continue
                deltas.append(dict(run=str(run),scene=scene,method=method,**paired_delta(subset,method,a.bootstrap)))
    a.out.mkdir(parents=True,exist_ok=True);write_json(a.out/'paired_ablation.json',deltas)
    with (a.out/'all_runs.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(combined[0]));w.writeheader();w.writerows(combined)
    groups=defaultdict(list)
    for r in combined:groups[(r['protocol_id'],r['refs'],r['attack_policy'],r['scene'],r['method'])].append(r)
    summary=[]
    for key,rs in groups.items():
        if len({r['seed'] for r in rs})!=len(rs):raise ValueError('Duplicate seeds in an aggregation group; pass distinct repeat runs only')
        values=[r['auc'] for r in rs if r['auc'] is not None]
        summary.append(dict(protocol_id=key[0],refs=key[1],attack_policy=key[2],scene=key[3],method=key[4],repeats=len(rs),auc_mean=float(np.mean(values)) if values else None,auc_std=float(np.std(values,ddof=1)) if len(values)>1 else None))
    write_json(a.out/'repeat_summary.json',summary);print(a.out)
if __name__=='__main__':main()
