import bpy,sys,math,random
from mathutils import Vector as V,Matrix,noise
view,out,W,H,spp=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5])
random.seed(7);R=random.uniform
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene;S.render.engine='CYCLES';C=S.cycles
C.samples=spp;C.use_denoising=True;C.max_bounces=8;C.caustics_reflective=False;C.sample_clamp_indirect=4
S.render.resolution_x,S.render.resolution_y=W,H;S.render.filepath=out;S.view_settings.view_transform='AgX'
S.view_settings.look='AgX - Medium High Contrast';S.view_settings.exposure=.42
def lin(h):
    h=h.lstrip('#');c=[int(h[i:i+2],16)/255 for i in(0,2,4)]
    return tuple(x/12.92 if x<.04045 else((x+.055)/1.055)**2.4 for x in c)+(1,)
def mat(name,col=None,**k):
    m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links
    p=next(x for x in n if x.type=='BSDF_PRINCIPLED')
    if col:p.inputs['Base Color'].default_value=lin(col)
    for a,b in k.items():p.inputs[a.replace('_',' ')].default_value=b
    return m,n,l,p
def ramp(n,stops):
    r=n.new('ShaderNodeValToRGB');e=r.color_ramp.elements
    while len(e)<len(stops):e.new(.5)
    for x,(p,c) in zip(e,stops):x.position=p;x.color=lin(c)
    return r
def bump(n,l,p,src,s,d=.02):
    b=n.new('ShaderNodeBump');b.inputs['Strength'].default_value=s;b.inputs['Distance'].default_value=d
    l.new(src,b.inputs['Height']);l.new(b.outputs[0],p.inputs['Normal'])
def noi(n,l,scale,co,detail=6,sc=None,dist=0):
    t=n.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=scale;t.inputs['Detail'].default_value=detail;t.inputs['Distortion'].default_value=dist
    if sc:
        m=n.new('ShaderNodeMapping');m.inputs['Scale'].default_value=sc;l.new(co,m.inputs[0]);co=m.outputs[0]
    l.new(co,t.inputs['Vector']);return t.outputs[0]
def obj(name,v,f,m,uv=None,sub=0):
    me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);me.materials.append(m)
    for p in me.polygons:p.use_smooth=True
    if uv:
        u=me.uv_layers.new()
        for lp in me.loops:u.data[lp.index].uv=uv[lp.vertex_index]
    o=bpy.data.objects.new(name,me);S.collection.objects.link(o)
    if sub:
        s=o.modifiers.new('s','SUBSURF');s.levels=s.render_levels=sub
    return o
def lathe(name,prof,m,x=0,y=0,z=0,seg=72,sub=1,wob=0):
    v=[(x+r*math.cos(a)*(1+wob*math.sin(3*a+h)),y+r*math.sin(a),z+h+(wob*.5*math.sin(2*a+1) if wob else 0)) for r,h in prof for a in[2*math.pi*i/seg for i in range(seg)]]
    f=[(j*seg+i,j*seg+(i+1)%seg,(j+1)*seg+(i+1)%seg,(j+1)*seg+i) for j in range(len(prof)-1) for i in range(seg)]
    return obj(name,v,f,m,sub=sub)
# --- petals
PM={}
def petal_mat(a,b):
    if (a,b) in PM:return PM[a,b]
    m,n,l,p=mat('petal',Roughness=.55);p.inputs['Specular IOR Level'].default_value=.25
    u=n.new('ShaderNodeUVMap');sep=n.new('ShaderNodeSeparateXYZ');l.new(u.outputs[0],sep.inputs[0])
    r=ramp(n,[(0,a),(.55,b),(1,b)]);l.new(sep.outputs[0],r.inputs[0])
    st=noi(n,l,9,u.outputs[0],3,(.35,3,1))
    mx=n.new('ShaderNodeMix');mx.data_type='RGBA';mx.blend_type='MULTIPLY';mx.inputs[0].default_value=.3
    g=ramp(n,[(.3,'#dcdcdc'),(.7,'#ffffff')]);l.new(st,g.inputs[0]);l.new(r.outputs[0],mx.inputs[6]);l.new(g.outputs[0],mx.inputs[7])
    l.new(mx.outputs[2],p.inputs['Base Color']);l.new(r.outputs[0],p.inputs['Emission Color']);p.inputs['Emission Strength'].default_value=.09;bump(n,l,p,st,.35)
    t=n.new('ShaderNodeBsdfTranslucent');l.new(mx.outputs[2],t.inputs[0]);ms=n.new('ShaderNodeMixShader');ms.inputs[0].default_value=.45
    o=next(x for x in n if x.type=='OUTPUT_MATERIAL');l.new(p.outputs[0],ms.inputs[1]);l.new(t.outputs[0],ms.inputs[2]);l.new(ms.outputs[0],o.inputs[0])
    PM[a,b]=m;return m
def frame(d,roll=0):
    q=V(d).to_track_quat('Z','Y');return q.to_matrix().to_4x4()@Matrix.Rotation(roll,4,'Z')
def petals(name,specs,m,M,nu=9,nv=6,sub=1):
    """spec: az, r0, z0, length, width, th0, th1 (angle from axis), cup, tip, ruffle"""
    vs,fs,uv=[],[],[]
    for az,r0,z0,L,Wd,t0,t1,cup,tip,ruf in specs:
        b=len(vs);r,z=r0,z0;sd=R(0,99);tw=R(-.12,.12)
        for i in range(nu):
            u=i/(nu-1);th=t0+(t1-t0)*u
            if i:r+=math.sin(th)*L/(nu-1);z+=math.cos(th)*L/(nu-1)
            w=Wd*(math.sin(math.pi*min(1,.12+.88*u**.8*tip))**.65) if u<1 else Wd*.28
            for j in range(nv):
                s=j/(nv-1)*2-1
                c=cup*s*s*Wd+ruf*noise.noise(V((u*3,s*2,sd)))*u*Wd+tw*s*Wd*u
                x=r-math.cos(th)*c;zz=z+math.sin(th)*c
                if i==nu-1:x-=0;zz+=0
                y=s*w
                p=M@V((x*math.cos(az)-y*math.sin(az),x*math.sin(az)+y*math.cos(az),zz))
                vs.append(p);uv.append((u,j/(nv-1)))
        for i in range(nu-1):
            for j in range(nv-1):
                k=b+i*nv+j;fs.append((k,k+nv,k+nv+1,k+1))
    return obj(name,vs,fs,m,uv,sub)
green,n,l,p=mat('stem','#5b8a2e',Roughness=.5)
leafm=petal_mat('#4d7d26','#6fa036')
eum=petal_mat('#6d9277','#8fb39a')
cen,_,_,_=mat('cen','#e9a21a',Roughness=.8)
cend,_,_,_=mat('cend','#6b3a12',Roughness=.9)
def balls(pts,m,M):
    vs,fs=[],[]
    for (x,y,z,r) in pts:
        b=len(vs)
        for a,h in((0,1),(1,0),(2,0),(3,0),(4,0),(5,0)):
            q=V((0,0,r*1.5)) if h else V((r*math.cos(a*1.2566),r*math.sin(a*1.2566),0))
            vs.append(M@(V((x,y,z))+q))
        fs+= [(b,b+1+i,b+1+(i+1)%5) for i in range(5)]
    obj('balls',vs,fs,m,sub=1)
def gerbera(M,s,a,b):
    m=petal_mat(a,b);sp=[]
    for k,(cnt,L,th) in enumerate(((24,.82,1.42),(22,.74,1.24),(20,.5,1.0))):
        for i in range(cnt):sp.append(((i+.5*k+R(-.12,.12))/cnt*2*math.pi,.12,.03*k,L*R(.94,1.05)*s,.125*s*(1-.15*k),th-.25+R(-.05,.05),th+.22+R(-.1,.1),.28,.93,.25))
    petals('ger',sp,m,M,8,5)
    pts=[];N=260
    for i in range(N):
        r=.27*s*math.sqrt(i/N);t=i*2.39996;pts.append((r*math.cos(t),r*math.sin(t),.1*s+.05*s*(1-(r/(.27*s))**2)+R(0,.02)*s,.014*s))
    balls(pts[90:],cen,M);balls(pts[:90],cend,M)
def rose(M,s,a,b,N=46):
    m=petal_mat(a,b);sp=[]
    for i in range(N):
        t=i/(N-1);az=i*2.39996+R(-.1,.1)
        th0=.05+1.25*t**1.4;th1=-.75+1.75*t**1.15+R(-.08,.08)
        L=(.42+.36*t)*s;sp.append((az,(.03+.15*t)*s,(.12-.2*t)*s,L,(.15+.25*t)*s,th0,th1,.42-.1*t,.86,.35))
    petals('rose',sp,m,M,9,7)
def tulip(M,s,a,b):
    m=petal_mat(a,b);sp=[]
    for i in range(6):sp.append((i*math.pi/3,.07*s,(i%2)*.01,1.12*s,.36*s,.95 if i%2 else 1.05,-.42 if i%2 else -.3,.6,.93,.12))
    petals('tul',sp,m,M,11,8,2)
def tube(pts,r,m):
    c=bpy.data.curves.new('t','CURVE');c.dimensions='3D';c.bevel_depth=r;c.bevel_resolution=4;c.resolution_u=16
    s=c.splines.new('BEZIER');s.bezier_points.add(len(pts)-1)
    for b,q in zip(s.bezier_points,pts):b.co=q;b.handle_left_type=b.handle_right_type='AUTO'
    c.materials.append(m);o=bpy.data.objects.new('t',c);S.collection.objects.link(o)
def leaf(pos,d,L,w,m=None,roll=0):petals('leaf',[(0,0,0,L,w,.15,R(.5,1.0),-.25,.97,.3)],m or leafm,Matrix.Translation(pos)@frame(d,roll),12,6)
# --- props
def vase(x,y):
    m,n,l,p=mat('cer','#f4ede2',Roughness=.22);p.inputs['Coat Weight'].default_value=.5
    co=n.new('ShaderNodeTexCoord').outputs['Object'];sp=noi(n,l,16,co,2);r=ramp(n,[(.27,'#a98b6c'),(.31,'#f4ede2')]);l.new(sp,r.inputs[0]);l.new(r.outputs[0],p.inputs['Base Color'])
    bump(n,l,p,noi(n,l,2.2,co,2,(1,1,5)),.25,.06)
    pr=[(0,0),(.5,0),(.62,.03),(.8,.2),(.98,.55),(1.04,.95),(.98,1.35),(.8,1.72),(.56,1.98),(.43,2.15),(.4,2.32),(.44,2.48),(.52,2.56),(.5,2.59),(.44,2.54),(.36,2.35),(.38,2.1),(.6,1.8)]
    lathe('vase',pr,m,x,y,sub=2)
    top=V((x,y,2.5))
    F=[('g',-.05,3.0,-.55,.98,'#ff8a1f','#ff5a1c'),('r',-.95,2.55,-.5,.92,'#ffa8c4','#ff3f8c'),('r',.95,2.5,-.45,.9,'#fff27a','#ffe833'),
       ('g',-.45,1.72,-.95,.9,'#ffe96b','#ffd21a'),('g',.68,1.62,-.9,.88,'#ff86bd','#f5268c'),('r',.12,2.25,-.95,.86,'#fff4e4','#fffdf8'),
       ('t',-1.55,2.2,-.2,.72,'#ffb02e','#ff3b24'),('t',1.65,2.15,-.1,.72,'#ffb6d3','#ff4f97'),('t',-.72,3.55,.15,.72,'#ffc94a','#ff3b24'),('t',.75,3.5,.1,.72,'#ffb6d3','#ff4f97'),
       ('r',-1.4,1.42,-.45,.66,'#ffc09a','#ff7043'),('r',1.42,1.35,-.5,.66,'#eab4ff','#c45cf5'),('g',.35,3.55,.4,.72,'#fff','#ffffff')]
    for k,dx,dz,dy,s,a,b in F:
        a=a if len(a)>4 else '#fff6d8'
        q=top+V((dx,dy,dz-.6))
        d=V((dx*.55,-1.0 if k!='t' else -.25,.55 if k!='t' else 1.5)).normalized()
        M=Matrix.Translation(q)@frame(d,R(0,6))
        {'g':gerbera,'r':rose,'t':tulip}[k](M,s,a,b)
        tube([(x+dx*.12,y+R(-.1,.1),1.4),(x+dx*.18,y+dy*.12,2.5),q-d*.5*(.7 if k!='t' else 1)-V((dx*.1,0,.2)),q],.035,green)
    for i in range(30):
        a=i*2.39996;e=R(.15,1.1);d=V((math.cos(a)*math.cos(e),math.sin(a)*math.cos(e)*.7,math.sin(e)))
        leaf(top+d*R(.1,.75)+V((0,0,.15)),d,R(1.0,1.5),R(.2,.3),roll=R(-1,1))
    for sx,sz,bend in((-1,1.9,.6),(1,1.7,.65),(-1,3.2,.35),(1,3.3,.35)):
        pts=[top+V((sx*bend*3.4*t,-.1-.3*t,sz*t-.9*bend*t*t)) for t in(0,.35,.7,1)]
        tube(pts,.022,green)
        for i in range(9):
            t=.3+.7*i/8;q=top+V((sx*bend*3.4*t,-.1-.3*t,sz*t-.9*bend*t*t))
            for sg in(-1,1):leaf(q,V((sx*.6,sg*.7-.3,.5*sg+.3)),R(.42,.55)*(1.15-.5*t),R(.17,.21)*(1.15-.5*t),eum,R(-.5,.5))
    wm,_,_,_=mat('bb','#ffffff',Roughness=.7)
    for i in range(16):
        a=R(.25,2.9);q=top+V((math.cos(a)*R(1.4,2.2),R(-.6,.1),.7+math.sin(a)*R(1.4,2.5)));tube([top,(top+q)/2+V((0,0,.3)),q],.008,green)
        for j in range(9):
            w=q+V((R(-.22,.22),R(-.15,.15),R(-.12,.25)));bpy.ops.mesh.primitive_uv_sphere_add(radius=R(.03,.055),segments=10,ring_count=6,location=w);bpy.context.object.data.materials.append(wm);tube([q-V((0,0,.2)),w],.005,green)
brass,n,l,p=mat('brass','#d9a441',Metallic=1.0,Roughness=.22);co=n.new('ShaderNodeTexCoord').outputs['Object'];bn=noi(n,l,5,co,6);rr=n.new('ShaderNodeMapRange');rr.inputs[3].default_value=.13;rr.inputs[4].default_value=.36;l.new(bn,rr.inputs[0]);l.new(rr.outputs[0],p.inputs['Roughness'])
wax,n,l,p=mat('wax','#fbf0dc',Roughness=.4);p.inputs['Subsurface Weight'].default_value=1;p.inputs['Subsurface Radius'].default_value=(.35,.2,.1);p.inputs['Subsurface Scale'].default_value=1
wick,_,_,_=mat('wick','#1c1008',Roughness=.9)
fl=bpy.data.materials.new('flame');fl.use_nodes=True;n=fl.node_tree.nodes;l=fl.node_tree.links;n.clear()
tc=n.new('ShaderNodeTexCoord');sx=n.new('ShaderNodeSeparateXYZ');l.new(tc.outputs['Generated'],sx.inputs[0]);r=ramp(n,[(0,'#3a62ff'),(.14,'#ff8a24'),(.4,'#ffd888'),(.75,'#ffbe55'),(1,'#ff7a1c')]);l.new(sx.outputs[2],r.inputs[0])
em=n.new('ShaderNodeEmission');l.new(r.outputs[0],em.inputs[0]);em.inputs[1].default_value=9;tr=n.new('ShaderNodeBsdfTransparent');lw=n.new('ShaderNodeLayerWeight');lw.inputs[0].default_value=.35
ms=n.new('ShaderNodeMixShader');l.new(lw.outputs['Facing'],ms.inputs[0]);l.new(em.outputs[0],ms.inputs[1]);l.new(tr.outputs[0],ms.inputs[2]);o=n.new('ShaderNodeOutputMaterial');l.new(ms.outputs[0],o.inputs[0])
FL=[]
def candle(x,y,prof,z,h):
    lathe('stick',prof,brass,x,y,sub=2)
    lathe('wax',[(0,-.3),(.2,-.3),(.2,0),(.195,h*.5),(.185,h-.05),(.17,h),(.13,h+.005),(.09,h-.07),(0,h-.09)],wax,x,y,z,sub=2,wob=.025)
    t=z+h
    tube([(x,y,t-.1),(x+.005,y,t+.05),(x+.03,y,t+.14)],.013,wick)
    f=lathe('fl',[(0,0),(.045,.03),(.082,.12),(.088,.2),(.068,.32),(.035,.45),(.012,.55),(0,.62)],fl,x+.015,y,t+.05,24,2);f.visible_shadow=False
    li=bpy.data.lights.new('c','POINT');li.energy=38;li.color=(1,.55,.22);li.shadow_soft_size=.08;lo=bpy.data.objects.new('c',li);lo.location=(x+.015,y,t+.35);S.collection.objects.link(lo);FL.append((x,y,t+.3))
def sticks(x,y):
    a=[(0,0),(.78,0),(.82,.04),(.8,.1),(.62,.16),(.36,.22),(.2,.32),(.13,.46),(.12,.6),(.2,.68),(.25,.76),(.2,.84),(.11,.92),(.1,1.3),(.12,1.7),(.19,1.86),(.24,1.94),(.19,2.02),(.12,2.1),(.16,2.2),(.38,2.28),(.45,2.33),(.44,2.37),(.27,2.36),(.26,2.5),(.27,2.62),(.24,2.63),(.22,2.55),(.21,2.4),(0,2.4)]
    b=[(r,h if h<.92 else h-.98 if h>1.7 else .93) for r,h in a if not .92<h<1.86]
    candle(x-.45,y+.35,a,2.4,2.0);candle(x+.75,y-.55,b,1.42,1.5)
# --- view configs: vase xy, candle xy, camera loc, target, vertical fov
cfg={'wide':((-4.6,-.3),(4.5,-.1),(0,-18.5,5.2),(0,0,2.35),33),
     'square':((-3.0,-.1),(3.15,0),(0,-19,6.2),(0,0,1.75),33),
     'tall':((-1.5,-.1),(1.75,0),(0,-19,9.4),(0,0,.75),39)}
vp,cp,cl,ct,fov=cfg[view]
vase(*vp);sticks(*cp)
# fallen petals
for i in range(9):
    a,b=random.choice([('#ff9ab8','#ff2f7d'),('#ffe27a','#ffc414'),('#ffb02e','#ff5a1c')])
    q=(vp[0]+R(-1.7,1.9),vp[1]+R(-2.4,-1.0),.05);petals('fall',[(0,0,0,R(.35,.5),R(.13,.18),1.2,1.75,.3,.9,.3)],petal_mat(a,b),Matrix.Translation(q)@Matrix.Rotation(R(0,6),4,'Z'))
# table
m,n,l,p=mat('wood',Roughness=.42);co=n.new('ShaderNodeTexCoord').outputs['Object']
bk=n.new('ShaderNodeTexBrick');bk.inputs['Scale'].default_value=1;bk.inputs['Brick Width'].default_value=23;bk.inputs['Row Height'].default_value=2.3;bk.inputs['Mortar Size'].default_value=.018;bk.inputs['Mortar Smooth'].default_value=.6
bk.inputs['Color1'].default_value=(.0,.0,.0,1);bk.inputs['Color2'].default_value=(1,1,1,1);bk.offset=.37;l.new(co,bk.inputs[0])
off=n.new('ShaderNodeVectorMath');off.operation='MULTIPLY_ADD';off.inputs[1].default_value=(37,3,11);l.new(bk.outputs[0],off.inputs[0]);l.new(co,off.inputs[2]);c2=off.outputs[0]
g1=noi(n,l,1.3,c2,9,(.16,1.8,1),1.4);g2=noi(n,l,7,c2,8,(.07,5,1))
r1=ramp(n,[(.3,'#7a4622'),(.5,'#a9693a'),(.7,'#c98d56')]);l.new(g1,r1.inputs[0]);r2=ramp(n,[(.35,'#8a6a50'),(.6,'#ffffff')]);l.new(g2,r2.inputs[0])
mx=n.new('ShaderNodeMix');mx.data_type='RGBA';mx.blend_type='MULTIPLY';mx.inputs[0].default_value=.6;l.new(r1.outputs[0],mx.inputs[6]);l.new(r2.outputs[0],mx.inputs[7])
mo=n.new('ShaderNodeMix');mo.data_type='RGBA';l.new(bk.outputs[1],mo.inputs[0]);l.new(mx.outputs[2],mo.inputs[6]);mo.inputs[7].default_value=lin('#3a1d0e');l.new(mo.outputs[2],p.inputs['Base Color'])
bump(n,l,p,g2,.18,.02)
obj('table',[(-40,-30,0),(40,-30,0),(40,2.6,0),(-40,2.6,0)],[(0,1,2,3)],m)
m,n,l,p=mat('wall',Roughness=.9);co=n.new('ShaderNodeTexCoord').outputs['Object'];w=noi(n,l,.35,co,8,None,.6);r=ramp(n,[(.3,'#e6b694'),(.7,'#f3cfb2')]);l.new(w,r.inputs[0]);l.new(r.outputs[0],p.inputs['Base Color']);bump(n,l,p,noi(n,l,1.6,co,12,None,.8),.45,.08)
obj('wall',[(-40,2.6,-1),(40,2.6,-1),(40,2.6,30),(-40,2.6,30)],[(0,1,2,3)],m)
# light: window sun through mullions + soft fill
def light(kind,loc,tgt,e,col,size):
    li=bpy.data.lights.new('l',kind);li.energy=e;li.color=col
    if kind=='AREA':li.size=size
    else:li.angle=size
    o=bpy.data.objects.new('l',li);o.location=loc;o.rotation_euler=(V(tgt)-V(loc)).to_track_quat('-Z','Y').to_euler();S.collection.objects.link(o)
sun=V((-13,-14,12));aim=V((.6,2.6,4.2));light('SUN',sun,aim,3.3,(1,.80,.58),.022)
light('AREA',(-11,-10,9),(0,0,2),1150,(1,.93,.86),7);light('AREA',(9,-14,10),(0,0,1),330,(1,.86,.74),9)
d=(aim-sun).normalized();c=sun+d*4;q=d.to_track_quat('-Z','Y').to_matrix().to_4x4();gm,_,_,_=mat('gobo','#000000');vs,fs=[],[]
def rect(x0,x1,y0,y1):
    b=len(vs);vs.extend([V((x0,y0,0)),V((x1,y0,0)),V((x1,y1,0)),V((x0,y1,0))]);fs.append((b,b+1,b+2,b+3))
ww,wh=(5.2,3.9) if view=='wide' else (3.8,4.4)
rect(-40,-ww,-40,40);rect(ww,40,-40,40);rect(-ww,ww,wh,40);rect(-ww,ww,-40,-wh-2)
for x in(-ww/3,ww/3):rect(x-.12,x+.12,-9,9)
rect(-ww,ww,1.2,1.4)
g=obj('gobo',vs,fs,gm);g.matrix_world=Matrix.Translation(c)@q;g.visible_camera=False;g.visible_diffuse=False;g.visible_glossy=False
w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(1,.88,.78,1);w.node_tree.nodes['Background'].inputs[1].default_value=.42
cam=bpy.data.cameras.new('c');cam.sensor_fit='VERTICAL';cam.angle=math.radians(fov);co=bpy.data.objects.new('c',cam);co.location=cl;co.rotation_euler=(V(ct)-V(cl)).to_track_quat('-Z','Y').to_euler();S.collection.objects.link(co);S.camera=co
cam.dof.use_dof=True;cam.dof.focus_distance=(V((0,-.6,2))-V(cl)).length;cam.dof.aperture_fstop=.25 if False else 1.2
S.render.image_settings.file_format='PNG'
from bpy_extras.object_utils import world_to_camera_view as wc
bpy.context.view_layer.update()
print('FLAMES',[(round(p.x,3),round(1-p.y,3)) for p in(wc(S,co,V(f)) for f in FL)])
bpy.ops.render.render(write_still=True)
