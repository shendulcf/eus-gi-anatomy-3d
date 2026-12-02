"""Rebuild the original BTCV 0001 CT data embedded in the four-station offline atlas.

Python dependencies: numpy, scipy, Pillow with WebP support.
Run beside atlas.html and geometry.json:
    python rebuild_mpr.py img0001.nii.gz label0001.nii.gz --check
Omit --check to replace the CT tiles and axial thumbnails atomically.
Only the hash-verified source pair in geometry.json is supported.
"""
import argparse
import base64
import gzip
import hashlib
import io
import json
import struct
from itertools import product
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import label

out=Path(__file__).resolve().parent
args=argparse.ArgumentParser(description=__doc__)
args.add_argument('ct',type=Path)
args.add_argument('labels',type=Path)
args.add_argument('--check',action='store_true')
params=args.parse_args()
metadata=json.loads((out/'geometry.json').read_text())

def read_source(path,expected_hash):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=expected_hash:
        raise ValueError(f'{path.name} does not match the case source hash.')
    with gzip.open(path,'rb') as fp:
        header=fp.read(352)
        shape=struct.unpack_from('<3h',header,42)
        spacing=np.array(struct.unpack_from('<3f',header,80))
        dtype={2:'u1',4:'<i2'}[struct.unpack_from('<h',header,70)[0]]
        return np.frombuffer(fp.read(),dtype=dtype).reshape(shape,order='F'),spacing

ct,sp=read_source(params.ct,metadata['hashes']['ct.gz'])
seg,other_sp=read_source(params.labels,metadata['hashes']['seg.gz'])
if ct.shape!=seg.shape or not np.allclose(sp,other_sp):
    raise ValueError('CT and labels do not share a sampling grid.')
cc,_=label(seg[290:]==10)
component=cc[329-290,212,115]
if not component:component=np.bincount(cc.ravel())[1:].argmax()+1
display_seg=seg.copy()
display_seg[290:][cc==component]=14
seg=display_seg
st=metadata['stations']
brick=np.array([24,24,8]);step=sp*[1,-1,1]
sets={}
# A bounding sphere includes one interpolation neighbour beyond every brick face.
radius=np.linalg.norm((brick/2+1)*sp)+.05
for i,s in enumerate(st):
 lo=np.array(s['lo']);hi=lo+s['size'];ijk=np.array(s['ijk'])
 u=np.array(s['u']);v=np.array(s['v']);n=np.cross(u,v)
 angle=np.deg2rad(np.arange(-20,21,2)+s['base']);depth=v[None,:]*np.cos(angle[:,None])+n[None,:]*np.sin(angle[:,None])
 normal=np.cross(u,depth)
 for idx in product(*(range(a,b+1) for a,b in zip(lo//brick,(hi-1)//brick))):
  origin=np.array(idx)*brick;rel=(origin+(brick-1)/2-ijk)*step
  if abs(rel@u)>83+radius:continue
  # Sweep the requested angle interval; the padding covers half a sample interval.
  ds=depth@rel;ns=normal@rel
  margin=radius+2.5
  if not np.any((ds>=-26-margin)&(ds<=86+margin)&(abs(ns)<=margin)):continue
  key=tuple(origin.tolist());sets[key]=sets.get(key,0)|(1<<i)
groups={}
for key,mask in sets.items():groups.setdefault(mask,[]).append(key)
blocks=[];N=int(brick.prod())
for mask,keys in sorted(groups.items()):
 keys.sort();images=np.full((len(keys),N),-1000,dtype='<i2');labels=np.zeros((len(keys),N),dtype='u1')
 for i,k in enumerate(keys):
  o=np.array(k);shape=np.minimum(brick,np.array(ct.shape)-o);sl=tuple(slice(a,a+n) for a,n in zip(o,shape));dest=tuple(slice(0,n) for n in shape)
  images[i].reshape(brick,order='F')[dest]=ct[sl];labels[i].reshape(brick,order='F')[dest]=seg[sl]
 # Lossless x predictor restarts at every brick.
 images[:,1:]=np.diff(images,axis=1)
 payload=images.tobytes()+labels.tobytes()
 blocks.append(dict(mask=mask,origins=keys,data=base64.b64encode(gzip.compress(payload,6,mtime=0)).decode()))
views=[]
for k in range(ct.shape[2]):
 gray=np.clip((ct[:,:,k].T[::-1].astype('f')+120)*(255/360),0,255).astype('u1')
 im=Image.fromarray(gray).resize((256,256),Image.Resampling.BOX);buf=io.BytesIO()
 im.save(buf,format='webp',quality=80,method=4)
 views.append(base64.b64encode(buf.getvalue()).decode())

atlas=out/'atlas.html'
page=atlas.read_text()
for name,data in [('TILES',dict(shape=brick.tolist(),groups=blocks)),('AXIAL',views)]:
    start,end=f'/*{name}_BEGIN*/',f'/*{name}_END*/'
    before,body=page.split(start);previous,after=body.split(end)
    payload=json.dumps(data,separators=(',',':'))
    if params.check and json.loads(previous)!=json.loads(payload):
        raise ValueError(f'{name}: rebuilt payload differs from atlas.')
    page=before+start+payload+end+after
if not params.check:
    stage=atlas.with_suffix('.stage')
    stage.write_text(page)
    stage.replace(atlas)
print('Verified source hashes, sampling grid, sparse CT tiles and axial thumbnails.')
