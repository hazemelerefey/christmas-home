# moon, soft fill and blue hour sky: the same light for the far view, the fir cards and the garden
import bpy, math, numpy as np
from mathutils import Vector
def link(o): bpy.context.scene.collection.objects.link(o); return o
def sky(ph,el): # degrees -> linear rgb, the same formula is in the app's sky shader
    e=np.clip(el,0,90)/90; g=lambda a:np.array(a)[None]; ph=np.asarray(ph,float).ravel(); e=e.ravel(); c=g([.010,.024,.078])+(g([.042,.098,.250])-g([.010,.024,.078]))*np.exp(-e*4.2)[:,None]+g([.105,.150,.225])*np.exp(-e*15.)[:,None]; ro=np.exp(-(((ph-97+180)%360-180)/62)**2)
    return c+g([.52,.185,.215])*(ro*np.exp(-e*12.5))[:,None]+g([.42,.20,.06])*(ro*np.exp(-e*34.))[:,None]
def apply(sc,moon=1.25):
    l=bpy.data.lights.new('moon','SUN'); l.energy=moon; l.color=(.62,.77,1); l.angle=.02; q=link(bpy.data.objects.new('moon',l)); p=math.radians(35); e=math.radians(27); d=Vector((-math.sin(p)*math.cos(e),-math.cos(p)*math.cos(e),math.sin(e))); q.rotation_euler=d.to_track_quat('Z','Y').to_euler()
    # a wide soft fill from behind the house keeps faces that look at us readable
    l=bpy.data.lights.new('fill','SUN'); l.energy=.42; l.color=(.62,.66,1); l.angle=1.2; q=link(bpy.data.objects.new('fill',l)); d=Vector((.45,.75,.62)); q.rotation_euler=d.to_track_quat('Z','Y').to_euler()
    W,Hh=512,256; img=bpy.data.images.new('sky',W,Hh,float_buffer=True); u=(np.arange(W)+.5)/W; v=(np.arange(Hh)+.5)/Hh; a=(u-.5)*2*np.pi; X,Yy=np.meshgrid(a,(v-.5)*180); dx=-np.sin(X)*-1; # equirect: u=.5 looks to -y... mapped below
    ex=np.sin(X); ey=-np.cos(X); ph=np.degrees(np.arctan2(-ex,-ey)); c=sky(ph,np.maximum(0,Yy)).reshape(Hh,W,3); c[Yy<0]*=.5; img.pixels.foreach_set(np.concatenate([c,np.ones((Hh,W,1))],-1).astype(np.float32).ravel()); w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; nt=w.node_tree; nt.nodes.clear(); o=nt.nodes.new('ShaderNodeOutputWorld'); b=nt.nodes.new('ShaderNodeBackground'); t=nt.nodes.new('ShaderNodeTexEnvironment'); t.image=img; nt.links.new(t.outputs[0],b.inputs[0]); nt.links.new(b.outputs[0],o.inputs[0]); b.inputs[1].default_value=1.0
    g=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); nt.links.new(g.outputs['Generated'],mp.inputs[0]); mp.inputs['Rotation'].default_value=(0,0,math.radians(0)); nt.links.new(mp.outputs[0],t.inputs[0]); return b

