"""Shared inference engine for evaluation and demonstration. No import-time model loading."""
import sys,time
from collections import OrderedDict
from pathlib import Path
import numpy as np
from PIL import Image
from .common import ROOT,VERSION,digest,file_hash,write_json,quality_weight,aggregate,set_distance
from .scenarios import center,views

class Engine:
    def __init__(self,device='auto',cache=None,batch_size=2,multiview=True):
        import torch
        sys.path.insert(0,str(ROOT/'CAMPrints/camprints_sys'))
        from networks import Encoder
        from model.mwdcnn import make_model
        self.torch=torch
        self.device=torch.device('cuda' if torch.cuda.is_available() else 'cpu') if device=='auto' else torch.device(device)
        self.batch_size=batch_size;self.multiview=multiview
        if batch_size<1:raise ValueError('batch_size must be positive')
        if self.device.type=='cuda':torch.backends.cudnn.benchmark=False
        torch.manual_seed(0);torch.use_deterministic_algorithms(True,warn_only=True)
        self.cache=Path(cache or ROOT/'runs/cache');self.cache.mkdir(parents=True,exist_ok=True)
        modeldir=ROOT/'CAMPrints/camprints_sys/saved_models'
        specs={'encoder':('encoder_final.pth',Encoder(output_size=1024,input_size=(3,512,512))),
               'denoiser':('denoiser_final.pth',make_model()[0]),'baseline':('model_sigma200.pth',make_model()[0])}
        self.checkpoints={}
        start=time.perf_counter()
        for name,(filename,model) in specs.items():
            path=modeldir/filename;self.checkpoints[filename]=file_hash(path)
            import inspect
            kwargs={'map_location':'cpu'}
            if 'weights_only' in inspect.signature(torch.load).parameters:kwargs['weights_only']=True
            weights=torch.load(path,**kwargs) # only trusted repository checkpoints
            weights={k.removeprefix('module.'):v for k,v in weights.items()}
            model.load_state_dict(weights,strict=True);setattr(self,name,model.eval().to(self.device))
        self.sync();self.load_seconds=time.perf_counter()-start
        self.signature=digest([VERSION,self.checkpoints,'BGR_center512_v2',self.multiview,str(self.device),str(torch.__version__)])
        self._ref_states=OrderedDict()

    def sync(self):
        if self.device.type=='cuda':self.torch.cuda.synchronize(self.device)

    def encode(self,images,details=False):
        t=self.torch;embeds=[];residual=None;denoised=None
        with t.inference_mode():
            for start in range(0,len(images),self.batch_size):
                x=t.from_numpy(np.stack([np.asarray(im,dtype=np.float32)[:,:,::-1].transpose(2,0,1).copy()/255 for im in images[start:start+self.batch_size]])).to(self.device)
                clean=self.denoiser(x);noise=x-clean;embeds.append(self.encoder(.5+noise).cpu().numpy())
                if details and start==0:
                    residual=noise[0].cpu().numpy().transpose(1,2,0);denoised=clean[0].cpu().numpy().transpose(1,2,0)
        return np.concatenate(embeds),residual,denoised

    def extract(self,image,details=False):
        t=self.torch;im=center(image)
        e,residual,denoised=self.encode([im],details)
        with t.inference_mode():
            x=t.from_numpy(np.asarray(im,dtype=np.float32)[:,:,::-1].transpose(2,0,1).copy()/255).unsqueeze(0).to(self.device)
            noise=(x-self.baseline(x))[0].cpu().numpy().transpose(1,2,0)
        view_e=self.encode(views(im))[0] if self.multiview else None
        return dict(embedding=e[0],view_embeddings=view_e,baseline_noise=noise,quality=quality_weight(im),residual=residual,denoised=denoised,image=im)

    def reference(self,paths):
        # Disk cache avoids holding hundreds of RGB noise arrays in RAM.
        key=tuple(str(Path(p).resolve()) for p in paths)
        if key in self._ref_states:
            self._ref_states.move_to_end(key)
            state=dict(self._ref_states[key]);state['cache_hits']=len(paths);return state
        embeddings=[];qualities=[];view_es=[];mean_noise=None;cache_hits=0
        for path in paths:
            sha=file_hash(path);target=self.cache/(digest([self.signature,sha])+'.npz')
            if target.exists():
                with np.load(target,allow_pickle=False) as z:r={k:z[k] for k in z.files}
                cache_hits+=1
            else:
                with Image.open(path) as im:r=self.extract(im)
                payload={k:r[k] for k in ['embedding','baseline_noise','quality']}
                if self.multiview:payload['view_embeddings']=r['view_embeddings']
                temp=target.with_suffix('.tmp.npz');np.savez_compressed(temp,**payload);temp.replace(target)
            embeddings.append(r['embedding']);qualities.append(float(r['quality']))
            if self.multiview:view_es.append(r['view_embeddings'])
            mean_noise=r['baseline_noise'].astype(np.float64) if mean_noise is None else mean_noise+r['baseline_noise']
        state=dict(mean=aggregate(embeddings,qualities),weighted=aggregate(embeddings,qualities,True),baseline_noise=(mean_noise/len(paths)).astype(np.float32),embeddings=np.asarray(embeddings),qualities=np.asarray(qualities),cache_hits=cache_hits)
        if self.multiview:
            view_array=np.asarray(view_es)
            state['views']=view_array.mean(0)
            state['view_embeddings']=view_array
        self._ref_states[key]=state
        if len(self._ref_states)>8:self._ref_states.popitem(last=False)
        return state

    def pce(self,a,b):
        import prnu
        def convert(w):
            w=prnu.zero_mean_total(prnu.rgb2gray(w));std=w.std(ddof=1)
            return prnu.wiener_dft(w,std).astype(np.float32)
        return float(prnu.pce(prnu.crosscorr_2d(convert(a),convert(b)))['pce']/5)

    def score(self,paths,image,details=False):
        self.sync();start=time.perf_counter();ref=self.reference(paths);self.sync();ready=time.perf_counter()
        query=self.extract(image,details);self.sync();encoded=time.perf_counter()
        distance=float(((ref['mean']-query['embedding'])**2).sum());weighted=float(((ref['weighted']-query['embedding'])**2).sum())
        pce=self.pce(ref['baseline_noise'],query['baseline_noise'])
        scores={'camprints':-distance,'quality_weighted':-weighted,'mwdcnn':pce}
        if self.multiview:scores['multiview']=-set_distance(ref['views'],query['view_embeddings'])
        self.sync();end=time.perf_counter()
        if not all(np.isfinite(v) for v in scores.values()):raise ValueError('Nonfinite score; sample not recorded as success')
        return dict(scores=scores,distance=distance,query=query,reference=ref,timing={'reference_seconds':ready-start,'query_encoding_seconds':encoded-ready,'matching_seconds':end-encoded,'total_seconds':end-start,'reference_cache_hits':ref['cache_hits']})

    def artifacts(self,result,original,directory):
        directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
        original.save(directory/'original.png');q=result['query'];q['image'].save(directory/'processed.png')
        Image.fromarray(np.uint8(np.clip(q['denoised'][:,:,::-1],0,1)*255)).save(directory/'denoised.png')
        # Fixed gain is auditable and comparable; not an attribution/saliency map.
        Image.fromarray(np.uint8(np.clip(.5+q['residual'][:,:,::-1]*10,0,1)*255)).save(directory/'residual_gain10.png')
        np.savez_compressed(directory/'features.npz',query=q['embedding'],reference=result['reference']['embeddings'],quality=result['reference']['qualities'],residual=q['residual'])
        write_json(directory/'display.json',{'residual_display':'clip(0.5 + residual * 10, 0, 1)','note':'Noise residual is not pure PRNU and is not a tamper localization map.'})
