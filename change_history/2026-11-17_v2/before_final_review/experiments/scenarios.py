"""Explicit, replayable PIL operations; no hidden random transform parameters."""
import io,itertools
import numpy as np
from PIL import Image,ImageEnhance,ImageFilter,ImageOps

def op(name,**kwargs):return dict(name=name,**kwargs)
BASE=[[],[op('color',contrast=1.5,saturation=1.5)], [op('barrel',k=-.075)],
      [op('noise',std=.01)],[op('crop',ratio=.75)],
      [op('rotate',angle=3),op('crop',ratio=.78)],
      [op('perspective',strength=.1),op('crop',ratio=.78)],
      [op('color',brightness=1.1,contrast=.9,saturation=1.15)],
      [op('blur',radius=1)],[op('median',size=5)],[op('jpeg',quality=80)]]

def catalog():
    d={f'base_{i}':v for i,v in enumerate(BASE)}
    def chain(ids):return [dict(o) for i in ids for o in BASE[i]]
    d['combo_1_2_3_4']=chain([1,2,3,4]);d['combo_7_6_8_5']=chain([7,6,8,5])
    for n in [2,3]:
        for ids in itertools.combinations(range(1,5),n):d['combo_'+'_'.join(map(str,ids))]=chain(ids)
    for ids in itertools.permutations([1,2,3]):d['order_'+'_'.join(map(str,ids))]=chain(ids)
    for q in [95,80,60,40,20]:d[f'jpeg_q{q}']=[op('jpeg',quality=q)]
    for ratio in [.9,.75,.5,.35]:d[f'crop_{ratio}']=[op('crop',ratio=ratio)]
    for angle in [-10,-5,5,10,20]:d[f'rotate_{angle}']=[op('rotate',angle=angle),op('crop',ratio=.7)]
    for std in [.005,.02,.05]:d[f'noise_{std}']=[op('noise',std=std)]
    for size in [3,7,11]:d[f'median_{size}']=[op('median',size=size)]
    for radius in [.5,2,3]:d[f'blur_{radius}']=[op('blur',radius=radius)]
    for factor in [.5,.75,1.5,2]:d[f'resize_{factor}']=[op('resize',factor=factor)]
    d.update(flip_horizontal=[op('flip')],grayscale=[op('grayscale')],
             sharpen=[op('sharpen',factor=2)],gamma_dark=[op('gamma',gamma=1.6)],
             gamma_light=[op('gamma',gamma=.65)],watermark=[op('watermark',alpha=.35)],
             occlusion=[op('occlude',ratio=.2)],double_jpeg=[op('jpeg',quality=80),op('jpeg',quality=60)],
             sharing_simulation=[op('resize',factor=.5),op('jpeg',quality=60)],
             screenshot_simulation=[op('resize',factor=.75),op('resize',factor=1.333),op('jpeg',quality=75)])
    return d

def select(names):
    d=catalog()
    if names=='smoke':keys=['base_0','crop_0.5']
    elif names=='standard':keys=[f'base_{i}' for i in range(11)]+['combo_1_2_3_4','combo_7_6_8_5']
    elif names=='extended':keys=list(d)
    else:keys=names.split(',')
    unknown=set(keys)-d.keys()
    if unknown:raise ValueError(f'Unknown scenarios: {unknown}')
    return {k:d[k] for k in keys}

def center(image,size=512):
    image=image.convert('RGB');w,h=image.size
    if min(w,h)<size: # match a centered padded crop, without silently enlarging small inputs
        image=ImageOps.expand(image,(max(0,(size-w)//2),max(0,(size-h)//2),max(0,size-w-(size-w)//2) if w<size else 0,max(0,size-h-(size-h)//2) if h<size else 0))
        w,h=image.size
    left=int(round((w-size)/2));top=int(round((h-size)/2))
    return image.crop((left,top,left+size,top+size))

def views(image):
    im=center(image);s=384;w,h=im.size
    return [im.crop((x,y,x+s,y+s)).resize((512,512),Image.Resampling.BILINEAR)
            for x,y in [(0,0),(w-s,0),(0,h-s),(w-s,h-s),((w-s)//2,(h-s)//2)]]

def transform(image,operations,seed):
    rng=np.random.default_rng(seed);im=image.copy().convert('RGB');applied=[]
    for spec in operations:
        p=dict(spec);name=p['name'];w,h=im.size
        if name=='color':
            for key,cls in [('brightness',ImageEnhance.Brightness),('contrast',ImageEnhance.Contrast),('saturation',ImageEnhance.Color)]:
                if key in p:im=cls(im).enhance(p[key])
        elif name=='crop':
            s=max(1,int(min(w,h)*p['ratio']));x=int(rng.integers(0,w-s+1));y=int(rng.integers(0,h-s+1));p.update(x=x,y=y,size=s)
            im=im.crop((x,y,x+s,y+s)).resize((w,h),Image.Resampling.BILINEAR)
        elif name=='noise':
            a=np.asarray(im,dtype=float)/255;im=Image.fromarray(np.uint8(np.clip(a+rng.normal(0,p['std'],a.shape),0,1)*255))
        elif name=='jpeg':
            b=io.BytesIO();im.save(b,format='JPEG',quality=p['quality']);b.seek(0);im=Image.open(b).convert('RGB').copy()
        elif name=='rotate':im=im.rotate(p['angle'],resample=Image.Resampling.BILINEAR)
        elif name=='perspective':
            import cv2
            s=p['strength'];src=np.float32([[0,0],[w-1,0],[w-1,h-1],[0,h-1]])
            dst=src+rng.uniform(-s,s,(4,2))*[w,h];p['destination']=dst.tolist()
            im=Image.fromarray(cv2.warpPerspective(np.asarray(im),cv2.getPerspectiveTransform(src,dst.astype(np.float32)),(w,h),borderMode=cv2.BORDER_REFLECT_101))
        elif name=='barrel':
            import cv2
            yy,xx=np.mgrid[0:h,0:w].astype(np.float32);x=2*xx/(w-1)-1;y=2*yy/(h-1)-1;r=1+p['k']*(x*x+y*y)
            im=Image.fromarray(cv2.remap(np.asarray(im),((x*r+1)*(w-1)/2).astype(np.float32),((y*r+1)*(h-1)/2).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE))
        elif name=='blur':im=im.filter(ImageFilter.GaussianBlur(p['radius']))
        elif name=='median':im=im.filter(ImageFilter.MedianFilter(p['size']))
        elif name=='resize':im=im.resize((max(1,int(w*p['factor'])),max(1,int(h*p['factor']))),Image.Resampling.BILINEAR).resize((w,h),Image.Resampling.BILINEAR)
        elif name=='flip':im=ImageOps.mirror(im)
        elif name=='grayscale':im=ImageOps.grayscale(im).convert('RGB')
        elif name=='sharpen':im=ImageEnhance.Sharpness(im).enhance(p['factor'])
        elif name=='gamma':im=Image.fromarray(np.uint8((np.asarray(im)/255.)**p['gamma']*255))
        elif name=='watermark':
            from PIL import ImageDraw
            overlay=im.copy();draw=ImageDraw.Draw(overlay);draw.rectangle((w//4,h//2,w*3//4,h//2+50),fill='white');draw.text((w//4+10,h//2+12),'CAMPrints DEMO',fill='black');im=Image.blend(im,overlay,p['alpha'])
        elif name=='occlude':
            from PIL import ImageDraw
            s=int(min(w,h)*p['ratio']);x=int(rng.integers(0,w-s+1));y=int(rng.integers(0,h-s+1));p.update(x=x,y=y);ImageDraw.Draw(im).rectangle((x,y,x+s,y+s),fill='gray')
        else:raise ValueError(name)
        applied.append(p)
    return im,applied
