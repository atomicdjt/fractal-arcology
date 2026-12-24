"""Small indexed mesh builder for batched, material-assigned kit geometry."""
from math import cos, sin, tau
import bpy
from mathutils import Vector


class Mesh:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.slots = []

    def face(self, vertices, s):
        self.poly(vertices, [tuple(range(len(vertices)))], s)

    def poly(self, vertices, faces, s):
        start = len(self.vertices)
        self.vertices.extend(vertices)
        self.faces.extend(tuple(start+i for i in face) for face in faces)
        self.slots.extend([s]*len(faces))

    def prism(self, contour, z, h, slot):
        n = len(contour)
        self.poly([(x,y,level) for level in (z-h/2,z+h/2) for x,y in contour],
                  [tuple(reversed(range(n))), tuple(range(n,2*n)),
                   *((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))], slot)

    def box(self, center, size, slot, bevel=0):
        x,y,z = center
        a,b,h = size
        a,b = a/2,b/2
        k = min(bevel,a*.48,b*.48)
        outline = [(-a,-b),(a,-b),(a,b),(-a,b)]
        if k:
            outline = [(-a+k,-b),(a-k,-b),(a,-b+k),(a,b-k),(a-k,b),(-a+k,b),(-a,b-k),(-a,-b+k)]
        self.prism([(u+x,v+y) for u,v in outline], z,h,slot)

    def cylinder(self, center, rx, ry, h, slot, n=16):
        x,y,z = center
        self.prism([(x+rx*cos(i*tau/n),y+ry*sin(i*tau/n)) for i in range(n)], z,h,slot)

    def beam(self, start, end, w, h, slot, sides=4):
        a,b = Vector(start),Vector(end)
        direction = b-a
        if direction.length < 1e-6:
            return
        rotation = direction.to_track_quat("Z","Y")
        center = (a+b)/2
        local = Mesh()
        if sides == 4:
            local.box((0,0,0),(w,h,direction.length),slot)
        else:
            local.cylinder((0,0,0),w/2,h/2,direction.length,slot,sides)
        self.poly([tuple(rotation @ Vector(p)+center) for p in local.vertices],local.faces,slot)

    def orb(self, center, size, slot, segments=10, rings=6, phase=0):
        x,y,z = center
        a,b,c = size
        points = [(x,y,z+c)]
        for r in range(1,rings):
            phi = r*tau/(rings*2)
            for i in range(segments):
                az = i*tau/segments + phase
                points.append((x+a*sin(phi)*cos(az),y+b*sin(phi)*sin(az),z+c*cos(phi)))
        bottom = len(points)
        points.append((x,y,z-c))
        faces = []
        for i in range(segments):
            j = (i+1)%segments
            faces.append((0,1+i,1+j))
            for r in range(rings-2):
                idx = 1+r*segments
                faces.append((idx+i,idx+segments+i,idx+segments+j,idx+j))
            idx = 1+(rings-2)*segments
            faces.append((idx+i,bottom,idx+j))
        self.poly(points,faces,slot)

    def data(self, name, materials):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices, [], self.faces)
        mesh.update()
        order = {slot:i for i,slot in enumerate(dict.fromkeys(self.slots))}
        for slot in order:
            mesh.materials.append(materials[slot])
        if self.slots:
            mesh.polygons.foreach_set("material_index", [order[s] for s in self.slots])
        return mesh
