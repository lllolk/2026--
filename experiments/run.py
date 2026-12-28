"""Resumable manifest-driven evaluation. Run from repository root with python -m."""
import argparse,csv,os,platform,sys,time
from pathlib import Path
import numpy as np
from PIL import Image
from .common import ROOT,VERSION,digest,file_hash,write_json,read_json
from .scenarios import select,center,transform

def get_pairs(protocol,source,dataset,refs,split):
    if source=='clean':
        if refs>protocol['reference_count']:raise ValueError('Requested references exceed prepared pool')
        return [dict(r,references=r['references'][:refs]) for r in protocol['pairs'] if split=='all' or r['split']==split]
    if refs>10:raise ValueError('Legacy manifest contains only ten reference images')
    pairs=[]
    with (ROOT/'Evaluation/overall.csv').open(encoding='utf-8-sig') as f:
        for i,r in enumerate(csv.DictReader(f,delimiter='\t')):
            paths=[Path(x.replace('\\','/')).name for x in r['ref_img_paths'].split(',')][:refs]
            query=Path(r['test_img_path'].replace('\\','/')).name
            pairs.append(dict(sample_id=digest(['legacy',i])[:20],split='legacy',query=query,references=paths,reference_device=r['ref_device_id'],query_device=r['test_device_id'],same=int(r['is_same_device'].lower()=='true'),query_in_reference=query in paths))
    return pairs

def build_manifest(settings,fingerprint,engine,protocol):
    """Build JSON-safe run metadata after model initialization."""
    return dict(settings=settings,fingerprint=fingerprint,checkpoints=engine.checkpoints,model_load_seconds=engine.load_seconds,python=sys.version,platform=platform.platform(),torch=str(engine.torch.__version__),device=str(engine.device),command=list(sys.argv),
        protocol_warning=protocol.get('limitation','Legacy evaluation with reference/query overlaps; no calibration/test split.'),created=time.strftime('%Y-%m-%dT%H:%M:%S%z'))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--protocol',type=Path,default=ROOT/'runs/protocol_v2.json');p.add_argument('--dataset',type=Path,default=ROOT/'Dataset')
    p.add_argument('--out',type=Path,required=True);p.add_argument('--scenarios',default='standard');p.add_argument('--split',choices=['all','calibration','test'],default='all')
    p.add_argument('--source',choices=['clean','legacy'],default='clean');p.add_argument('--attack-policy',choices=['all','same-only'],default='all')
    p.add_argument('--refs',type=int,default=10);p.add_argument('--seed',type=int,default=42);p.add_argument('--device',default='auto');p.add_argument('--batch-size',type=int,default=2)
    p.add_argument('--no-multiview',action='store_true');p.add_argument('--save-examples',type=int,default=12);p.add_argument('--save-all-artifacts',action='store_true')
    p.add_argument('--limit',type=int,default=0);p.add_argument('--resume',action='store_true');p.add_argument('--dry-run',action='store_true')
    a=p.parse_args()
    if a.refs<1 or a.limit<0 or a.save_examples<0:raise ValueError('Invalid count')
    protocol=read_json(a.protocol) if a.source=='clean' else {'protocol_id':file_hash(ROOT/'Evaluation/overall.csv')}
    pairs=get_pairs(protocol,a.source,a.dataset,a.refs,a.split)
    if a.limit:
        # Limit per split, not first N rows overall; retain both labels in smoke runs.
        pairs=[r for split in sorted({p['split'] for p in pairs}) for r in [p for p in pairs if p['split']==split][:a.limit]]
    if not pairs:raise ValueError('No selected pairs')
    scenarios=select(a.scenarios)
    for name in sorted({r['query'] for r in pairs}|{q for r in pairs for q in r['references']}):
        path=a.dataset/name
        if not path.is_file():raise FileNotFoundError(path)
        if a.source=='clean' and file_hash(path)!=protocol['image_sha256'][name]:raise ValueError(f'Dataset content changed: {name}')
    print(f'{len(pairs)} pairs x {len(scenarios)} scenes = {len(pairs)*len(scenarios)} evaluations; refs={a.refs}',flush=True)
    if a.dry_run:return
    from .engine import Engine
    a.out.mkdir(parents=True,exist_ok=True)
    settings=dict(version=VERSION,protocol_id=protocol['protocol_id'],source=a.source,attack_policy=a.attack_policy,refs=a.refs,seed=a.seed,scenarios=scenarios,split=a.split,limit=a.limit,multiview=not a.no_multiview,save_examples=a.save_examples,save_all_artifacts=a.save_all_artifacts)
    manifest_path=a.out/'manifest.json'
    if manifest_path.exists() and not a.resume:raise FileExistsError('Output exists; choose a new --out or pass --resume')
    engine=Engine(a.device,cache=ROOT/'runs/cache',batch_size=a.batch_size,multiview=not a.no_multiview)
    settings['engine_signature']=engine.signature;fingerprint=digest(settings)
    if manifest_path.exists():
        if read_json(manifest_path)['fingerprint']!=fingerprint:raise ValueError('Resume settings/model mismatch')
    else:
        write_json(manifest_path,build_manifest(settings,fingerprint,engine,protocol))
    for scene,operations in scenarios.items():
        target=a.out/scene;records=target/'records';records.mkdir(parents=True,exist_ok=True)
        # One atomic JSON record per sample makes interrupted runs resumable without a torn JSONL tail.
        selected=set()
        for split in sorted({r['split'] for r in pairs}):
            for label in [0,1]:
                selected.update(r['sample_id'] for r in [x for x in pairs if x['split']==split and x['same']==label][:a.save_examples])
        for index,r in enumerate(pairs):
            dest=records/(r['sample_id']+'.json')
            if dest.exists():continue
            seed=int(digest([a.seed,scene,r['query']])[:8],16)
            with Image.open(a.dataset/r['query']) as im:original=center(im)
            active=operations if a.attack_policy=='all' or r['same'] else []
            processed,params=transform(original,active,seed)
            result=engine.score([a.dataset/x for x in r['references']],processed,details=a.save_all_artifacts or r['sample_id'] in selected)
            artifact=None
            if a.save_all_artifacts or r['sample_id'] in selected:
                artifact=target/'artifacts'/r['sample_id'];engine.artifacts(result,original,artifact)
            features=target/'features';features.mkdir(exist_ok=True)
            featpath=features/(r['sample_id']+'.npz');tmp=featpath.with_suffix('.tmp.npz')
            np.savez_compressed(tmp,query=result['query']['embedding'],reference=result['reference']['mean'],weighted_reference=result['reference']['weighted']);tmp.replace(featpath)
            record=dict(r,scene=scene,seed=seed,operations=params,attack_policy=a.attack_policy,reference_count=a.refs,scores=result['scores'],camprints_distance=result['distance'],timing=result['timing'],feature_path=str(featpath.relative_to(a.out).as_posix()),artifact_path=str(artifact.relative_to(a.out).as_posix()) if artifact else None)
            write_json(dest,record)
            if index%20==0:print(f'{scene}: {index+1}/{len(pairs)}',flush=True)
        expected={r['sample_id'] for r in pairs}
        actual={x.stem for x in records.glob('*.json')}
        if actual!=expected:raise RuntimeError(f'Incomplete or unexpected records in {scene}')
        write_json(target/'complete.json',dict(n=len(pairs),fingerprint=fingerprint))
    print(f'Completed: {a.out}',flush=True)
if __name__=='__main__':main()
