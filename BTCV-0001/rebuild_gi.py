"""Rebuild BTCV 0001 stomach and visible esophagus in the case-local mm frame.
Usage: python reconstruct.py label0001.nii.gz geometry.json output_dir
Requires NumPy, SciPy and VTK. Writes audit JSON and two mesh resolutions.
"""
from pathlib import Path
import argparse, gzip, json, struct
import numpy as np
from scipy import ndimage as nd
import vtk
from vtk.util.numpy_support import numpy_to_vtk, vtk_to_numpy

def read_label(path):
    with gzip.open(path,'rb') as stream:
        header=stream.read(352)
        if struct.unpack_from('<h',header,70)[0]!=2: raise ValueError('Expected BTCV uint8 label image')
        stream.seek(round(struct.unpack_from('<f',header,108)[0]))
        shape=struct.unpack_from('<3h',header,42)
        return np.frombuffer(stream.read(),np.uint8).reshape(shape,order='F'), np.array(struct.unpack_from('<3f',header,80))

def contour(data, step, origin, level):
    image=vtk.vtkImageData(); image.SetDimensions(data.shape); image.SetSpacing(*step); image.SetOrigin(*origin)
    image.GetPointData().SetScalars(numpy_to_vtk(data.astype('f').ravel(order='F'),deep=True))
    extract=vtk.vtkFlyingEdges3D();extract.SetInputData(image);extract.SetValue(0,level);extract.ComputeNormalsOff();extract.Update()
    return extract.GetOutput()

def clip_top(poly,height):
    plane=vtk.vtkPlane();plane.SetOrigin(0,0,height);plane.SetNormal(0,0,1)
    clip=vtk.vtkClipPolyData();clip.SetInputData(poly);clip.SetClipFunction(plane);clip.InsideOutOn();clip.Update()
    return clip.GetOutput()

def volume_cc(poly):
    # A temporary flat lid closes the esophageal field-of-view cut for volumetry.
    fill=vtk.vtkFillHolesFilter();fill.SetInputData(poly);fill.SetHoleSize(1000);fill.Update()
    normals=vtk.vtkPolyDataNormals();normals.SetInputConnection(fill.GetOutputPort());normals.ConsistencyOn();normals.SplittingOff();normals.AutoOrientNormalsOn();normals.Update()
    mass=vtk.vtkMassProperties();mass.SetInputConnection(normals.GetOutputPort());mass.Update();return mass.GetVolume()/1000

def distances(poly, target):
    distance=vtk.vtkImplicitPolyDataDistance();distance.SetInput(target)
    measure=vtk.vtkSampleImplicitFunctionFilter();measure.SetImplicitFunction(distance);measure.SetInputData(poly);measure.ComputeGradientsOff();measure.Update()
    return np.abs(vtk_to_numpy(measure.GetOutput().GetPointData().GetScalars()))

def reduce_mesh(poly,goal):
    dec=vtk.vtkQuadricDecimation();dec.SetInputData(poly);dec.SetTargetReduction(max(0,1-goal/poly.GetNumberOfPolys()))
    dec.VolumePreservationOn();dec.Update()
    return dec.GetOutput()

def build(seg,sp,g,key,directory):
    anchor=np.array(g['probe_ijk']); mask=seg==key
    hits=np.argwhere(mask); lo=hits.min(0)-np.ceil(10/sp).astype(int);hi=hits.max(0)+np.ceil(10/sp).astype(int)+1
    field_top=(seg.shape[2]-.5-anchor[2])*sp[2]; truncated=(hits[:,2].max()==seg.shape[2]-1)
    index=[np.clip(np.arange(l,h),0,n-1) for l,h,n in zip(lo,hi,seg.shape)]
    roi=seg[np.ix_(*index)];region=roi==key;origin=(lo-anchor)*sp
    iso=np.repeat(.8,3); shape=np.ceil((np.array(region.shape)-1)*sp/iso).astype(int)+1
    def resample(field):
        return nd.affine_transform(field.astype('f'),np.diag(iso/sp),output_shape=tuple(shape),order=1,mode='nearest',prefilter=False)
    sdf=resample(nd.distance_transform_edt(region,sampling=sp)-nd.distance_transform_edt(~region,sampling=sp))
    smooth=nd.gaussian_filter(sdf,1.35/iso)
    # Within 3 mm of original pancreas/portal-splenic labels use the original
    # mask's trilinear 0.5 boundary. Blend back to SDF over the following 5 mm.
    near=resample(nd.distance_transform_edt(~np.isin(roi,[10,11]),sampling=sp)) if np.isin(roi,[10,11]).any() else np.full(shape,100,dtype='f')
    protect=np.clip((8-near)/5,0,1);protect*=protect*(3-2*protect)
    native=resample(region.astype('f'))-.5
    field=smooth*(1-protect)+(2*native)*protect
    target_ml=float(mask.sum()*np.prod(sp)/1000)
    lower,upper=-.8,.8
    for _ in range(8):
        correction=(lower+upper)*.5
        trial=contour(field+correction*(1-protect),iso,origin,0)
        test=clip_top(trial,field_top) if truncated else trial
        if volume_cc(test)<target_ml: lower=correction
        else: upper=correction
    poly=contour(field+correction*(1-protect),iso,origin,0)
    sinc=vtk.vtkWindowedSincPolyDataFilter();sinc.SetInputData(poly);sinc.SetNumberOfIterations(18);sinc.SetPassBand(.14);sinc.NormalizeCoordinatesOn();sinc.BoundarySmoothingOff();sinc.FeatureEdgeSmoothingOff();sinc.Update()
    poly=sinc.GetOutput()
    baseline=contour(region,sp,origin,.5)
    if truncated:
        poly=clip_top(poly,field_top);baseline=clip_top(baseline,field_top)
    stats={'label':key,'volume_correction_sdf_mm':correction,'voxel_volume_ml':float(mask.sum()*np.prod(sp)/1000),'native_surface_ml':volume_cc(baseline),'mask_components':nd.label(mask)[1],'scan_top_open':bool(truncated)}
    for tag,target in [('High',24000),('Low',4800 if key==7 else 2500)]:
        result=reduce_mesh(poly,target); pts=vtk_to_numpy(result.GetPoints().GetData()).copy()
        faces=vtk_to_numpy(result.GetPolys().GetConnectivityArray()).reshape(-1,3)[:,::-1]
        dist=distances(result,baseline); vertnear=nd.map_coordinates(near,((pts-origin)/iso).T,order=1,mode='nearest')
        probes=np.array([s['p'] for s in g['stations']])*[1,-1,1]
        dprobe=np.min(np.linalg.norm(pts[:,None]-probes,axis=2),axis=1)
        def summarize(values): return dict(vertices=len(values),p95_mm=float(np.percentile(values,95)),max_mm=float(max(values))) if len(values) else None
        vol=volume_cc(result)
        stats[tag]={'triangles':len(faces),'volume_ml':vol,'volume_change_percent':100*(vol/stats['voxel_volume_ml']-1),'distance_to_native':summarize(dist),'within_3mm_of_labels_10_11':summarize(dist[vertnear<=3]),'within_15mm_of_station':summarize(dist[dprobe<=15])}
        assert abs(stats[tag]['volume_change_percent'])<3,stats
        np.savez_compressed(directory/f'{key}-{tag}.npz',v=np.round(pts*[1,-1,1],3),f=faces)
    return stats

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('labels',type=Path);ap.add_argument('geometry',type=Path);ap.add_argument('output',type=Path);a=ap.parse_args()
    seg,sp=read_label(a.labels);g=json.loads(a.geometry.read_text());a.output.mkdir(exist_ok=True,parents=True)
    import hashlib
    if hashlib.sha256(a.labels.read_bytes()).hexdigest()!=g['hashes']['seg.gz']:raise ValueError('Label checksum does not match case manifest')
    stats=[build(seg,sp,g,k,a.output) for k in [7,5]]
    (a.output/'surface-QA.json').write_text(json.dumps(stats,indent=2));print(json.dumps(stats,indent=2))
