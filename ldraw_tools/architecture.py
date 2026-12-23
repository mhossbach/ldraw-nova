"""Plan modules and rectangular placement helpers.

Coordinates at this authoring layer: X/Z in studs, h in LDU upwards. Every
emitted placement is ordinary LDraw: [20*x, -h, 20*z]. Modules use bottom Y=0
and face -Z. These helpers never infer stacking from category bounding boxes.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from builtins import id as id_key

AUTHOR = 'ldraw-nova'
BRICKS = {1:'3005', 2:'3004', 3:'3622', 4:'3010', 6:'3009', 8:'3008'}
PLATES = {1:'3024', 2:'3023b', 3:'3623', 4:'3710', 6:'3666', 8:'3460'}
WIDE_PLATES = {1:'3023b', 2:'3022', 3:'3021', 4:'3020', 6:'3795', 8:'3034'}


@dataclass
class Module:
    name: str
    description: str
    steps: list = field(default_factory=lambda:[[]])
    anchors: dict = field(default_factory=lambda:{'base':{'at':[0,0,0]}})
    children: dict = field(default_factory=dict)
    notes: list = field(default_factory=list)
    serial: int = 0

    def step(self):
        if self.steps[-1]: self.steps.append([])
        return self

    def anchor(self, name, x=0, h=0, z=0):
        self.anchors[name] = {'at':[20*x,-h,20*z]}
        return self

    def add(self, ref, colour, x=0, h=0, z=0, *, yaw=0, id=None, purpose=None, matrix=None, attach=None):
        if isinstance(ref, Module):
            # Keep distinct objects until plan() checks the entire namespace;
            # indexing by name here would silently replace an earlier definition.
            self.children[id_key(ref)] = ref
            ref = ref.name+'.ldr'
        elif not (ref.startswith('@') or ref.endswith(('.ldr','.dat'))):
            ref += '.dat'
        self.serial += 1
        p = dict(id=id or f'p{self.serial:04d}', ref=ref, colour=colour)
        if attach: p['attach']=attach
        else:
            p['at']=[20*x,-h,20*z]
            if matrix is not None: p['matrix']=matrix
            elif yaw: p['yaw']=yaw
        if purpose: p['purpose']=purpose
        self.steps[-1].append(p)
        return p['id']

    def section(self):
        return dict(name=self.name+'.ldr',description=self.description,anchors=self.anchors,
                    steps=[s for s in self.steps if s])

    def plan(self):
        modules={};objects=set()
        def visit(m):
            if id(m) in objects:return
            objects.add(id(m))
            if m.name in modules:
                if modules[m.name].section()!=m.section():
                    raise ValueError('Conflicting module definitions: '+m.name)
            else:modules[m.name]=m
            for child in m.children.values(): visit(child)
        visit(self)
        return dict(version=1,author=AUTHOR,sections=[m.section() for m in modules.values()])


def lengths(n, maximum=8):
    """Tile an integer stud interval with real standard part lengths."""
    if n<0 or int(n)!=n: raise ValueError('Interval length must be a nonnegative integer')
    while n:
        k=next(k for k in [8,6,4,3,2,1] if k<=min(n,maximum))
        yield k
        n-=k


def line(m,x,z,n,h,colour,*,axis='x',plate=False,bond=False,material=None):
    # x/z is the first cell's lower corner along the run, centre across it.
    widths=list(lengths(n,4 if bond else 8))
    if bond and n>1: widths=[1,*lengths(n-1,4)]
    cursor=0
    for width in widths:
        ref=(PLATES if plate else BRICKS)[width]
        if material=='log' and width==4: ref='30137'
        if material=='masonry' and width==2: ref='@bricks.Brick1X2WithEmbossedBricks'
        m.add(ref,colour,x+cursor+width/2 if axis=='x' else x,h,
              z if axis=='x' else z+cursor+width/2,yaw=0 if axis=='x' else 90)
        cursor+=width


def slab(m,x0,z0,w,d,h,colour,*,tile=False):
    """Plate/tile rectangle at body-top h; x0/z0 are its lower bounds."""
    if min(w,d)<0 or int(w)!=w or int(d)!=d: raise ValueError('Integer slab dimensions required')
    z=z0
    while z<z0+d:
        depth=min(2,z0+d-z)
        x=x0
        for width in lengths(w,2 if tile else 8):
            if tile:
                if depth==2 and width==2: m.add('3068b',colour,x+1,h,z+1)
                else:
                    for ix in range(width):
                        for iz in range(depth):m.add('3070b',colour,x+ix+.5,h,z+iz+.5)
            else:
                ref=(WIDE_PLATES if depth==2 else PLATES)[width]
                m.add(ref,colour,x+width/2,h,z+depth/2,yaw=90 if width==1 and depth==2 else 0)
            x+=width
        z+=depth


def ring(m,w,d,h,c,*,plate=True):
    line(m,-w/2,-d/2+.5,w,h,c,plate=plate)
    line(m,-w/2,d/2-.5,w,h,c,plate=plate)
    line(m,-w/2+.5,-d/2+1,d-2,h,c,axis='z',plate=plate)
    line(m,w/2-.5,-d/2+1,d-2,h,c,axis='z',plate=plate)
