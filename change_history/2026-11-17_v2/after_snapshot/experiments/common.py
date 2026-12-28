"""Pure numerical utilities; positive class always means same camera."""
import hashlib, json
from pathlib import Path
import numpy as np
from sklearn.metrics import roc_auc_score, roc_curve, average_precision_score, confusion_matrix

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'v2.0.0'

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

def file_hash(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
    return h.hexdigest()

def write_json(path, value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    tmp.replace(path)

def read_json(path): return json.loads(Path(path).read_text(encoding='utf-8'))

def quality_weight(image):
    a=np.asarray(image,dtype=float)/255
    gray=a.mean(2)
    usable=((a>.02)&(a<.98)).all(2).mean()
    texture=np.abs(np.diff(gray,axis=0)).mean()+np.abs(np.diff(gray,axis=1)).mean()
    return float(max(.01,usable)/(1+10*texture))

def aggregate(embeddings, quality, robust=False):
    e=np.asarray(embeddings,dtype=float)
    if not robust:return e.mean(0)
    # Reference-only weighting: query and ground-truth labels never enter this rule.
    d=np.linalg.norm(e-np.median(e,axis=0),axis=1)
    scale=max(float(np.median(d)),1e-8)
    w=np.asarray(quality)/(1+(d/scale)**2)
    return np.average(e,axis=0,weights=w)

def set_distance(ref_views, query_views):
    # Median nearest-view distance makes individual poor/cropped views less dominant.
    distances=((np.asarray(query_views)[:,None]-np.asarray(ref_views)[None])**2).sum(2)
    return float(np.median(distances.min(1)))

def threshold_at_fpr(y,s,target=.01):
    y=np.asarray(y);s=np.asarray(s,dtype=float)
    if not 0<=target<1: raise ValueError('target FPR must lie in [0,1)')
    if set(np.unique(y))!={0,1}:raise ValueError('Calibration requires both classes')
    negatives=np.sort(s[y==0])[::-1]
    allowed=int(np.floor(target*len(negatives)))
    # Nextafter excludes all ties at the first disallowed negative score.
    return float(np.nextafter(negatives[allowed],np.inf))

def metrics(y,s,threshold=None):
    y=np.asarray(y,dtype=int);s=np.asarray(s,dtype=float)
    if len(y)==0 or not np.isfinite(s).all():raise ValueError('Empty or nonfinite evaluation')
    out={'n':len(y),'same':int(y.sum()),'different':int(len(y)-y.sum())}
    if len(np.unique(y))==2:
        f,t,_=roc_curve(y,s)
        out.update(auc=float(roc_auc_score(y,s)),average_precision=float(average_precision_score(y,s)),
                   tpr_at_fpr_001=float(max(t[f<=.01])),tpr_at_fpr_005=float(max(t[f<=.05])),
                   roc_fpr=f.tolist(),roc_tpr=t.tolist())
    else:out.update(auc=None,average_precision=None,roc_fpr=[],roc_tpr=[])
    if threshold is not None:
        tn,fp,fn,tp=confusion_matrix(y,s>=threshold,labels=[0,1]).ravel()
        out.update(threshold=float(threshold),tn=int(tn),fp=int(fp),fn=int(fn),tp=int(tp),
                   accuracy=float((tp+tn)/len(y)),precision=float(tp/(tp+fp)) if tp+fp else None,
                   recall=float(tp/(tp+fn)) if tp+fn else None,fpr=float(fp/(fp+tn)) if fp+tn else None,
                   f1=float(2*tp/(2*tp+fp+fn)) if 2*tp+fp+fn else 0.)
    return out
