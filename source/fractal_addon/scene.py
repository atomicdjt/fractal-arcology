"""Realize a validated plan as editable Blender collections and shared meshes."""
from collections import defaultdict
from dataclasses import asdict
from math import atan2, ceil, cos, hypot, pi, sin, tau
import json
import time

import bpy
from mathutils import Vector
from .kit import CATALOG, asset_mesh, box
from .materials import materials
from .mesh import Mesh
from .plan import DECKS, build, stream

TAG = "fractal_environment"
OWNER = "fractal_owned"
GROUND = -15.0


def collection(name, parent):
    col = bpy.data.collections.new(name)
    col[OWNER] = True
    parent.children.link(col)
    return col


def roots(scene):
    return [c for c in scene.collection.children if c.get(TAG)]


def clean_data():
    for families in ((bpy.data.meshes,bpy.data.cameras,bpy.data.lights,bpy.data.worlds),(bpy.data.materials,)):
        unused=[block for blocks in families for block in blocks if block.get(OWNER) and not block.users]
        if unused:
            bpy.data.batch_remove(ids=unused)


def remove(root, preserve_in=None):
    if not root.get(TAG):
        raise ValueError("Collection has no FRACTAL generation marker")
    doomed={root}
    def collect(parent):
        for child in parent.children:
            if child.get(OWNER) and child.users==1:
                doomed.add(child)
                collect(child)
            elif preserve_in is not None and not child.get(OWNER) and child.name not in preserve_in.children:
                preserve_in.children.link(child)

    collect(root)
    all_collections=[*bpy.data.collections,*(scene.collection for scene in bpy.data.scenes)]
    external={obj for col in all_collections if col not in doomed for obj in col.objects}
    owned=[]
    for obj in set(root.all_objects)-external:
        if obj.get(OWNER):
            owned.append(obj)
        elif preserve_in is not None:
            preserve_in.objects.link(obj)
    bpy.data.batch_remove(ids=[*doomed,*owned])
    

class SceneBuilder:
    def __init__(self, plan):
        self.plan = plan
        self.config = plan.config
        self.mats = materials(self.config)
        self.cache = {}
        self.count = 0
        self.detail = self.config.tier != "PREVIEW" and self.config.details > .12

    def place(self, name, mesh, col, pos=(0,0,0), angle=0, scale=(1,1,1)):
        if self.count >= self.config.budget:
            raise ValueError(f"Geometry realization reached the {self.config.budget:,} object budget")
        self.count += 1
        if not self.config.sharing:
            mesh = mesh.copy()
            mesh[OWNER] = True
        obj=bpy.data.objects.new(name,mesh)
        obj[OWNER] = True
        col.objects.link(obj)
        obj.location=pos
        obj.rotation_euler.z=angle
        obj.scale=scale
        return obj

    def asset(self,key,col,pos=(0,0,0),angle=0,scale=(1,1,1)):
        if key not in self.cache:
            detail=self.detail if CATALOG[key].recipe!="tree" else self.detail and self.config.foliage>.40
            self.cache[key]=asset_mesh(key,self.mats,detail)
            self.cache[key][OWNER]=True
        return self.place(CATALOG[key].label,self.cache[key],col,pos,angle,scale)

    def custom(self,m,name,col,pos=(0,0,0),angle=0,smooth=False):
        data=m.data(name,self.mats)
        data[OWNER]=True
        if smooth:
            data.polygons.foreach_set("use_smooth",[True]*len(data.polygons))
        return self.place(name,data,col,pos,angle)

    def deck(self,t,col,z):
        w=t.width
        m=Mesh()
        box(m,0,0,z-.29,w+4.1,w+4.1,.59,"panel",1.13)
        box(m,0,0,z+.015,w+3.91,w+3.91,.075,"paving",1.08)
        for side in (-1,1):
            u=(w+3)*side/2
            v=(w+1)/2
            m.beam((-v,u,z-.40),(v,u,z-.40),.08,.16,"white")
            m.beam((u,-v,z-.40),(u,v,z-.40),.08,.16,"white")
        self.custom(m,f"Public landing Â· {z:.0f} m",col,(t.x,t.y,0),t.angle)

    def tower(self,t,col,pods):
        c=self.config
        rng=stream(c.seed,"architecture",t.id)
        w=t.width
        self.asset("plinth",col,(t.x,t.y,GROUND+2),t.angle,(w/11,w/11,1.35))
        foundation=Mesh()
        a=w*(1.03+.14*c.supports)
        foundation.cylinder((0,0,-.85),a,a,.94,"stone",20)
        foundation.cylinder((0,0,-.48),a*.89,a*.89,.34,"concrete",20)
        foundation.cylinder((0,0,-.29),a*.79,a*.79,.38,"paving",20)
        self.custom(foundation,"Estuary foundation terrace",col,(t.x,t.y,GROUND+1.47),t.angle)
        if self.detail:
            for index in range(9):
                az=t.angle+index*tau/9
                if rng.random()>c.vegetation:
                    continue
                r=a*.67
                size=rng.uniform(.58,.96)
                x,y=t.x+r*cos(az),t.y+r*sin(az)
                self.asset("bowl",col,(x,y,GROUND+1.37),az,(.84,.84,.73))
                self.asset(rng.choice(("tree","pine","cherry")),col,(x,y,GROUND+1.73),az,(size,size,size))
        shell=Mesh()
        box(shell,0,0,(GROUND+t.top)/2,w*.53,w*.53,t.top-GROUND,"concrete",.75)
        box(shell,0,0,(GROUND+10)/2,w*.79,w*.79,10-GROUND,"alloy",.65)
        for x in (-w*.40,w*.40):
            for y in (-w*.40,w*.40):
                box(shell,x,y,(GROUND+t.top)/2,w*.132,w*.132,t.top-GROUND+3,"panel",.43)
                box(shell,x*1.17,y,.5*(t.top+GROUND),.145,.12,t.top-GROUND,"ochre",.025)
                if c.supports>.2:
                    for z in (2,12,39,59,79,99,119,139,159,179,199):
                        if z+3>t.top:
                            break
                        box(shell,x*1.06,y*1.06,z,w*.195,w*.195,1.3,"trim",.42)
        for i in range(t.floors):
            z=10+i*t.pitch
            width=w*(1 if i < t.floors-2 else .93)
            box(shell,0,0,z,width,width,.58,"panel",.65)
            box(shell,0,0,z+1.0,width*.96,width*.96,1.26,"panel",.28)
            for k in range(4):
                a=t.angle+k*pi/2
                for bay in (-1,0,1):
                    u=width*.496
                    v=bay*width*.252
                    loc=(t.x+u*cos(a)-v*sin(a),t.y+u*sin(a)+v*cos(a),z+1.1)
                    trimmed=rng.random()<c.variation*.32
                    key=("vent" if bay==0 and (i+k)%3==0 else "spandrel") if trimmed else "bay"
                    if any(z < d+3 and z+5 > d for d in DECKS):
                        key="door" if bay==0 else "bay"
                        if key=="door":
                            loc=(*loc[:2],min(DECKS,key=lambda level:abs(level-z)))
                    self.asset(key,col,loc,a,(1,width*.25/3,min(1.33,(t.pitch-1.3)/4.8)))
                    if self.detail and bay==1 and rng.random()<c.complexity*.30:
                        self.asset("fin",col,loc,a)
            if (i%2)==0:
                for side in (-1,1):
                    box(shell,side*w*.325,0,z-.60,.24,w*.88,.115,"white")
        box(shell,0,0,t.top-.1,w*.88,w*.88,.64,"panel",.8)
        self.custom(shell,"Panelled tower frame",col,(t.x,t.y,0),t.angle)
        self.asset("crown",col,(t.x,t.y,t.top+.21),t.angle,(w/13,w/13,1))
        self.asset("mast",col,(t.x-.15*w,t.y+.15*w,t.top+2.65),t.angle,
                   (1,1,.65+.54*c.vertical))
        if c.details>.4:
            self.asset("solar",col,(t.x+w*.26,t.y,t.top+.25),0,(.86,.87,.8))
        for level in DECKS:
            self.deck(t,col,level)
            if c.tier=="CINEMATIC":
                for sign in (-1,1):
                    x=t.x-sign*sin(t.angle)*(w/2+1.12)
                    y=t.y+sign*cos(t.angle)*(w/2+1.12)
                    self.asset("bollard",col,(x,y,level+.13),t.angle)
                    self.asset("sign",col,(x+cos(t.angle)*2.1,y+sin(t.angle)*2.1,level+.11),
                               t.angle,(.63,.63,.63))
        if rng.random()<c.elevators:
            # Place the express shaft beside a corner; the service core remains the universal vertical route.
            a=t.angle+pi/4
            x,y=t.x+cos(a)*w*.69,t.y+sin(a)*w*.69
            for z in range(0,int(t.top)-4,7):
                self.asset("shaft",col,(x,y,z),t.angle,(.87,.87,1))
            self.asset("lift",col,(x,y,rng.choice(DECKS)),t.angle,(.82,.82,.91))
        for p in pods:
            a=t.angle+p.face*pi/2
            ux,uy=cos(a),sin(a)
            r=w/2+p.projection/2-.30
            x,y=t.x+ux*r,t.y+uy*r
            s=(p.projection/9,p.length/10.2,1.)
            loc=(x,y,p.z)
            self.asset(p.kind,col,loc,a,s)
            if c.supports>.2:
                self.asset("outrigger",col,loc,a,(s[0],s[1],.68+.32*c.supports))
            else:
                m=Mesh()
                m.beam((-p.projection/2,0,-3),(p.projection*.38,0,-.32),.55,.53,"alloy")
                self.custom(m,"Cantilever tension frame",col,loc,a)
            if p.interior and self.detail:
                self.asset("sofa",col,(x+ux*.20,y+uy*.20,p.z+.55),a+pi/2,(.73,.73,.73))
                self.asset("table",col,(x+ux*1.09,y+uy*1.09,p.z+.55),a,(.76,.76,.76))
            if p.garden:
                self.asset("garden",col,(x,y,p.z+4.43),a,(s[0]*1.28,s[1]*2.12,.62))
                if rng.random()<c.vegetation:
                    size=rng.uniform(.51,.78)
                    self.asset(rng.choice(("tree","cherry","shrub","tree")),col,(x,y,p.z+4.78),a,(size,size,size*.81))
                    if rng.random()<c.vegetation and p.projection>6:
                        self.asset("shrub",col,(x-ux*s[0]*2,y-uy*s[0]*2,p.z+4.79),a,(1.25,1.05,.83))
                    if self.detail and rng.random()<c.foliage:
                        self.asset("vine",col,(x+ux*p.projection*.48,y+uy*p.projection*.48,p.z+4.68),a)
    
    def link(self,l,col):
        c=self.config
        a,b=l.start,l.end
        dx,dy=b[0]-a[0],b[1]-a[1]
        length=hypot(dx,dy)
        count=ceil(length/4.9)
        step=length/count
        az=atan2(dy,dx)
        rng=stream(c.seed,"street",l.a,l.b,l.level)
        key="tube" if l.covered else "open"
        for i in range(count):
            u=(i+.5)/count
            x,y=a[0]+dx*u,a[1]+dy*u
            self.asset(key,col,(x,y,l.level),az,(step/4,l.width/6,1))
            if not l.covered and self.detail and i%3==1:
                sign=rng.choice((-1,1))
                off=sign*l.width*.36
                self.asset("bollard",col,(x-sin(az)*off,y+cos(az)*off,l.level+.07),az)
                if rng.random()<c.vegetation*.67:
                    self.asset("boxplanter",col,(x+sin(az)*off,y-cos(az)*off,l.level+.08),az,(.64,.50,.7))
                    self.asset("shrub",col,(x+sin(az)*off,y-cos(az)*off,l.level+.45),az,(.67,.62,.70))
            if not l.covered and self.detail and i%5==2 and l.width>=5 and rng.random()<c.gardens:
                off=-l.width*.34
                x1,y1=x-sin(az)*off,y+cos(az)*off
                self.asset("bowl",col,(x1,y1,l.level+.08),az,(.60,.54,.62))
                self.asset(rng.choice(("tree","cherry")),col,(x1,y1,l.level+.42),az,(.55,.55,.46))
            if self.detail and rng.random()<c.details*.40:
                off=rng.uniform(-1.,1.)
                self.asset("person",col,(x-sin(az)*off,y+cos(az)*off,l.level+.10),az+rng.choice((0,pi)))
        m=Mesh()
        rise=min(l.level*.37,length*.23)
        if c.supports>.14:
            for side in (-1,1):
                y=side*l.width*.34
                pts=[(length*j/16,y,-.83-rise*(2*j/16-1)**2) for j in range(17)]
                for p,q in zip(pts,pts[1:]):
                    m.beam(p,q,.45+c.supports*.42,.58+c.supports*.62,"panel")
                for j in (1,3,5,11,13,15):
                    x,_,z=pts[j]
                    m.beam((x,y,z),(x,y,-.55),.29,.32,"alloy")
            for u in (.05,.95):
                x=length*u
                box(m,x,0,-(l.level-GROUND)*.52,1.72,2.31,(l.level-GROUND)*.96,"concrete",.3)
        else:
            for y in (-l.width*.29,l.width*.29):
                m.beam((0,y,-.94),(length,y,-.94),.38,.66,"alloy")
        self.custom(m,"Viaduct springings and girders",col,(*a,l.level),az)

    def district(self,d,col):
        c=self.config
        rng=stream(c.seed,"landscape",d.id)
        r=d.radius
        center=(d.x,d.y)
        terrain=Mesh()
        # Terraces descend toward the river; the outward terraces use irregular cliff profiles.
        for i in range(6):
            a=i*tau/6+.07
            x,y=d.x+r*.43*cos(a),d.y+r*.43*sin(a)
            p=[(x+r*rng.uniform(.17,.27)*cos(k*tau/12),
                y+r*rng.uniform(.16,.26)*sin(k*tau/12)) for k in range(12)]
            z=-10+rng.uniform(0,6)
            terrain.prism(p,z-2.2,5.7,"stone")
            terrain.prism([(x+(u-x)*.91,y+(v-y)*.91) for u,v in p],z+.73,.22,"earth")
            for k in range(round(c.vegetation*(11 if self.detail else 5))):
                angle=rng.uniform(0,tau)
                q=rng.uniform(.025,.14)*r
                key=rng.choice(("tree","pine","shrub","cherry"))
                scale=rng.uniform(.56,1.20)
                self.asset(key,col,(x+q*cos(angle),y+q*sin(angle),z+.86),angle,(scale,scale,scale))
        self.custom(terrain,"Terraced river islands",col)
        if d.garden:
            self.garden(d,col,rng)
        if d.rail:
            self.rail_loop(d,col,rng)

    def garden(self,d,col,rng):
        r=d.radius
        x,y=d.x-r*.13,d.y+r*.12
        level=DECKS[0]
        m=Mesh()
        m.cylinder((0,0,-.38),11,11,.77,"panel",28)
        m.cylinder((0,0,.04),10.7,10.7,.14,"paving",28)
        m.cylinder((0,0,-7.5),4.3,4.3,14.3,"concrete",12)
        m.cylinder((0,0,-22),2.9,2.9,29,"concrete",10)
        for i in range(4):
            az=i*tau/4+.33
            m.beam((3*cos(az),3*sin(az),-12),(8.8*cos(az),8.8*sin(az),-.73),1.02,1.06,"panel")
        self.custom(m,"Conservatory terrace",col,(x,y,level))
        self.asset("dome",col,(x,y,level+.11),0,(1,1,1.25))
        self.asset("fountain",col,(x,y,level+.23),0,(.69,.69,.75))
        for i in range(12):
            az=i*tau/12
            dst=5.1 if i%2==0 else 8.9
            p=(x+dst*cos(az),y+dst*sin(az),level+.17)
            self.asset("bowl",col,p,az,(.72,.72,.7))
            if rng.random()<self.config.vegetation:
                self.asset(("tree","cherry","fern")[i%3],col,(*p[:2],p[2]+.40),az,(.64,.64,.60))
        for i in range(6):
            az=i*tau/6
            x0,y0=x+10.28*cos(az),y+10.28*sin(az)
            self.asset("bench",col,(x0,y0,level+.13),az+pi/2,(.83,.83,.86))
            if self.detail:
                self.asset("person",col,(x0-.65*cos(az),y0-.65*sin(az),level+.13),az+pi)
        for i in range(4):
            offset=(i-1.5)*.48
            m=Mesh()
            for k in range(7):
                sid=(k-3)*.038
                m.beam((offset+sid,10.48,-.30),(offset+sid*1.8,11.48+.3*sin(k+i),-24.8),
                       .055,.10,"falls",5)
            self.custom(m,"Aerated spillway",col,(x,y,level),d.id*.42+.07)
        # Tie the public terrace to the nearest aligned lower-deck bridge.
        lower=[link for link in self.plan.links if link.level == level and
               self.plan.towers[link.a].district == d.id and self.plan.towers[link.b].district == d.id]
        if lower:
            def landing(link):
                ax,ay=link.start
                dx,dy=link.end[0]-ax,link.end[1]-ay
                u=max(.23,min(.77,((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy)))
                return ax+dx*u,ay+dy*u
            open_links=[l for l in lower if not l.covered]
            end=min((landing(l) for l in open_links or lower),key=lambda p:hypot(x-p[0],y-p[1]))
            self.spur(col,(x,y),end,level,10.2)

    def spur(self,col,start,end,z,offset=0):
        dx,dy=end[0]-start[0],end[1]-start[1]
        az=atan2(dy,dx)
        length=hypot(dx,dy)-offset
        if length < .4:
            return
        count=ceil(length/4.3)
        for i in range(count):
            u=offset+(i+.5)*length/count
            self.asset("catwalk",col,(start[0]+u*cos(az),start[1]+u*sin(az),z),
                       az,(length/count/4,1.30,1))
        m=Mesh()
        for i in range(1,ceil(length/17)+1):
            u=offset+i*length/(ceil(length/17)+1)
            box(m,start[0]+u*cos(az),start[1]+u*sin(az),(GROUND+z)/2,1.02,1.02,z-GROUND,"concrete",.22)
        self.custom(m,"Spur supports",col)

    def rail_loop(self,d,col,rng):
        level=14.
        radius=d.radius*.56
        tower=min((t for t in self.plan.towers if t.district==d.id),key=lambda t:t.y)
        station_angle=atan2(tower.y-d.y,tower.x-d.x)
        count=max(24,ceil(tau*radius/4.35))
        pts=[(d.x+radius*cos(station_angle+i*tau/count),
              d.y+radius*sin(station_angle+i*tau/count)) for i in range(count)]
        m=Mesh()
        for i,a in enumerate(pts):
            b=pts[(i+1)%count]
            x,y=(a[0]+b[0])/2,(a[1]+b[1])/2
            az=atan2(b[1]-a[1],b[0]-a[0])
            step=hypot(b[0]-a[0],b[1]-a[1])
            station=i in (0,1,count-1,count-2)
            self.asset("station" if station else "track",col,(x,y,level),az+pi,(step/4*(1.00 if station else 1.055),1,1))
            if i%5==2:
                self.asset("conduit",col,(x,y,level-1.29),az,(step/4,1,1))
            if i%5==0:
                box(m,x,y,(GROUND+level)/2,1.65,1.65,level-GROUND-1.1,"concrete",.3)
                box(m,x,y,level-1.52,3.15,3.15,1.15,"panel",.42)
            if station and i%2==0 and self.detail:
                off=3.
                self.asset("kiosk",col,(x+sin(az)*off,y-cos(az)*off,level+.32),az)
        self.custom(m,"Guideway piers",col)
        for i in range(3 if self.config.transit>.57 else 2):
            a=station_angle+.68+i*.225
            self.asset("train_head" if i==2 or self.config.transit<=.57 and i==1 else "train_car",col,
                       (d.x+radius*cos(a),d.y+radius*sin(a),level+.17),a+pi/2,
                       (radius*.223/7.8,.86,.83))
        # Public stair to the station platform from the tower ring.
        ux,uy=cos(station_angle),sin(station_angle)
        free=hypot(tower.x-d.x,tower.y-d.y)-radius-(tower.width/2+1.7)-3.4
        for i in range(4):
            u=radius+3.3+(i+.5)*max(4.3,free)/4
            self.asset("stairs",col,(d.x+u*ux,d.y+u*uy,14.45+i*2.41),station_angle,
                       (max(4.6,free)/4/3.78,1,.94))

    def ground(self,col):
        towers=self.plan.towers
        low_x,high_x=min(t.x for t in towers),max(t.x for t in towers)
        low_y,high_y=min(t.y for t in towers),max(t.y for t in towers)
        m=Mesh()
        box(m,(low_x+high_x)/2,(low_y+high_y)/2,GROUND-.61,high_x-low_x+2400,high_y-low_y+2400,1.1,"water")
        rng=stream(self.config.seed,"terrain")
        for i in range(26):
            a=i*tau/26
            cx=(low_x+high_x)/2+cos(a)*(291+(high_x-low_x)*.52)
            cy=(low_y+high_y)/2+sin(a)*(289+(high_y-low_y)*.54)
            sizes=[rng.uniform(36,105) for k in range(16)]
            altitude=rng.uniform(33,76)
            shift=(rng.uniform(-31,31),rng.uniform(-22,22))
            rings=[]
            for level,scale in ((0,1),(.18,.84),(.49,.52),(.77,.29)):
                rings.append([(cx+r*scale*cos(k*tau/16)+shift[0]*level,
                               cy+r*scale*sin(k*tau/16)+shift[1]*level,
                               GROUND+altitude*level*rng.uniform(.72,1.14)-.32)
                              for k,r in enumerate(sizes)])
            for j in range(3):
                for k in range(16):
                    q=(k+1)%16
                    p0,p1,p2,p3=rings[j][k],rings[j][q],rings[j+1][q],rings[j+1][k]
                    m.face([p0,p1,p2],"stone")
                    m.face([p0,p2,p3],"stone")
            peak=(cx+shift[0],cy+shift[1],GROUND+altitude)
            for k,p in enumerate(rings[-1]):
                m.face([p,rings[-1][(k+1)%16],peak],"stone")
            if self.config.vegetation>.3 and self.detail:
                for _ in range(7):
                    k=rng.randrange(16)
                    x,y,z=rings[1][k]
                    scale=rng.uniform(1.8,3.9)
                    self.asset("pine",col,(x,y,z-.15),a,(scale,scale,scale))
        # Keep water normals flat while averaging the triangulated ridge normals.
        obj=self.custom(m,"Estuary and outer landforms",col)
        flags=[i>=6 for i in range(len(obj.data.polygons))]
        obj.data.polygons.foreach_set("use_smooth",flags)
    

def pod_index(plan):
    grouped=defaultdict(list)
    for pod in plan.pods:
        grouped[pod.tower].append(pod)
    return grouped


def realize_district(builder,parent,district,pods):
    col=collection(f"{district.id+1:02d} Â· District",parent)
    col["fractal_district"]=district.id
    for tower in builder.plan.towers:
        if tower.district==district.id:
            building=collection(f"T{tower.id+1:02d} Â· Arcology core",col)
            builder.tower(tower,building,pods[tower.id])
    builder.district(district,col)
    col["fractal_mesh_count"]=sum(o.type=="MESH" and o.get(OWNER,False) for o in col.all_objects)
    return col


def rebuild_district(scene,root,plan,active):
    if active is None:
        raise ValueError("Select a generated object in a district")
    old=next((c for c in root.children if "fractal_district" in c and active.name in c.all_objects),None)
    if old is None:
        raise ValueError("Select a district object rather than a shared bridge, light or camera")
    stage=collection("FRACTAL District Staging",scene.collection)
    stage[TAG]=True
    try:
        builder=SceneBuilder(plan)
        new=realize_district(builder,stage,plan.districts[old["fractal_district"]],pod_index(plan))
        count=root["fractal_mesh_count"]-old["fractal_mesh_count"]+new["fractal_mesh_count"]
        if count>plan.config.budget:
            raise ValueError("District rebuild would exceed the saved object budget")
        root.children.link(new)
        stage.children.unlink(new)
        label=old.name
        if old.users==1:
            old[TAG]=True
            remove(old,scene.collection)
        else:
            root.children.unlink(old)
        new.name=label
        root["fractal_mesh_count"]=count
    finally:
        remove(stage,scene.collection)
        clean_data()


def generate(scene, config, progress=lambda value: None):
    started=time.perf_counter()
    plan=build(config)
    old=roots(scene)
    root=collection("FRACTAL Â· "+config.preset,scene.collection)
    root[TAG]=True
    previous=set(bpy.data.objects)
    try:
        builder=SceneBuilder(plan)
        by_tower=pod_index(plan)
        for i,d in enumerate(plan.districts):
            realize_district(builder,root,d,by_tower)
            progress(10+52*(i+1)/len(plan.districts))
        network=collection("Public skybridge network",root)
        for link in plan.links:
            builder.link(link,network)
        progress(70)
        builder.ground(collection("Estuary",root))
        root["fractal_config"]=config.encode()
        root["fractal_fingerprint"]=plan.fingerprint()
        root["fractal_plan"]=json.dumps(asdict(plan))
        root["fractal_mesh_count"]=builder.count
        root["fractal_seconds"]=time.perf_counter()-started
        for owned in old:
            if owned.users==1:
                remove(owned,scene.collection)
            else:
                scene.collection.children.unlink(owned)
        clean_data()
        progress(100)
        return root,plan
    except Exception:
        remove(root)
        for obj in set(bpy.data.objects)-previous:
            if obj.get(OWNER) and not obj.users:
                bpy.data.objects.remove(obj)
        clean_data()
        raise


def metrics(root):
    objs=[o for o in root.all_objects if o.type=="MESH"]
    meshes={o.data for o in objs}
    for mesh in meshes:
        mesh.calc_loop_triangles()
    return {"mesh_objects":len(objs),"unique_meshes":len(meshes),
            "triangles":sum(len(o.data.loop_triangles) for o in objs),
            "unique_triangles":sum(len(mesh.loop_triangles) for mesh in meshes),
            "generation_seconds":round(root.get("fractal_seconds",0),3)}
