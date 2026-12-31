import re,sys,math
src=open(__file__.replace('envelope.py','scene.py')).read()
sys.argv=['x','wide',sys.argv[1]]+sys.argv[2:]
exec(src.split('green,n,l,p=')[0])
S.render.film_transparent=True;S.view_settings.exposure=0
m,n,l,p=mat('kraft',Roughness=.85);co=n.new('ShaderNodeTexCoord').outputs['Object']
f1=noi(n,l,60,co,4,(.25,1.5,1),2);f2=noi(n,l,2.2,co,6);r=ramp(n,[(.3,'#c79a69'),(.7,'#dcb588')]);mxx=n.new('ShaderNodeMix');mxx.inputs[0].default_value=.55;l.new(f2,mxx.inputs[2]);l.new(f1,mxx.inputs[3]);l.new(mxx.outputs[0],r.inputs[0]);l.new(r.outputs[0],p.inputs['Base Color']);bump(n,l,p,f1,.22,.01)
def poly(pts,z,t,rad,tilt=None):
    N=len(pts);out=[]
    for i in range(N):
        P,Q,X=V(pts[i-1]),V(pts[i]),V(pts[(i+1)%N]);rr=rad[i];a=Q+(P-Q).normalized()*rr;b=Q+(X-Q).normalized()*rr
        for k in range(9):
            u=k/8;out.append(a*(1-u)**2+Q*2*u*(1-u)+b*u*u)
    f=tilt or (lambda q:0)
    vs=[(q.x,q.y,z+f(q)) for q in out]+[(q.x,q.y,z+t+f(q)) for q in out];K=len(out)
    fs=[tuple(range(K,2*K)),tuple(range(K-1,-1,-1))]+[(i,(i+1)%K,(i+1)%K+K,i+K) for i in range(K)]
    o=obj('p',vs,fs,m);[setattr(q,'use_smooth',False) for q in o.data.polygons]
    b=o.modifiers.new('b','BEVEL');b.width=.008;b.segments=2;b.limit_method='ANGLE';return o
w,h=1.5,1.05
poly([(-w,-h),(w,-h),(w,h),(-w,h)],0,.03,[.05]*4)
poly([(-w,-h),(.08,-.05),(-w,h)],.032,.012,[.03,.3,.03]);poly([(w,h),(-.08,-.05),(w,-h)],.032,.012,[.03,.3,.03])
poly([(-w+.01,-h),(w-.01,-h),(0,.17)],.05,.014,[.04,.04,.35],lambda q:.03*max(0,q.y+h))
poly([(w-.01,h),(-w+.01,h),(0,-.36)],.09,.016,[.04,.04,.36],lambda q:.045*(h-q.y))
wx,n,l,p=mat('wax','#b01a22',Roughness=.28);p.inputs['Subsurface Weight'].default_value=.3;p.inputs['Subsurface Radius'].default_value=(.1,.02,.02);co=n.new('ShaderNodeTexCoord').outputs['Object'];bump(n,l,p,noi(n,l,7,co,2),.12,.02)
G=90;vs=[];fs=[];sz=.3
def heart(x,y):
    x/=.1;y=(y+.012)/.1;return (x*x+y*y-1)**3-x*x*y**3
for j in range(G+1):
    for i in range(G+1):
        x=(i/G*2-1)*sz;y=(j/G*2-1)*sz;r=math.hypot(x,y);a=math.atan2(y,x);e=.235+.012*math.sin(3*a+1)+.008*math.sin(7*a)
        z=.06*max(0,1-max(0,(r-(e-.05))/.05)**2)**.5 if r<e else -.08
        if r<.165:z-=.024*min(1,(.165-r)/.015)
        hh=heart(x,y);z+=.026*max(0,min(1,max(0,-hh)**(1/3)/.16)) if r<.165 else 0
        vs.append((x,y-.13,z+.145))
for j in range(G):
    for i in range(G):k=j*(G+1)+i;fs.append((k,k+1,k+G+2,k+G+1))
o=obj('seal',vs,fs,wx,sub=1)
def area(loc,e,c,s):
    li=bpy.data.lights.new('l','AREA');li.energy=e;li.color=c;li.size=s;o=bpy.data.objects.new('l',li);o.location=loc;o.rotation_euler=(-V(loc)).to_track_quat('-Z','Y').to_euler();S.collection.objects.link(o)
area((-3.5,4,3.2),330,(1,.9,.78),.9);area((3,-1,5),90,(1,.9,.85),4)
wo=bpy.data.worlds.new('w');S.world=wo;wo.use_nodes=True;wo.node_tree.nodes['Background'].inputs[0].default_value=(1,.92,.84,1);wo.node_tree.nodes['Background'].inputs[1].default_value=.45
cam=bpy.data.cameras.new('c');cam.type='ORTHO';cam.ortho_scale=3.0;co=bpy.data.objects.new('c',cam);co.location=(0,0,8);S.collection.objects.link(co);S.camera=co
S.render.image_settings.file_format='PNG';S.render.image_settings.color_mode='RGBA';bpy.ops.render.render(write_still=True)
