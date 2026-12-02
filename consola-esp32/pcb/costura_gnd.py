#!/usr/bin/env python3
"""Añade vías de costura GND (une los planos de masa de ambas caras) donde caben."""
import pcbnew, math, sys

f = sys.argv[1] if len(sys.argv) > 1 else "consola_ruteada.kicad_pcb"
b = pcbnew.LoadBoard(f)
mm = pcbnew.ToMM
gnd = b.GetNetsByName()["GND"]
VIA_R, CLR, STEP = 0.35, 0.3, 6.0

def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L = dx*dx + dy*dy
    t = 0 if L == 0 else max(0, min(1, ((px-ax)*dx + (py-ay)*dy) / L))
    return math.hypot(px - (ax + t*dx), py - (ay + t*dy))

obst = []   # (tipo, datos, radio)
for t in b.GetTracks():
    if t.GetNetname() == "GND" and t.GetClass() != "PCB_VIA": continue
    if t.GetClass() == "PCB_VIA":
        obst.append(("c", (mm(t.GetPosition().x), mm(t.GetPosition().y)), mm(t.GetWidth())/2 + (0 if t.GetNetname()=="GND" else 0)))
    else:
        obst.append(("s", (mm(t.GetStart().x), mm(t.GetStart().y), mm(t.GetEnd().x), mm(t.GetEnd().y)), mm(t.GetWidth())/2))
for fp in b.GetFootprints():
    for p in fp.Pads():
        r = max(mm(p.GetSize().x), mm(p.GetSize().y)) * 0.75
        if not p.GetNetname(): r = max(r, 2.6)       # taladros de montaje / cabezas de tornillo
        obst.append(("c", (mm(p.GetPosition().x), mm(p.GetPosition().y)), r))

outline = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(outline)
bb = b.GetBoardEdgesBoundingBox()
x0, y0, x1, y1 = mm(bb.GetX()), mm(bb.GetY()), mm(bb.GetRight()), mm(bb.GetBottom())

def inside(x, y, m):
    for dx, dy in [(0,0),(m,0),(-m,0),(0,m),(0,-m),(m,m),(-m,-m),(m,-m),(-m,m)]:
        if not outline.Contains(pcbnew.VECTOR2I(pcbnew.FromMM(x+dx), pcbnew.FromMM(y+dy))): return False
    return True

added = 0
y = y0 + 2
while y < y1 - 1:
    x = x0 + 2
    while x < x1 - 1:
        if inside(x, y, VIA_R + 0.6):
            ok = True
            for kind, d, r in obst:
                dist = math.hypot(x-d[0], y-d[1]) if kind == "c" else seg_dist(x, y, *d)
                if dist < r + VIA_R + CLR: ok = False; break
            if ok:
                v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
                v.SetWidth(pcbnew.FromMM(2*VIA_R)); v.SetDrill(pcbnew.FromMM(0.35)); v.SetNet(gnd); b.Add(v)
                obst.append(("c", (x, y), VIA_R)); added += 1
        x += STEP
    y += STEP

for z in b.Zones(): z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
# los pads GND de los pulsadores se unen al plano en sólido (evita radios térmicos incompletos)
for fp in b.GetFootprints():
    if fp.GetReference().startswith("SW_"):
        for p in fp.Pads():
            if p.GetNetname() == "GND": p.SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())

# quitar vías de costura que no queden dentro del plano en las dos caras
nuevas = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() == "GND"
          and abs(mm(t.GetWidth()) - 2*VIA_R) < 1e-6]
quitadas = 0
for v in nuevas:
    pos = v.GetPosition(); ok = True
    for z in b.Zones():
        if not z.GetFilledPolysList(z.GetLayer()).Contains(pos): ok = False
    if not ok:
        b.Remove(v); quitadas += 1
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
print("vias sueltas quitadas:", quitadas)
pcbnew.SaveBoard(f, b)
pcbnew.WriteDRCReport(b, f + ".rpt", pcbnew.EDA_UNITS_MILLIMETRES, True)
print("vias de costura:", added)
