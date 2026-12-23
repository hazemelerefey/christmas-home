import sys; sys.path.insert(0,'/home/user/xmas/blender')
from lib import *
import shutil
sc=reset(); C='/home/user/xmas/build/firecache'; shutil.rmtree(C,ignore_errors=True); os.makedirs(C)
sc.frame_start=1; sc.frame_end=130; sc.render.fps=30
dom=box('dom',(0,0,.47),(.92,.42,.98))
sel(dom); m=dom.modifiers.new('f','FLUID'); m.fluid_type='DOMAIN'; d=m.domain_settings
d.domain_type='GAS'; d.cache_directory=C; d.resolution_max=88; d.cache_type='ALL'
d.cache_frame_start=1; d.cache_frame_end=130
d.alpha=.6; d.beta=2.2; d.vorticity=.35; d.burning_rate=1.05; d.flame_smoke=0.0; d.flame_vorticity=.6; d.flame_ignition=1.4; d.flame_max_temp=2.6
d.use_adaptive_domain=False; d.use_noise=False; d.time_scale=1.0; d.use_dissolve_smoke=True; d.dissolve_speed=6
for s in ('front','back','left','right','top','bottom'):
    setattr(d,f'use_collision_border_{s}',False)
rng=random.Random(3)
ems=[(-.21,.02,.10,.085),(-.05,-.03,.13,.10),(.12,.02,.12,.095),(.25,0,.09,.07),(.03,.05,.16,.075)]
for i,(x,y,z,r) in enumerate(ems):
    o=sphere(f'e{i}',(0,0,0),r,16,10,scale=(1.15,.65,.42)); o.location=(x,y,z)
    fm=o.modifiers.new('f','FLUID'); fm.fluid_type='FLOW'; f=fm.flow_settings
    f.flow_type='FIRE'; f.flow_behavior='INFLOW'; f.fuel_amount=.95; f.surface_distance=.6; f.use_initial_velocity=True; f.velocity_coord=(0,0,.25)
    # flicker the fuel
    for fr in range(1,131,5):
        f.fuel_amount=.45+.85*rng.random(); f.keyframe_insert('fuel_amount',frame=fr)
        o.location=(x+rng.uniform(-.03,.03),y,z); o.keyframe_insert('location',frame=fr)
# log colliders
for i,(p,q,r) in enumerate([((-.33,.03,.06),(.33,.0,.07),.045),((-.25,-.05,.15),(.28,.04,.18),.035)]):
    t=tube(f'log{i}',[p,q],r,10); fm=t.modifiers.new('f','FLUID'); t.modifiers.remove(fm)
bpy.ops.wm.save_as_mainfile(filepath='/home/user/xmas/build/fire.blend')
sel(dom)
with bpy.context.temp_override(object=dom,active_object=dom,selected_objects=[dom]):
    print(bpy.ops.fluid.bake_all())
bpy.ops.wm.save_as_mainfile(filepath='/home/user/xmas/build/fire.blend')
