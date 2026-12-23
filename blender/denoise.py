import sys; sys.path.insert(0,'/home/user/xmas/blender')
from lib import *
def denoise(a):
    """OIDN through the compositor; a = HxWx3 float32 (bottom-up)"""
    sc=reset(); H,W,_=a.shape
    im=bpy.data.images.new('n',W,H,float_buffer=True); q=np.ones((H,W,4),np.float32); q[...,:3]=a; im.pixels.foreach_set(q.ravel()); im.filepath_raw=OUT+'/_dn_in.exr'; im.file_format='OPEN_EXR'; im.save()
    src=bpy.data.images.load(OUT+'/_dn_in.exr')
    t=bpy.data.node_groups.new('c','CompositorNodeTree'); sc.compositing_node_group=t; sc.render.use_compositing=True; sc.render.compositor_device='CPU'
    i=t.nodes.new('CompositorNodeImage'); i.image=src; d=t.nodes.new('CompositorNodeDenoise'); 
    t.interface.new_socket('Image',in_out='OUTPUT',socket_type='NodeSocketColor'); o=t.nodes.new('NodeGroupOutput'); t.links.new(i.outputs[0],d.inputs[0]); t.links.new(d.outputs[0],o.inputs[0])
    try: d.inputs['HDR'].default_value=True
    except Exception as e: print(e)
    sc.render.engine='CYCLES'; sc.cycles.samples=1; sc.render.resolution_x=W; sc.render.resolution_y=H; sc.render.resolution_percentage=100; cam=bpy.data.cameras.new('c'); sc.camera=link(bpy.data.objects.new('c',cam))
    sc.render.image_settings.file_format='OPEN_EXR'; sc.render.image_settings.color_depth='32'; sc.view_settings.view_transform='Raw'; sc.render.filepath=OUT+'/_dn_out.exr'; bpy.ops.render.render(write_still=True)
    r=bpy.data.images.load(OUT+'/_dn_out.exr'); p=np.empty(W*H*4,np.float32); r.pixels.foreach_get(p); return p.reshape(H,W,4)[...,:3]
if __name__=='__main__':
    n=512; y,x=np.mgrid[0:n,0:n]/n; base=np.stack([x,y,x*y],-1); a=(base*np.random.gamma(2,.5,(n,n,1))).astype(np.float32); r=denoise(a); print('err in',np.abs(a-base).mean(),'out',np.abs(r-base).mean())
