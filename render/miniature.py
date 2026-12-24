"""Miniature lights. Procedural Cycles studio and animation. Run with Blender or bpy."""
import os, math, random
from math import cos, sin, pi, tau
from pathlib import Path
import bpy
from mathutils import Vector
import json

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.use_denoising = True
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.07
scene.cycles.max_bounces = 3
scene.cycles.diffuse_bounces = 1
scene.cycles.glossy_bounces = 2
scene.cycles.transparent_max_bounces = 8
scene.cycles.sample_clamp_indirect = 3
scene.render.use_persistent_data = True
scene.render.fps = 30
scene.frame_end = 1800
scene.render.image_settings.color_mode = 'RGB'
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.compression = 17
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.world = bpy.data.worlds.new('Dark studio')
scene.world.color = (.008,.017,.025)
rng = random.Random(758)
out = Path(os.environ.get('OUTPUT','out')).resolve()
out.mkdir(exist_ok=True,parents=True)

def mat(name,col,metal=0,rough=.34,emboss=0):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    tree=m.node_tree
    p=tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*col,1)
    p.inputs['Metallic'].default_value=metal
    p.inputs['Roughness'].default_value=rough
    if emboss:
        n=tree.nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value=86
        n.inputs['Detail'].default_value=3
        b=tree.nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value=emboss
        b.inputs['Distance'].default_value=.008
        tree.links.new(n.outputs['Fac'],b.inputs['Height'])
        tree.links.new(b.outputs[0],p.inputs['Normal'])
    return m

def glow(m,rgb,strength):
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Emission Color'].default_value=(*rgb,1)
    p.inputs['Emission Strength'].default_value=strength

def glass():
    m=mat('Blown crystal',(.87,.96,.97),1,.075)
    t=m.node_tree
    p=t.nodes.get('Principled BSDF')
    fr=t.nodes.new('ShaderNodeFresnel')
    fr.inputs['IOR'].default_value=1.46
    mix=t.nodes.new('ShaderNodeMixShader')
    trans=t.nodes.new('ShaderNodeBsdfTransparent')
    trans.inputs[0].default_value=(.958,.985,.985,1)
    t.links.new(fr.outputs[0],mix.inputs[0])
    t.links.new(trans.outputs[0],mix.inputs[1])
    t.links.new(p.outputs[0],mix.inputs[2])
    t.links.new(mix.outputs[0],t.nodes.get('Material Output').inputs[0])
    return m

brass=mat('Brushed champagne',(.76,.41,.127),.94,.255,.105)
jade=mat('Evergreen bakelite',(.01,.085,.064),.15,.29,.15)
seal=mat('Gasket',(.005,.009,.014),.05,.39,.18)
stem=mat('Vitreous support',(.05,.096,.088),.36,.16)
plinth=mat('Forest lacquer',(.008,.029,.032),.29,.265,.16)
cable=mat('Braided forest cord',(.007,.038,.024),0,.395,.24)
glassmat=glass()
nickel=mat('Nickel',(.42,.33,.226),.9,.224,.056)
shunt=mat('Aluminium',(.5,.585,.62),.93,.23,.07)
fil=mat('Centre tungsten',(.093,.045,.017),.76,.34)
other=mat('Neighbouring filaments',(.14,.054,.018),.77,.31)
lead=nickel.copy()
lead.name='Internal leads'

def make(name,data,parent,loc,material=None):
    ob=bpy.data.objects.new(name,data)
    scene.collection.objects.link(ob)
    ob.parent=parent
    ob.location=loc
    if material: ob.data.materials.append(material)
    return ob

def spindle(name,parent,material,profile,xy=(0,0),n=96,flutes=0):
    verts=[]; faces=[]
    for j,(z,r) in enumerate(profile):
        for i in range(n):
            a=tau*i/n
            v=r*(1+.019*sin(flutes*a)) if flutes else r
            verts.append((v*cos(a),v*sin(a),z))
            if j:
                u=(j-1)*n+i; w=(j-1)*n+(i+1)%n
                faces.append((u,w,w+n,u+n))
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.polygons.foreach_set('use_smooth',[True]*len(faces))
    return make(name,mesh,parent,(*xy,0),material)

def ring(parent,m,z,r,thick):
    return spindle('Rolled rim',parent,m,[(z+thick*sin(tau*k/12),r+thick*cos(tau*k/12)) for k in range(13)])

def wire(parent,m,points,r,name='Wire'):
    c=bpy.data.curves.new(name,'CURVE')
    c.dimensions='3D'
    c.bevel_depth=r
    c.bevel_resolution=3
    c.use_fill_caps=True
    path=c.splines.new('POLY')
    path.points.add(len(points)-1)
    path.points.foreach_set('co',[f for p in points for f in (*p,1)])
    return make(name,c,parent,(0,0,0),m)

def ball(parent,m,xyz,r):
    o=spindle('Bead',parent,m,[(r*sin(a),r*cos(a)) for a in [pi*(i/14-.5) for i in range(15)]],n=32)
    o.location=xyz
    return o

def light(kind,loc,energy,r,rgb,target=None,height=0,parent=None):
    data=bpy.data.lights.new('Studio',kind)
    data.energy=energy; data.color=rgb
    if kind=='AREA':
        data.shape='RECTANGLE'
        data.size=r; data.size_y=height or r
    else: data.shadow_soft_size=r
    ob=make(kind,data,parent,loc)
    if target is not None: ob.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    return ob

light('AREA',(-4,-3,5.2),445,1.1,(1,.78,.55),(0,0,1.7),6)
light('AREA',(4.5,1,4),650,.86,(.47,.82,1),(0,0,2),5)
light('AREA',(-1,3.4,5.4),440,3,(1,.68,.33),(0,0,1),2)
light('AREA',(2.3,-4,3.9),96,.26,(1,.91,.75),(0,0,1.8),4.8)
spindle('Counter',None,plinth,[(-.35,14),(0,14),(0,.0001)])
bulbs=[]
step=1.48
for i in range(-4,5):
    x=step*i
    root=make('Lamp %d'%i,None,None,(x,0,0))
    shell=make('Removable bulb',None,root,(0,0,0))
    if i==0: centre=shell
    spindle('Foot',root,brass,[(.01,.001),(.01,.39),(.026,.421),(.075,.421),(.092,.4),(.104,.312)])
    spindle('Socket',root,jade,[(.084,.35),(.11,.39),(.22,.375),(.67,.385),(.708,.412),(.804,.407),(.82,.39),(.82,.29),(.809,.279),(.225,.266),(.22,.001)])
    spindle('Knurl',root,jade,[(.204,.369),(.22,.385),(.635,.395),(.659,.38)],n=256,flutes=48)
    ring(root,brass,.17,.375,.012)
    ring(root,brass,.712,.40,.018)
    ring(root,brass,.794,.4,.014)
    spindle('Contact sleeve',shell,seal,[(.36,.001),(.36,.192),(.402,.223),(.848,.23)])
    spindle('Plug collar',shell,jade,[(.829,.002),(.829,.359),(.854,.383),(.933,.383),(.967,.333),(.968,.283),(.929,.005)])
    ring(shell,brass,.932,.362,.016)
    ring(shell,seal,.96,.31,.016)
    spindle('Glass envelope',shell,glassmat,[(.91,.287),(.996,.303),(1.14,.317),(1.7,.326),(2.15,.324),(2.31,.318),(2.4,.303),(2.49,.266),(2.553,.21),(2.605,.115),(2.63,.075),(2.68,.034),(2.685,.001)],n=128)
    spindle('Glass pinch',shell,stem,[(.924,.251),(.965,.251),(1.055,.227),(1.12,.17),(1.14,.07),(1.14,.002)])
    for s in (-1,1):
        wire(shell,nickel,[(s*.241,0,.795),(s*.241,0,.416),(s*.2,0,.366),(s*.11,0,.366),(s*.11,0,.91)],.018)
        wire(root,brass,[(s*.265,0,.755),(s*.26,0,.554),(s*.27,0,.27)],.019)
        m=lead if not i else nickel
        wire(shell,m,[(s*.1,0,1.065),(s*.149,0,1.35),(s*.15,0,1.58),(s*.203,0,2.059)],.012)
        ball(shell,m,(s*.203,0,2.059),.018)
    # Two flattened wraps around both leads. The oxide contact breaks down in the demonstration.
    pts=[]
    for j in range(249):
        u=j/62
        side=(-1 if int(u)%2 else 1)
        a=pi*(u%1)
        pts.append((side*(.149+.017*sin(a)),.017*side*cos(a),1.393+.026*u))
    wire(shell,shunt if not i else nickel,pts,.0085,'Shunt')
    # Helix and both burned ends.
    def coil(t):
        return (.406*(t-.5),.012*sin(34*pi*t),2.047+.012*cos(34*pi*t)-.135*sin(pi*t))
    for start,end in [(0,.4375),(.5625,1)]+([] if not i else [(.4375,.5625)]):
        wire(shell,other if i else fil,[coil(start+(end-start)*k/220) for k in range(221)],.0048,'Tungsten helix')
    if not i:
        join=wire(shell,fil,[coil(.4375+.125*k/68) for k in range(69)],.0048,'Failure point')
    bulb=light('POINT',(0,0,1.956),0,.143,(1,.409,.101),parent=shell)
    bulbs.append((i,bulb))
    if i!=4:
        for s in [-1,1]:
            wire(root,cable,[(step*t,.08*sin(pi*t)+s*.043*cos(8*pi*t),.152-.06*sin(pi*t)+s*.043*sin(8*pi*t)) for t in [j/99 for j in range(100)]],.042)


# Pin lights deep in a pine green, out-of-focus studio.
velvet=mat('Velvet',(.004,.015,.018),0,.9)
spindle('Distant backdrop',None,velvet,[(-20,22),(22,22)])
colors=[]
for rgb in [(1,.33,.058),(1,.64,.22),(.1,.48,.35),(.95,.056,.021)]:
    m=mat('Bokeh',rgb)
    glow(m,rgb,2.85)
    colors.append(m)
for j in range(135):
    x=rng.uniform(-15,15); y=rng.uniform(6,14); z=rng.uniform(.2,8.5)
    ball(None,rng.choice(colors), (x,y,z),rng.uniform(.045,.16))
cam=make('Macro lens',bpy.data.cameras.new('Macro'),None,(0,0,0))
scene.camera=cam
cam.data.sensor_fit='HORIZONTAL'
cam.data.sensor_width=36
cam.data.dof.use_dof=True
cam.data.dof.aperture_blades=9
cam.data.dof.aperture_ratio=1
cam.data.clip_start=.015

def smooth(t):
    t=min(1,max(0,t))
    return t*t*(3-2*t)

# Shot starts in 30 fps frames, with horizontal FOV width, target Z,
# azimuth, elevation, focus X, and lens f-stop in miniature set units.
shots=[
 (0,    1.14,1.726,-11, 3,0,.24),
 (72,   3.96,1.43,  10, 5,0,.14),
 (180,  4.25,1.65,   0, 7,0,.16),
 (302,  2.18,1.285, 26,23,0,.28),
 (357,  4.25,1.65,   0, 7,0,.16),
 (500,  5.90,1.13, -42,27,.05,.34),
 (639,  4.16,1.55, -13, 3,0,.28),
 (773,  1.26,1.751, 14, 2,0,.29),
 (817,   .64,1.96,  -6, 5,0,.65),
 (895,   .92,1.735,  0, 0,0,.54),
 (964,   .61,1.458, 12, 7,0,.57),
 (1074,  .78,1.577, -8, 3,0,.54),
 (1122,  .45,1.453, 22,13,0,.92),
 (1215,  .74,1.84,   0, 4,0,.56),
 (1270,  .76,1.672,-10, 1,0,.66),
 (1350,  .51,1.464, 18, 8,0,.77),
 (1415,  .89,1.676,  0, 0,0,.62),
 (1497,  1.71,1.286,16,12,0,.35),
 (1587,  4.37,1.70,  0, 6,0,.13),
 (1647,  1.38,1.637, -9, 2,0,.3),
 (1728,  3.85,1.444,  7, 4,0,.18)
]

def animate(f,key=False):
    shot=max(k for k,info in enumerate(shots) if info[0]<=f)
    start,width,z,angle,elev,x,ap=shots[shot]
    length=shots[shot+1][0]-start if shot+1<len(shots) else 1800-start
    u=(f-start)/length
    if shot in (5,10,12,15):
        angle+=u*([32,-29,-34,-31][(5,10,12,15).index(shot)])
    dist=width*2.55
    a=math.radians(angle); el=math.radians(elev)
    aim=Vector((x,0,z))
    cam.location=aim+Vector((sin(a)*cos(el),-cos(a)*cos(el),sin(el)))*dist
    cam.rotation_euler=(aim-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=91.8
    cam.data.dof.aperture_fstop=ap
    cam.data.dof.focus_distance=dist
    rise=smooth((f-232)/49)-smooth((f-371)/47)+smooth((f-1522)/54)-smooth((f-1593)/42)
    centre.location.z=rise*1.34
    centre.rotation_euler.z=.07*sin(rise*pi)
    active=500<=f<1246
    contact=rise<.234 and not (1246<=f<1371)
    join.hide_render=not active
    join.hide_viewport=not active
    glow(other,(1,.46,.10),46 if contact else 0)
    glow(fil,(1,.47,.09), (100 if f>=1242 else 28) if active else 0)
    glow(shunt,(.016,.76,.62), (6 if 1371<=f<1497 or 1647<=f<1728 else 0))
    glow(lead,(.016,.76,.62),0)
    for i,ob in bulbs:
        ob.data.energy=(3.8 if i else 2.35) if (contact if i else active) else 0
    if key:
        for ob,st in [(centre,'location'),(centre,'rotation_euler'),(cam,'location'),(cam,'rotation_euler'),(cam.data.dof,'focus_distance'),(cam.data.dof,'aperture_fstop'),(join,'hide_render'),(join,'hide_viewport')]:
            ob.keyframe_insert(data_path=st,frame=f+1)
        for i,ob in bulbs: ob.data.keyframe_insert(data_path='energy',frame=f+1)
        for m in (fil,other,shunt):
            m.node_tree.nodes.get('Principled BSDF').inputs['Emission Strength'].keyframe_insert(data_path='default_value',frame=f+1)
    return shot

def frame(f,w,samples):
    animate(f)
    scene.render.resolution_x=w
    scene.render.resolution_y=w*16//9
    scene.render.resolution_percentage=100
    scene.cycles.samples=samples
    scene.render.filepath=str(out/('r%04d.png'%f))
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)

if os.environ.get('PROOF'):
    for f in map(int,os.environ['PROOF'].split(',')): frame(f,int(os.getenv('W','360')),int(os.getenv('S','6')))


# Held compositions are rendered oversize for the finishing lens moves.
# The reverse insert shares its full 3D motion with the extraction.
def schedule():
    held={a[0] for i,a in enumerate(shots) if i not in (2,4,18)}
    held.update([1243,1246,1371])
    orbit=set()
    for index,stride in ((5,6),(10,6),(12,6),(15,5)):
        last=shots[index+1][0]-1
        orbit.update(range(shots[index][0],last,stride))
        orbit.add(last)
    travel=set(range(232,282,2))|{281}|set(range(1522,1577,2))
    return sorted((f,1080 if f in held-orbit else 810,11 if f in held-orbit else 6)
                  for f in held|orbit|travel)

def source():
    change={0,231,282,370,418,1241,1242,1245,1246,1370,1371,1521,1577,1592,1636,1799}
    for k,s in enumerate(shots):
        change.add(s[0])
        if k: change.add(s[0]-1)
    for f in sorted(change|{i[0] for i in schedule()}|set(range(371,418))|set(range(1593,1636))):
        animate(f,True)
    scene.frame_set(1)
    scene.render.resolution_x=1080
    scene.render.resolution_y=1920
    scene.render.resolution_percentage=100
    scene.cycles.samples=16
    scene.render.filepath='//frames/f'
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'scene.blend'),compress=True)
    (out/'shots.json').write_text(json.dumps(dict(shots=shots,schedule=schedule()),indent=2))

if 'SHARD' in os.environ:
    index=int(os.environ['SHARD'])
    count=int(os.environ['SHARDS'])
    plan=schedule()
    if os.environ.get("RECOVER_FIRST")=="true":
        plan=plan[0::16]
    work=plan[index::count]
    print('Render plan',work,flush=True)
    for f,w,samples in work: frame(f,w,samples)
    if index==0: source()

