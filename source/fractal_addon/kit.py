"""Original parametric catalog. Each unit uses metres and named attachment ports."""
from dataclasses import dataclass
from math import cos, pi, sin, tau
from random import Random

from .mesh import Mesh


@dataclass(frozen=True)
class Asset:
    label: str
    category: str
    mount: str
    sockets: str
    recipe: str
    variant: object = None


CATALOG = {}


def family(category,mount,sockets,recipe,items):
    for key,label,variant in items:
        CATALOG[key] = Asset(label,category,mount,sockets,recipe,variant)


family("Habitation","wall:+X","entry:-X; garden:+Z","pod",[
    ("pod_res","Residence with Ribbon Glazing","res"),("pod_obs","Panoramic Observation Lounge","obs"),
    ("pod_work","Workshop with Intake Louvres","work"),("pod_civic","Civic Hall with Clerestory","civic")])
family("Structure","surface:+Z","support:+Z","structure",[
    ("plinth","Battered Foundation Plinth","plinth"),("pier","Split Concrete Pier","pier"),
    ("core","Service Core Segment","core"),("outrigger","Deep Cantilever Knee","outrigger"),
    ("xbrace","Twin Diagonal Bracing","xbrace"),("girder","Open Web Girder","girder"),
    ("node","Gusset Connector Node","node"),("crown","Roof Mechanical Crown","crown"),
    ("mast","Signal Mast","mast")])
family("Envelope","wall:+X","panel edges","facade",[
    ("bay","Framed Curtain Wall Bay","bay"),("spandrel","Opaque Ceramic Spandrel","spandrel"),
    ("vent","Recessed Louver Panel","vent"),("door","Sliding Portal Assembly","door"),
    ("solar","Framed Photovoltaic Rack","solar"),("shutter","Maintenance Door with Grille","shutter"),
    ("sign","Wayfinding Totem","sign"),("fin","Vertical Sunshade","fin")])
family("Transport","deck:+Z","route:-X,+X","transport",[
    ("open","Open Bridge Bay","open"),("tube","Enclosed Glazed Bridge Bay","tube"),
    ("track","Twin-Rail Guideway Bay","track"),("station","Canopied Island Station Bay","station"),
    ("stairs","Steel Stair Flight","stairs"),("lift","Panoramic Elevator Cabin","lift"),
    ("shaft","Elevator Shaft Frame","shaft"),("train_head","Aerodynamic Train Cab","head"),
    ("train_car","Coupled Passenger Car","car"),("conduit","Utility Conduit Rack","conduit"),
    ("catwalk","Service Catwalk","catwalk"),("balustrade","Glazed Balustrade Bay","rail")])
family("Transport","deck:+Z","route:-X,+X","structure",[
    ("arch","Viaduct Springing Truss","arch")])
family("Landscape","ground:+Z","planting:+Z","landscape",[
    ("boxplanter","Ceramic Linear Planter","planter"),("bowl","Round Public Planter","bowl"),
    ("bench","Slatted Promenade Bench","bench"),("pole","Twin-Head Promenade Light","lamp"),
    ("bollard","Illuminated Bollard","bollard"),("vine","Trailing Facade Planting","vine"),
    ("garden","Planted Terrace Bed","garden"),("fountain","Tiered Fountain Basin","fountain"),
    ("shade","Cantilever Garden Canopy","shade"),("dome","Ribbed Glass Conservatory","dome"),
    ("fern","Fern Bed","fern")])
family("Planting","soil:+Z","","tree",[
    ("tree","Broadleaf Canopy",("leaf",1.,9,23)),("cherry","Flowering Terrace Tree",("petal",.8,8,71)),
    ("pine","Upright Conifer",("pine",1.15,7,87)),("shrub","Mounded Shrub",("sage",.31,6,12)),
    ("hedge","Low Dense Hedge",("pine",.21,10,28))])
family("Interiors","floor:+Z","","furniture",[
    ("sofa","Lounge Sofa","sofa"),("table","Round Low Table","table"),("counter","Service Counter","counter"),
    ("kiosk","Transit Ticket Kiosk","kiosk"),("banquette","Station Banquette","seat"),
    ("person","Pedestrian Scale Figure","person")])


def box(m,x,y,z,a,b,h,s,k=0):
    m.box((x,y,z),(a,b,h),s,k)


def sill(m,x,y,z,a,b):
    box(m,x,y,z,a,b,.19,"panel",.08)
    box(m,x,y,z-.14,a*.77,b*.75,.12,"trim",.07)


def rail(m,x,y,z,length,glass=False):
    box(m,x,y,z+1.05,length,.12,.095,"alloy")
    box(m,x,y,z+.46,length,.085,.055,"alu")
    if glass:
        box(m,x,y,z+.57,length-.11,.045,.70,"glass")
    for u in (-.46,0,.46):
        box(m,x+length*u,y,z+.55,.08,.12,1.1,"alloy")


def pod(m,kind,detail):
    # Visible glass wraps the long sides and cantilever tip.
    for z in (0,4.10):
        box(m,0,0,z,9.,10.2,.66,"panel",.74)
        box(m,0,0,z+(.36 if z==0 else -.36),8.55,9.75,.14,"alloy",.55)
    box(m,-3.98,0,2.06,.65,9.32,3.52,"panel",.12)
    for y in (-4.38,4.38):
        box(m,.03,y,2.05,8.,.18,3.30,"glass" if kind!="work" else "glaze",.08)
        for x in (-3.75,-2,-.2,1.7,3.54):
            box(m,x,y,2.05,.12,.30,3.62,"alloy")
    box(m,4.05,0,2.05,.16,8.83,3.24,"glass" if kind!="work" else "glaze")
    for i in range(6):
        y=(i-2.5)*1.73
        box(m,4.12,y,2.05,.30,.115,3.64,"alloy")
        if detail:
            box(m,4.20,y,3.88,.18,.31,.135,"ochre" if i%3==0 else "trim")
        if kind=="res":
            box(m,3.5,y,1.0,1,.055,1.3,"trim")
    box(m,.15,0,.44,7.75,8.54,.25,"floor",.12)
    box(m,1.,0,3.68,5.4,7.88,.12,"trim",.23)
    for y in (-3,3):
        box(m,1,y,3.58,6.1,.09,.08,"white")
        box(m,1,y,-.40,5.8,.105,.09,"white")
    if kind == "obs":
        box(m,1.5,0,1.27,4.4,3.2,.09,"trim",.3)
        for y in (-4.53,4.53):
            box(m,0,y,3.27,8.1,.28,.16,"alu")
    if kind == "work":
        for y in (-4.51,4.51):
            for z in (1.45,1.80,2.15,2.50):
                box(m,-1.8,y,z,3.4,.27,.11,"alu")
    if kind == "civic":
        for y in (-4.52,4.52):
            box(m,0,y,1.05,7.3,.26,1.18,"panel")
            box(m,0,y,3.11,7.9,.28,.19,"ochre")


def structure(m,v):
    if v == "plinth":
        for z,w,h in ((-1.8,13,2.8),(0,12,1.1),(.85,10.8,.75)):
            box(m,0,0,z,w,w,h,"concrete",min(1.2,w/5))
        for x in (-4,4):
            box(m,x,-5.4,1.45,1.38,.48,1.4,"alloy",.12)
    elif v == "pier":
        for x in (-2.4,2.4):
            box(m,x,0,.5,3.4,6.3,11,"concrete",.70)
            box(m,x,-3.18,.4,.92,.12,9.3,"alloy")
        box(m,0,0,5.65,9.8,7.5,1.35,"panel",.7)
    elif v == "core":
        box(m,0,0,3.4,7.1,7.1,6.8,"concrete",.42)
        for x in (-3.65,3.65):
            for y in (-2.3,2.3):
                box(m,x,y,3.4,.46,.95,6.84,"alloy",.1)
    elif v == "outrigger":
        for y in (-3.35,3.35):
            m.beam((-4.48,y,-6),(3.95,y,-.45),.68,.84,"panel")
            m.beam((-4.52,y,-3.7),(2.75,y,-.44),.21,.34,"alloy")
        m.beam((-2.4,-3.35,-2.8),(-2.4,3.35,-2.8),.33,.36,"alloy")
    elif v in ("xbrace","girder","arch"):
        pts = [(i*2-4,0,1.7 if v!="arch" else -2.7+.13*(i*2-4)**2) for i in range(5)]
        for i in range(4):
            a,b=pts[i:i+2]
            m.beam(a,b,.24,.32,"alu")
            m.beam((a[0],0,0),(b[0],0,0),.32,.40,"alloy")
            m.beam((a[0],0,0),b,.22,.30,"panel")
            if v=="xbrace":
                m.beam(a,(b[0],0,0),.22,.22,"alloy")
    elif v == "node":
        box(m,0,0,0,1.6,1.6,.86,"alloy",.25)
        for x in (-.52,.52):
            for y in (-.52,.52):
                m.cylinder((x,y,.52),.12,.12,.2,"alu",6)
    elif v == "crown":
        box(m,0,0,.5,8,7.6,1,"panel",.8)
        for x in (-2.5,0,2.5):
            box(m,x,0,1.8,2.0,5.7,1.5,"alloy",.4)
            for y in (-2,0,2):
                m.cylinder((x,y,2.61),.76,.76,.15,"alu")
    elif v == "mast":
        m.beam((0,0,0),(0,0,8),.42,.42,"alu",8)
        for z in (3,5,7.4):
            box(m,0,0,z,1.1,1.1,.19,"alloy",.12)
        m.orb((0,0,8),(.26,.26,.35),"signal",8,4)


def facade(m,v,detail):
    if v == "bay":
        box(m,.04,0,2.56,.15,2.86,4.0,"glaze")
        if detail:
            for y in (-.98,.98):
                box(m,0,y,2.6,.25,.90,3.91,"glass")
        for y in (-1.47,0,1.47):
            box(m,.14,y,2.68,.24,.095,4.21,"alloy")
        for z in (.49,2.1,4.73):
            box(m,.18,0,z,.30,3,.10,"alu")
        box(m,-.14,0,4.55,.44,2.72,.13,"amber")
        box(m,-.28,0,.85,.24,2.75,.36,"alloy")
    elif v in ("spandrel","vent","door","shutter"):
        box(m,0,0,1.64,.35,2.53,3.23,"panel",.13)
        if v in ("vent","shutter"):
            box(m,.22,0,1.77,.12,2.15,2.35,"alloy",.1)
            for i in range(10 if v=="vent" else 5):
                box(m,.31,0,.81+i*.21,.19,1.98,.072,"alu")
        elif v=="door":
            for y in (-.55,.55):
                box(m,.24,y,1.38,.18,1.05,2.69,"glaze")
                box(m,.38,y*.24,1.39,.12,.06,.34,"alu")
            box(m,.25,0,2.89,.21,2.14,.12,"white")
        else:
            for z in (.74,1.58,2.42):
                box(m,.20,0,z,.07,2.46,.044,"alloy")
    elif v == "solar":
        for y in (-.67,.67):
            box(m,0,y,.45,3.7,1.27,.14,"solar",.08)
            for x in (-1.8,-.9,0,.9,1.8):
                box(m,x,y,.54,.045,1.26,.052,"alu")
        for x in (-1.25,1.25):
            m.beam((x,-.9,0),(x,.9,.48),.18,.14,"alloy")
    elif v == "sign":
        box(m,0,0,1.17,.42,.96,2.34,"alloy",.13)
        box(m,.24,0,1.77,.08,.78,.68,"ochre",.05)
        for i in range(3):
            box(m,.30,i*.14-.14,1.76,.03,.073,.28-i*.06,"white")
    elif v == "fin":
        for z in (1.,3.4):
            box(m,.00,0,z,.62,.29,.18,"alu")
        box(m,.38,0,2.2,.37,.19,4.4,"trim",.07)


def transport(m,v,detail):
    if v in ("open","tube","catwalk"):
        w=6 if v!="catwalk" else 2.8
        box(m,0,0,-.34,3.98,w,.67,"panel",.10)
        box(m,0,0,.02,3.97,w-.26,.12,"paving")
        for y in (-w*.46,w*.46):
            rail(m,0,y,.08,3.99,v=="open" and detail)
            box(m,0,y,-.29,3.55,.065,.10,"white")
        if detail:
            for y in (-w*.39,w*.39):
                box(m,0,y,.09,3.96,.054,.016,"ochre")
        if v=="tube":
            arc=[(3*cos(i*pi/12),1.02+3.18*sin(i*pi/12)) for i in range(13)]
            for a,b in zip(arc,arc[1:]):
                for x in (-1.99,1.99):
                    m.beam((x,*a),(x,*b),.12,.16,"alu")
                m.face([(-1.965,*a),(1.965,*a),(1.965,*b),(-1.965,*b)],"glass")
            box(m,0,0,4.08,3.94,.08,.10,"white")
    elif v in ("track","station"):
        box(m,0,0,-.55,4.01,4.35,.75,"concrete",.1)
        for y in (-.74,.74):
            box(m,0,y,0,4.08,.125,.17,"alu")
        for x in (-1.3,0,1.3):
            box(m,x,0,-.12,.32,2.07,.16,"alloy")
        for y in (-1.90,1.90):
            box(m,0,y,-.51,4.02,.15,.17,"signal" if v=="station" else "alloy")
        if v=="station":
            box(m,0,2.97,.12,4,2.16,.42,"paving")
            box(m,0,4.03,3.78,4,1.8,.26,"panel",.15)
            for x in (-1.8,1.8):
                box(m,x,4,1.9,.17,.22,3.66,"alloy")
            box(m,0,3.68,3.57,3.74,.08,.09,"white")
    elif v in ("lift","shaft"):
        height=4.4 if v=="lift" else 7.2
        for x in (-1.36,1.36):
            for y in (-1.34,1.34):
                box(m,x,y,height/2,.14,.14,height,"alu")
        for z in (0,height):
            if v=="lift":
                box(m,0,0,z,2.91,2.87,.28,"panel",.26)
                box(m,0,-1.44,z+.1,2.3,.07,.10,"amber")
            else:
                for y in (-1.36,1.36):
                    box(m,0,y,z,2.91,.19,.23,"alloy")
        if v=="lift":
            for y in (-1.33,1.33):
                box(m,0,y,2.2,2.62,.09,4.18,"glass")
            box(m,1.34,0,2.2,.09,2.62,4.18,"glass")
    elif v in ("head","car"):
        short = 1.32 if v=="head" else .68
        box(m,0,0,1.47,7.8,3.08,2.65,"panel",short)
        box(m,0,0,2.17,7.82,3.13,1.19,"glaze",short)
        box(m,0,0,.72,7.83,3.14,.12,"ochre",short)
        box(m,0,0,.33,6.1,2.63,.49,"alloy",.25)
        for x in (-2.55,-.9,.7,2.25):
            for y in (-1.57,1.57):
                box(m,x,y,2.12,.10,.085,1.13,"alu")
                box(m,x+.45,y,2.49,.36,.058,.09,"amber")
        box(m,3.83,0,1.1,.16,1.19,.14,"signal")
    elif v=="stairs":
        for i in range(14):
            box(m,i*.27-1.8,0,i*.185,.27,2.9,.15,"paving")
        for y in (-1.43,1.43):
            m.beam((-1.9,y,-.20),(1.85,y,2.34),.24,.44,"alloy")
            m.beam((-1.9,y,1.05),(1.85,y,3.55),.09,.09,"alu",8)
            for i in (0,5,10,13):
                box(m,i*.27-1.8,y,i*.185+.50,.07,.07,1,"alloy")
    elif v=="conduit":
        for i,y in enumerate((-.48,0,.48)):
            m.beam((-2,y,0),(2,y,0),.32,.32,("alu","ochre","alloy")[i],10)
        for x in (-1.7,1.7):
            box(m,x,0,0,.32,1.42,.35,"alloy")
    elif v=="rail":
        rail(m,0,0,0,4,True)





def landscape(m,v,detail):
    if v in ("planter","garden","bowl","fountain"):
        if v in ("planter","garden"):
            a,b=(3.,1.20) if v=="planter" else (5.6,3.5)
            box(m,0,0,.29,a,b,.57,"panel",.18)
            box(m,0,0,.59,a-.20,b-.21,.09,"earth",.13)
            for y in (-b*.48,b*.48):
                box(m,0,y,.46,a-.20,.10,.11,"trim")
        else:
            r=1.15 if v=="bowl" else 3.3
            m.cylinder((0,0,.23),r,r,.46,"concrete")
            m.cylinder((0,0,.46),r*.94,r*.94,.13,"panel")
            m.cylinder((0,0,.535),r*.85,r*.85,.06,"water" if v=="fountain" else "earth")
            if v=="fountain":
                m.cylinder((0,0,1.12),.46,.46,1.31,"alu")
                m.cylinder((0,0,1.79),1.05,1.05,.18,"trim")
                for i in range(12):
                    az=i*tau/12
                    m.beam((.94*cos(az),.94*sin(az),1.82),(1.50*cos(az),1.50*sin(az),.58),.055,.055,"falls",6)
    elif v=="bench":
        for x in (-1.14,1.14):
            box(m,x,0,.29,.28,.73,.58,"panel",.09)
            m.beam((x,.28,.34),(x,.46,1.),.11,.14,"alloy")
        for i in range(5):
            box(m,0,i*.13-.29,.57,2.6,.11,.11,"floor",.05)
            box(m,0,.32+i*.031,.64+i*.105,2.6,.10,.09,"floor",.04)
        box(m,0,-.30,.34,1.94,.05,.05,"white")
    elif v in ("lamp","bollard"):
        height=4.2 if v=="lamp" else .89
        box(m,0,0,.12,.35,.33,.24,"panel",.06)
        box(m,0,0,height/2,.16,.16,height,"alloy")
        if v=="lamp":
            for x in (-.60,.60):
                m.beam((0,0,height-.38),(x,0,height),.09,.10,"alloy")
                box(m,x,0,height,.54,.23,.14,"panel",.07)
                box(m,x,0,height-.085,.46,.18,.04,"white")
        else:
            box(m,0,0,height,.17,.17,.22,"white")
            box(m,0,0,height+.15,.21,.21,.10,"alloy",.04)
    elif v in ("vine","fern"):
        rng=Random(21 if v=="vine" else 53)
        for i in range(7 if detail else 4):
            x=(i-3)*.12
            length=rng.uniform(.8,3.) if v=="vine" else rng.uniform(.65,1.29)
            a=rng.uniform(0,tau)
            path=[(x,0,0)]
            for j in range(1,7):
                u=j/6
                p=(x+.16*sin(u*5+i),.12*cos(u*4+i),-u*length) if v=="vine" else (u*length*cos(a),u*length*sin(a),sin(u*2.5)*length*.49)
                m.beam(path[-1],p,.035,.035,"bark",5)
                path.append(p)
                m.orb(p,(.165,.09,.085),rng.choice(("leaf","pine","sage")),6,3,phase=a)
    elif v == "shade":
        for x in (-1.7,1.7):
            m.beam((x,1.15,0),(x,.85,3.2),.23,.29,"alloy")
            m.beam((x,.85,3.2),(x,-1.65,2.95),.16,.25,"alloy")
        for i in range(8):
            box(m,0,i*.35-1.35,3.22,4.25,.21,.13,"trim")
    elif v=="dome":
        radius=7.1
        segments, levels = (20,7) if detail else (14,4)
        m.cylinder((0,0,-.25),7.5,7.5,.5,"panel",segments)
        m.cylinder((0,0,.02),6.92,6.92,.14,"paving",segments)
        points=[[(radius*cos(i*tau/segments)*cos(j*pi/(2*levels)),
                   radius*sin(i*tau/segments)*cos(j*pi/(2*levels)),.3+4.9*sin(j*pi/(2*levels)))
                  for i in range(segments)] for j in range(levels)]
        for j,row in enumerate(points):
            for i,p in enumerate(row):
                k=(i+1)%segments
                q=row[k]
                m.beam(p,q,.085,.11,"alu")
                if j+1 < levels:
                    r,s=points[j+1][i],points[j+1][k]
                    m.beam(p,r,.12,.12,"alu")
                    if i not in (0,segments//2) or j>1:
                        m.face([p,q,s,r],"glass")
                else:
                    peak=(0,0,5.2)
                    m.beam(p,peak,.10,.10,"alu")
                    m.face([p,q,peak],"glass")


def tree(m,params,detail):
    leaf, scale, crowns, seed = params
    rng=Random(seed)
    h=4.9*scale
    m.beam((0,0,0),(.18,0,h*.79),.30*scale,.32*scale,"bark",8)
    for i in range(crowns if detail else max(4,crowns//2)):
        az=i*2.39996
        r=h*rng.uniform(.18,.40)*(0.58 if leaf=="pine" and scale>1 else 1)
        z=h*rng.uniform(.58,.99)
        center=(r*cos(az),r*sin(az),z)
        m.beam((.10,0,h*.38),center,.13*scale,.13*scale,"bark",5)
        radius=scale*rng.uniform(.80,1.62)
        tint=rng.choice((leaf,leaf,leaf,"sage"))
        m.orb(center,(radius,radius*.86,radius*(1.22 if scale>1 else .69)),tint,
              10 if detail else 7,5 if detail else 3,phase=az)
        if detail:
            m.orb((center[0]+.31*scale,center[1]-.41*scale,z+radius*.42),
                  (radius*.70,radius*.66,radius*.60),leaf,8,4,phase=az)


def furniture(m,v):
    if v in ("sofa","seat"):
        a=2.60 if v=="sofa" else 1.6
        box(m,0,0,.27,a,.83,.34,"alloy",.1)
        box(m,0,0,.47,a,.82,.23,"floor",.11)
        box(m,0,.35,.79,a,.19,.51,"floor",.08)
        for x in (-a*.46,a*.46):
            box(m,x,0,.68,.14,.73,.22,"panel",.06)
    elif v=="table":
        m.cylinder((0,0,.18),.28,.28,.34,"alloy",10)
        m.cylinder((0,0,.39),.68,.68,.12,"floor",16)
    elif v=="counter":
        box(m,0,0,.52,2.65,.88,1.04,"alloy",.17)
        box(m,0,0,1.05,2.8,1.06,.12,"panel",.14)
        box(m,0,-.45,.79,2.3,.06,.08,"amber")
    elif v=="kiosk":
        box(m,0,0,.83,.74,.57,1.63,"panel",.12)
        box(m,.39,0,1.20,.055,.43,.48,"glaze",.05)
        box(m,.43,0,1.51,.07,.39,.06,"signal")
    elif v=="person":
        m.orb((0,0,1.67),(.105,.101,.139),"floor",10,6)
        m.orb((0,0,1.28),(.15,.235,.32),"alloy",8,5)
        for i in (-1,1):
            m.beam((0,i*.11,1.04),(i*.14,i*.12,.51),.15,.153,"glaze",6)
            m.beam((i*.14,i*.12,.51),(i*.22,i*.12,.12),.12,.125,"glaze",6)
            m.beam((0,i*.19,1.42),(-i*.13,i*.24,1.02),.101,.114,"alloy",6)
            box(m,i*.22,i*.12,.085,.27,.13,.12,"rubber",.03)


RECIPES = {"pod": pod, "structure": structure, "facade": facade,
           "transport": transport, "landscape": landscape, "tree": tree, "furniture": furniture}


def asset_mesh(key, mats, detail=True):
    asset=CATALOG[key]
    mesh=Mesh()
    args = (asset.variant,) if asset.recipe in ("structure","furniture") else (asset.variant,detail)
    RECIPES[asset.recipe](mesh,*args)
    return mesh.data("FRACTAL Kit • "+asset.label,mats)

