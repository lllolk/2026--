"""Build disjoint reference/calibration/test image pools, not training splits."""
import argparse,csv,re
from pathlib import Path
from collections import defaultdict
import numpy as np
from .common import ROOT,VERSION,digest,file_hash,write_json

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--dataset',type=Path,default=ROOT/'Dataset');p.add_argument('--out',type=Path,default=ROOT/'runs/protocol_v2.json')
    p.add_argument('--seed',type=int,default=20261117);p.add_argument('--refs',type=int,default=15)
    p.add_argument('--negative-ratio',type=int,default=1);p.add_argument('--calibration-fraction',type=float,default=.3)
    p.add_argument('--exclude',action='append',default=[],help='Exact dataset filename to exclude; repeat for multiple files')
    a=p.parse_args()
    if a.out.exists():raise FileExistsError(f'{a.out} exists; use another output name')
    if a.refs<1 or a.negative_ratio<1 or not 0<a.calibration_fraction<1:raise ValueError('Invalid split settings')
    # Restrict to device IDs explicitly present in the supplied evaluation manifest.
    with (ROOT/'Evaluation/overall.csv').open(encoding='utf-8-sig') as f: original=list(csv.DictReader(f,delimiter='\t'))
    ids={str(r[k]) for r in original for k in ['ref_device_id','test_device_id']}
    excluded=set(a.exclude)
    for name in excluded:
        if '/' in name or '\\' in name or not (a.dataset/name).is_file():
            raise ValueError(f'Excluded filename must name an existing dataset file: {name}')
    groups=defaultdict(list);hashes={};seen={};duplicates=[];excluded_records=[]
    for path in sorted(a.dataset.iterdir()):
        if path.suffix.lower() not in ['.jpg','.jpeg','.png']:continue
        match=re.match(r'Eurecom_(\d+)_',path.name)
        if not match or match[1] not in ids:continue
        sha=file_hash(path)
        if path.name in excluded:
            excluded_records.append(dict(filename=path.name,sha256=sha,reason='explicit --exclude'))
            continue
        if sha in seen:
            duplicates.append([path.name,seen[sha]]);continue
        seen[sha]=path.name;hashes[path.name]=sha;groups[match[1]].append(path.name)
    if {r['filename'] for r in excluded_records}!=excluded:
        raise ValueError('Some excluded filenames are outside the eligible dataset')
    rng=np.random.default_rng(a.seed);pools={}
    for dev,paths in sorted(groups.items()):
        if len(paths)<a.refs+4:raise ValueError(f'Device {dev}: too few images')
        order=rng.permutation(paths).tolist();remaining=order[a.refs:];n=max(1,min(len(remaining)-1,int(len(remaining)*a.calibration_fraction)))
        pools[dev]={'reference':order[:a.refs],'calibration':remaining[:n],'test':remaining[n:]}
    if len(pools)<2:raise ValueError('Need at least two device IDs with dataset images')
    pairs=[]
    for split in ['calibration','test']:
        for dev,pool in sorted(pools.items()):
            others=[d for d in pools if d!=dev]
            for query in pool[split]:
                candidates=[dev]+rng.choice(others,size=min(a.negative_ratio,len(others)),replace=False).tolist()
                for refdev in candidates:
                    item=dict(split=split,query=query,query_device=dev,reference_device=refdev,references=pools[refdev]['reference'],same=int(refdev==dev),query_in_reference=False)
                    item['sample_id']=digest([split,query,refdev])[:20];pairs.append(item)
    content=dict(version=VERSION,seed=a.seed,dataset_hint=str(a.dataset.resolve()),reference_count=a.refs,negative_ratio=a.negative_ratio,calibration_fraction=a.calibration_fraction,pools=pools,pairs=pairs,image_sha256=hashes,duplicates_removed=duplicates,
                 limitation='Pretrained-model training membership is unknown. This split prevents evaluation reference/query and calibration/test image overlap; it does not establish unseen-training-image or unseen-device generalization.')
    if excluded_records:content['excluded_images']=excluded_records
    content['protocol_id']=digest(content);write_json(a.out,content)
    print(f'Wrote {a.out}: {len(pools)} devices, {len(pairs)} pairs; '+', '.join(f'{s}={sum(r["split"]==s for r in pairs)}' for s in ['calibration','test']))
if __name__=='__main__':main()
