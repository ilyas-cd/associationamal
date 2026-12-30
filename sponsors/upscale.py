"""4x AI upscale with realesr-general-x4v3 (Real-ESRGAN release), run through onnxruntime (no torch)."""
import zipfile,pickle,sys,io,numpy as np,onnx,onnxruntime as ort
from onnx import helper as h,numpy_helper as nh,TensorProto as TP
def load(p):
    z=zipfile.ZipFile(p);root=z.namelist()[0].split('/')[0]
    class U(pickle.Unpickler):
        def find_class(s,m,n):
            if n=='_rebuild_tensor_v2': return lambda st,off,size,stride,*a:np.lib.stride_tricks.as_strided(st[off:],size,[x*st.itemsize for x in stride]).copy()
            if n=='OrderedDict': import collections;return collections.OrderedDict
            if n.endswith('Storage'): return n
            raise pickle.UnpicklingError(m+n)
        def persistent_load(s,i): return np.frombuffer(z.read(f'{root}/data/{i[2]}'),{'FloatStorage':'<f4','HalfStorage':'<f2'}[i[1]])
    d=U(io.BytesIO(z.read(f'{root}/data.pkl'))).load();return d.get('params',d.get('params_ema',d))
def model(p):
    w=load(p);n=[];ini=[];cur='x';ids=sorted({int(k.split('.')[1]) for k in w})
    for i in ids:
        a=w[f'body.{i}.weight'].astype('f4')
        if a.ndim==4:
            ini+=[nh.from_array(a,f'w{i}'),nh.from_array(w[f'body.{i}.bias'].astype('f4'),f'b{i}')];n.append(h.make_node('Conv',[cur,f'w{i}',f'b{i}'],[f'o{i}'],pads=[1]*4,kernel_shape=[3,3]))
        else: ini.append(nh.from_array(a.reshape(-1,1,1),f'w{i}'));n.append(h.make_node('PRelu',[cur,f'w{i}'],[f'o{i}']))
        cur=f'o{i}'
    ini.append(nh.from_array(np.array([1,1,4,4],'f4'),'sc'))
    n+=[h.make_node('DepthToSpace',[cur],['ps'],blocksize=4,mode='CRD'),h.make_node('Resize',['x','','sc'],['up'],mode='nearest',coordinate_transformation_mode='asymmetric',nearest_mode='floor'),h.make_node('Add',['ps','up'],['y'])]
    g=h.make_graph(n,'g',[h.make_tensor_value_info('x',TP.FLOAT,[1,3,None,None])],[h.make_tensor_value_info('y',TP.FLOAT,None)],ini)
    m=h.make_model(g,opset_imports=[h.make_opsetid('',17)]);m.ir_version=9;return ort.InferenceSession(m.SerializeToString())
def up(s,im,T=320,P=16):
    a=np.asarray(im.convert('RGB'),'f4')/255;H,W=a.shape[:2];o=np.zeros((H*4,W*4,3),'u1')
    for y in range(0,H,T):
        for x in range(0,W,T):
            y0,x0=max(0,y-P),max(0,x-P);r=s.run(None,{'x':a[y0:y+T+P,x0:x+T+P].transpose(2,0,1)[None]})[0][0].transpose(1,2,0)
            b=r[(y-y0)*4:(y-y0+min(T,H-y))*4,(x-x0)*4:(x-x0+min(T,W-x))*4];o[y*4:y*4+b.shape[0],x*4:x*4+b.shape[1]]=(b.clip(0,1)*255+.5).astype('u1')
    from PIL import Image;return Image.fromarray(o)
