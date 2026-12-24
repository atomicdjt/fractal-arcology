"""Deterministic layout, attachment grammar, clearance and graph validation."""
from collections import defaultdict
from dataclasses import asdict, dataclass
from hashlib import sha256
from itertools import combinations
import json
from math import atan2, cos, hypot, pi, sin, sqrt, tau
from random import Random

from .config import PRESETS, Config, VERSION

DECKS = (24., 44.)
RAMP_CLEARANCE = 3.2


@dataclass(frozen=True)
class Tower:
    id: int
    district: int
    x: float
    y: float
    angle: float
    width: float
    floors: int
    pitch: float
    form: str

    @property
    def top(self):
        return 10 + self.floors * self.pitch


@dataclass(frozen=True)
class Pod:
    tower: int
    floor: int
    face: int
    kind: str
    projection: float
    length: float
    z: float
    garden: bool
    interior: bool


@dataclass(frozen=True)
class Link:
    a: int
    b: int
    level: float
    start: tuple
    end: tuple
    covered: bool
    width: float


@dataclass(frozen=True)
class District:
    id: int
    x: float
    y: float
    radius: float
    rail: bool
    garden: bool


@dataclass(frozen=True)
class Plan:
    config: Config
    districts: tuple
    towers: tuple
    pods: tuple
    links: tuple
    estimate: int

    def fingerprint(self):
        return sha256(json.dumps({"engine": VERSION, **asdict(self)}, sort_keys=True).encode()).hexdigest()


def stream(seed, *keys):
    key = ":".join(map(str, (seed, *keys)))
    return Random(int.from_bytes(sha256(key.encode()).digest()[:16], "big"))


def distance(a, b):
    return hypot(a.x - b.x, a.y - b.y)


def segment_distance(x, y, a, b):
    dx, dy = b[0]-a[0], b[1]-a[1]
    u = min(1., max(0., ((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy)))
    return hypot(x-a[0]-u*dx, y-a[1]-u*dy)


def boundary(tower, angle):
    local = angle - tower.angle
    return (tower.width/2 + 1.8) / max(abs(cos(local)), abs(sin(local)))


def make_link(a, b, z, covered, width):
    angle = atan2(b.y-a.y, b.x-a.x)
    ux, uy = cos(angle), sin(angle)
    r1, r2 = boundary(a, angle)-.25, boundary(b, angle+pi)-.25
    return Link(a.id, b.id, z, (a.x+ux*r1, a.y+uy*r1), (b.x-ux*r2, b.y-uy*r2), covered, width)


def crossed(a, b):
    def orient(p, q, v):
        return (q[0]-p[0])*(v[1]-p[1])-(q[1]-p[1])*(v[0]-p[0])
    return (orient(a.start, a.end, b.start)*orient(a.start, a.end, b.end) < 0
            and orient(b.start, b.end, a.start)*orient(b.start, b.end, a.end) < 0)


def clear(link, towers, previous):
    obstruction = any(segment_distance(t.x, t.y, link.start, link.end) <
                      (t.width/2+2)*sqrt(2)+link.width/2
                      for t in towers if t.id not in (link.a, link.b))
    return not obstruction and not any(crossed(link, other) for other in previous)


def build(config):
    c = config.checked()
    count, pitch, bulk, primary = PRESETS[c.preset][2]
    pitch = min(pitch, (c.height-10)/5)
    towers, districts, pods, links = [], [], [], []
    columns = 2 if c.districts < 5 else 3
    spacing = c.span * .97
    for k in range(c.districts):
        rng = stream(c.seed, "district", k)
        column, row = k % columns, k // columns
        x = (column - (min(columns, c.districts)-1)/2)*spacing + rng.uniform(-4, 4)
        y = row*spacing + (column % 2)*12 + rng.uniform(-5, 5)
        radius = c.span*(.255 + .065*c.courtyards)
        phase = rng.uniform(-.24,.24) + (pi/6 if k % 2 else 0)
        n = count + int(c.density > .84)
        districts.append(District(k, x, y, radius, rng.random() < c.transit,
                                  rng.random() < c.gardens))
        for i in range(n):
            az = phase + i*tau/n + rng.uniform(-.1, .1)*c.variation
            r = radius + rng.uniform(-5,5)*c.variation
            width = (11.5 + c.density*3 + rng.uniform(-1.5, 2)*c.variation)*bulk
            h = min(c.height, 54 + (c.height-54)*rng.uniform(.41,.96)*(0.5+c.vertical*.72))
            t = Tower(len(towers), k, x+r*cos(az), y+r*sin(az), az, width,
                      max(5, int((h-10)/pitch)), pitch, primary)
            towers.append(t)
            for floor in range(t.floors):
                z = 10 + floor*pitch
                # Preserve a circulation band above each public landing.
                if any(z < level+5 and z+5 > level-1.5 for level in DECKS):
                    continue
                for step in range(1+c.depth):
                    face = (floor + i + step) % 4
                    chance = c.horizontal*(.74**step)*(.7+c.complexity*.3)
                    if rng.random() >= chance:
                        continue
                    kind = rng.choice(("pod_res", "pod_obs", "pod_work", "pod_civic")) if rng.random() < c.variation*.48 else primary
                    extension = min(width*.89, c.span*.059, rng.uniform(5.0, 10.4)*(0.65+c.horizontal*.45))
                    pods.append(Pod(t.id, floor, face, kind, extension, width*.61, z,
                                    rng.random() < c.gardens, c.interiors and rng.random() < .36))
    candidates = sorted(combinations(towers, 2), key=lambda pair: distance(*pair))
    for z in DECKS:
        parent = list(range(len(towers)))
        selected = []
        def root(i):
            while parent[i] != i:
                i = parent[i]
            return i

        for a,b in candidates:
            rng = stream(c.seed,"bridge",z,a.id,b.id)
            link = make_link(a,b,z,rng.random() < c.bridges*.68, 3.8+c.pedestrian*2.4)
            ra, rb = root(a.id), root(b.id)
            redundant = ra == rb
            if redundant and (a.district != b.district or distance(a,b) > c.span*.55 or rng.random() > c.bridges*c.pedestrian):
                continue
            if clear(link,towers,selected):
                selected.append(link)
                parent[ra] = rb
        links.extend(selected)
    estimate = 90 + len(towers)*40 + sum(t.floors for t in towers)*17 + len(pods)*6 + sum(
        int(hypot(l.end[0]-l.start[0],l.end[1]-l.start[1])/4.8+1)*2 for l in links) + len(districts)*(150+c.span)
    if estimate > c.budget:
        raise ValueError(f"Planning estimate {estimate:,} exceeds the {c.budget:,} generation budget")
    plan = Plan(c, tuple(districts), tuple(towers), tuple(pods), tuple(links), estimate)
    issues = validate(plan)
    if issues:
        raise ValueError("; ".join(issues))
    return plan


def pod_envelope(t, pod):
    angle = t.angle + pod.face*pi/2
    radial = t.width/2 + pod.projection/2-.25
    return t.x+cos(angle)*radial, t.y+sin(angle)*radial, hypot(pod.projection/2, pod.length/2)


def validate(plan):
    issues = []
    towers = plan.towers
    for a,b in combinations(towers,2):
        if distance(a,b) <= (a.width+b.width)*sqrt(2)/2 + 3.6:
            issues.append(f"Tower envelopes overlap ({a.id}, {b.id})")
    attachments = set()
    by_tower = defaultdict(list)
    for pod in plan.pods:
        key = (pod.tower, pod.floor, pod.face)
        if not (0 <= pod.tower < len(towers) and 0 <= pod.face < 4):
            issues.append(f"Invalid host or orientation for {key}")
            continue
        tower = towers[pod.tower]
        if (key in attachments or not 0 <= pod.floor < tower.floors or pod.projection <= 0
                or pod.length <= 0 or abs(pod.z-(10+pod.floor*tower.pitch)) > .001
                or pod.length >= tower.width or pod.projection > tower.width):
            issues.append(f"Invalid pod attachment {key}")
        attachments.add(key)
        by_tower[pod.tower].append(pod)
        x,y,r = pod_envelope(tower,pod)
        for other in towers:
            if other.id != tower.id and hypot(other.x-x, other.y-y) < r+other.width/sqrt(2):
                issues.append(f"Pod {key} intrudes on tower {other.id}")
    for a,b in combinations(towers,2):
        if distance(a,b) > 44:
            continue
        for p in by_tower[a.id]:
            x,y,r = pod_envelope(a,p)
            for q in by_tower[b.id]:
                if abs(p.z-q.z) >= 5:
                    continue
                u,v,s = pod_envelope(b,q)
                if hypot(x-u,y-v) < r+s:
                    issues.append(f"Pod envelopes overlap between towers {a.id} and {b.id}")
    for z in DECKS:
        graph = defaultdict(set)
        previous = []
        for link in (l for l in plan.links if l.level == z):
            if (link.a not in range(len(towers)) or link.b not in range(len(towers)) or link.a == link.b
                    or link.width < RAMP_CLEARANCE or link.start == link.end
                    or min(towers[link.a].top, towers[link.b].top) < z or not clear(link,towers,previous)):
                issues.append(f"Blocked landing {link.a}–{link.b} at {z:g} m")
                continue
            graph[link.a].add(link.b)
            graph[link.b].add(link.a)
            previous.append(link)
        reached, pending = set(), [0]
        while pending:
            index = pending.pop()
            if index not in reached:
                reached.add(index)
                pending.extend(graph[index]-reached)
        if len(reached) != len(towers):
            issues.append(f"Pedestrian graph disconnected at {z:g} m")
    return issues
