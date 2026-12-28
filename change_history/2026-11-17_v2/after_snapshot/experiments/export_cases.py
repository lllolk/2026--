"""Regenerate saved examples including mistakes with recorded seeds and operations."""
import argparse
from pathlib import Path
import numpy as np
from PIL import Image
from .common import ROOT,read_json,write_json
from .scenarios import center,transform

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',required=True,type=Path);p.add_argument('--dataset',type=Path,default=ROOT/'Dataset');p.add_argument('--per-type',type=int,default=5);p.add_argument('--device',default='auto');a=p.parse_args()
    from .engine import Engine
    manifest=read_json(a.run/'manifest.json');settings=manifest['settings'];engine=Engine(a.device,multiview=settings['multiview'])
    if engine.signature!=settings['engine_signature']:raise ValueError('Engine differs from experiment; use matching environment/device')
    cal=read_json(a.run/'calibration.json');rows=read_json(a.run/'test_predictions.json');counts={}
    for r in rows:
        kinds=[]
        for method,score in r['analysis_scores'].items():
            pred=score>=cal['thresholds'][method];kind=('TP' if pred else 'FN') if r['same'] else ('FP' if pred else 'TN');key=(r['scene'],method,kind)
            if counts.get(key,0)<a.per_type:kinds.append(key)
        if not kinds:continue
        if not r['artifact_path']:
            with Image.open(a.dataset/r['query']) as im:original=center(im)
            specs=settings['scenarios'][r['scene']] if r['attack_policy']=='all' or r['same'] else []
            edited,params=transform(original,specs,r['seed'])
            if params!=r['operations']:raise ValueError('Transform replay mismatch')
            result=engine.score([a.dataset/x for x in r['references']],edited,details=True)
            if not all(np.isclose(result['scores'][k],v,rtol=1e-4,atol=1e-4) for k,v in r['scores'].items()):raise ValueError('Replay score mismatch; original record retained')
            dest=a.run/r['scene']/'artifacts'/r['sample_id'];engine.artifacts(result,original,dest);r['artifact_path']=dest.relative_to(a.run).as_posix()
            record=read_json(a.run/r['scene']/'records'/(r['sample_id']+'.json'));record['artifact_path']=r['artifact_path'];write_json(a.run/r['scene']/'records'/(r['sample_id']+'.json'),record)
        for k in kinds:counts[k]=counts.get(k,0)+1
    write_json(a.run/'test_predictions.json',rows)
    print(f'Exported/reused {sum(bool(r["artifact_path"]) for r in rows)} case artifacts; rerun analyze to refresh CSV links if needed')
if __name__=='__main__':main()
