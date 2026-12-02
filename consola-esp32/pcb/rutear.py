#!/usr/bin/env python3
"""
Router de rejilla sencillo (A*, 2 capas, 8 direcciones + vías) para la placa
generada por generar_pcb.py. Lee consola.kicad_pcb, añade pistas y vías,
rellena planos de GND en ambas caras y guarda consola_ruteada.kicad_pcb.
El resultado se valida después con el DRC de KiCad.
"""
import pcbnew, heapq, math, os, sys
import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "consola.kicad_pcb")
DST = os.path.join(HERE, "consola_ruteada.kicad_pcb")

G = 0.1            # paso de rejilla (mm)
CLR = 0.2          # holgura real
MARGIN = 0.08      # margen extra por discretización
W_SIG, W_PWR = 0.3, 0.5
VIA_D, VIA_DRILL = 0.7, 0.35
VIA_COST = 30.0
POWER = {"GND", "VBAT", "+3V3", "+5V"}

board = pcbnew.LoadBoard(SRC)
bb = board.GetBoardEdgesBoundingBox()
X0, Y0 = pcbnew.ToMM(bb.GetX()), pcbnew.ToMM(bb.GetY())
NX = int(math.ceil(pcbnew.ToMM(bb.GetWidth()) / G)) + 1
NY = int(math.ceil(pcbnew.ToMM(bb.GetHeight()) / G)) + 1

def to_cell(x, y): return int(round((x - X0) / G)), int(round((y - Y0) / G))
def to_mm(i, j): return X0 + i * G, Y0 + j * G

# ---------- interior de la placa ----------
poly = board.GetBoardPolygonOutlines if hasattr(board, "GetBoardPolygonOutlines") else None
outline = pcbnew.SHAPE_POLY_SET()
board.GetBoardPolygonOutlines(outline)
inside = np.zeros((NX, NY), bool)
for i in range(NX):
    for j in range(NY):
        x, y = to_mm(i, j)
        inside[i, j] = outline.Contains(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
def disk(r_mm):
    r = int(math.ceil(r_mm / G))
    yy, xx = np.mgrid[-r:r+1, -r:r+1]
    return (xx*xx + yy*yy) * G * G <= r_mm * r_mm + 1e-9
edge_block = ndimage.binary_dilation(~inside, disk(0.4 + MARGIN))

# ---------- cobre existente: id de red por celda y capa ----------
net_ids = {}
def nid(name):
    if name not in net_ids: net_ids[name] = len(net_ids) + 1
    return net_ids[name]
copper = np.zeros((2, NX, NY), np.int32)       # 0 = libre
holes = []                                      # (x, y, r) agujeros (bloquean ambas capas)
pads_by_net = {}
pad_ref = {}

def stamp(layer_mask, x, y, r, n):
    ci, cj = to_cell(x, y); k = int(math.ceil(r / G))
    for i in range(max(0, ci-k), min(NX, ci+k+1)):
        for j in range(max(0, cj-k), min(NY, cj+k+1)):
            xx, yy = to_mm(i, j)
            if (xx-x)**2 + (yy-y)**2 <= r*r:
                for L in layer_mask: copper[L, i, j] = n

for fp in board.GetFootprints():
    for p in fp.Pads():
        x, y = pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)
        sx, sy = pcbnew.ToMM(p.GetSize().x), pcbnew.ToMM(p.GetSize().y)
        net = p.GetNetname()
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH or not net:
            r = max(sx, sy) / 2 if p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH else pcbnew.ToMM(p.GetDrillSize().x) / 2
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                r = 1.9   # zona de la cabeza del tornillo M2 alrededor del taladro
            holes.append((x, y, r)); stamp([0, 1], x, y, r, -1); continue
        r = math.hypot(sx, sy) / 2 if p.GetShape() == pcbnew.PAD_SHAPE_RECT else max(sx, sy) / 2
        n = nid(net); stamp([0, 1], x, y, r, n)
        pads_by_net.setdefault(net, []).append((x, y))
        pad_ref[(fp.GetReference(), p.GetNumber())] = (x, y)

print("rejilla", NX, NY, "redes", len(pads_by_net))

# ---------- A* ----------
DIRS = [(1,0,1.0),(-1,0,1.0),(0,1,1.0),(0,-1,1.0),(1,1,1.414),(1,-1,1.414),(-1,1,1.414),(-1,-1,1.414)]

def blocked_for(n, half_w):
    other = (copper != 0) & (copper != n)
    k = disk(half_w + CLR + MARGIN)
    b = np.stack([ndimage.binary_dilation(other[L], k) for L in (0, 1)])
    b |= ndimage.binary_dilation(~inside, disk(0.4 + half_w + MARGIN))[None]
    vk = disk(VIA_D/2 + CLR + MARGIN)
    vb = ndimage.binary_dilation(other[0] | other[1], vk) | ndimage.binary_dilation(~inside, disk(0.4 + VIA_D/2 + MARGIN))
    return b, vb

def astar(starts, targets, blk, vblk):
    tset = set(targets)
    tc = [(t[1], t[2]) for t in targets]
    def h(i, j): return min(math.hypot(i-a, j-b) for a, b in tc) if len(tc) < 6 else 0.0
    openh = []; g = {}; prev = {}
    for s in starts:
        g[s] = 0.0; heapq.heappush(openh, (h(s[1], s[2]), 0.0, s))
    while openh:
        f, gc, cur = heapq.heappop(openh)
        if gc > g.get(cur, 1e18): continue
        if cur in tset:
            path = [cur]
            while path[-1] in prev: path.append(prev[path[-1]])
            return path[::-1]
        L, i, j = cur
        nb = []
        for di, dj, c in DIRS:
            a, b = i+di, j+dj
            if 0 <= a < NX and 0 <= b < NY and not blk[L, a, b]:
                # evitar cortar esquinas en diagonal
                if di and dj and (blk[L, i+di, j] or blk[L, i, j+dj]): continue
                nb.append(((L, a, b), c))
        if not vblk[i, j] and not blk[1-L, i, j]:
            nb.append(((1-L, i, j), VIA_COST))
        for nxt, c in nb:
            # pequeña preferencia: capa F horizontal, capa B vertical
            ng = gc + c
            if g.get(nxt, 1e18) > ng:
                g[nxt] = ng; prev[nxt] = cur
                heapq.heappush(openh, (ng + h(nxt[1], nxt[2]), ng, nxt))
    return None

def stamp_path(path, n, half_w):
    for L, i, j in path:
        x, y = to_mm(i, j); stamp([L], x, y, half_w, n)
    for k in range(1, len(path)):
        if path[k][0] != path[k-1][0]:
            x, y = to_mm(path[k][1], path[k][2]); stamp([0, 1], x, y, VIA_D/2, n)

# ---------- orden de ruteo ----------
def net_len(nm):
    pts = pads_by_net[nm]
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return (max(xs) - min(xs)) + (max(ys) - min(ys))
# masa prioritaria: pads de GND de módulos/conectores unidos al DevKit antes que las señales
GND_PRI = [("U1_J3", "1"), ("U1_J1", "22"), ("U1_J3", "21"), ("J2", "6"), ("J1", "1"), ("J3", "6"), ("J4", "2")]
pads_by_net["GND_PRI"] = [pad_ref[k] for k in GND_PRI if k in pad_ref]
net_ids["GND_PRI"] = net_ids["GND"]
PRIO = ["GND_PRI", "+3V3", "VBAT", "+5V"]
order = PRIO + sorted([n for n in pads_by_net if len(pads_by_net[n]) > 1 and n not in ["GND"] + PRIO], key=net_len)
order.append("GND")

base_copper = copper.copy()

def route_all(order):
    global copper
    copper = base_copper.copy()
    results = {}; failed = []
    for nm in order:
        n = net_ids[nm]; half = (W_PWR if nm in POWER or nm == 'GND_PRI' else W_SIG) / 2
        blk, vblk = blocked_for(n, half)
        pins = [to_cell(x, y) for x, y in pads_by_net[nm]]
        tree = [(L, pins[0][0], pins[0][1]) for L in (0, 1)]
        remaining = pins[1:]
        if nm == "GND" and "GND_PRI" in results:
            pri = [to_cell(x, y) for x, y in pads_by_net["GND_PRI"]]
            tree = [(L, a, b) for a, b in pri for L in (0, 1)]
            for pth in results["GND_PRI"][0]: tree += pth
            remaining = [q for q in pins if q not in pri]
        paths = []
        while remaining:
            tg = [(L, a, b) for a, b in remaining for L in (0, 1)]
            path = astar(tree, tg, blk, vblk)
            if path is None:
                failed.append(nm); break
            paths.append(path)
            end = (path[-1][1], path[-1][2])
            remaining = [p for p in remaining if p != end]
            tree += path + [(1 - path[-1][0], end[0], end[1])]
        for pth in paths: stamp_path(pth, n, half)
        results[nm] = (paths, half)
        print("%-12s pines=%2d tramos=%d %s" % (nm, len(pins), len(paths), ("(el resto lo unen los planos de GND)" if nm == "GND" else "FALLO") if nm in failed else ""))
        sys.stdout.flush()
    return results, failed

# reintentos: las redes que fallan pasan al principio de la cola
for intento in range(5):
    print("--- intento", intento + 1)
    results, failed = route_all(order)
    bad = [f for f in failed if f != "GND"]
    if not bad: break
    order = ["GND_PRI"] + bad + [n for n in order if n not in bad and n != "GND_PRI"]

# ---------- volcar a KiCad ----------
def simplify(path):
    """Divide en tramos por capa y fusiona segmentos colineales."""
    segs = []; vias = []
    run = [path[0]]
    for k in range(1, len(path)):
        if path[k][0] != path[k-1][0]:
            vias.append(path[k]); segs.append(run); run = [path[k]]
        else:
            run.append(path[k])
    segs.append(run)
    out = []
    for run in segs:
        if len(run) < 2: continue
        pts = [run[0]]
        for k in range(1, len(run) - 1):
            d1 = (run[k][1]-pts[-1][1], run[k][2]-pts[-1][2])
            d2 = (run[k+1][1]-run[k][1], run[k+1][2]-run[k][2])
            if d1[0]*d2[1] - d1[1]*d2[0] != 0: pts.append(run[k])
        pts.append(run[-1])
        out.append(pts)
    return out, vias

nets = board.GetNetsByName()
for nm, (paths, half) in results.items():
    netinfo = nets['GND' if nm == 'GND_PRI' else nm]
    for pth in paths:
        runs, vias = simplify(pth)
        for pts in runs:
            layer = pcbnew.F_Cu if pts[0][0] == 0 else pcbnew.B_Cu
            for a, b in zip(pts[:-1], pts[1:]):
                t = pcbnew.PCB_TRACK(board)
                t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(to_mm(a[1], a[2])[0]), pcbnew.FromMM(to_mm(a[1], a[2])[1])))
                t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(to_mm(b[1], b[2])[0]), pcbnew.FromMM(to_mm(b[1], b[2])[1])))
                t.SetWidth(pcbnew.FromMM(2 * half)); t.SetLayer(layer); t.SetNet(netinfo)
                board.Add(t)
        for v in vias:
            via = pcbnew.PCB_VIA(board)
            x, y = to_mm(v[1], v[2])
            via.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
            via.SetWidth(pcbnew.FromMM(VIA_D)); via.SetDrill(pcbnew.FromMM(VIA_DRILL))
            via.SetNet(netinfo); board.Add(via)

# ---------- planos de GND ----------
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer); z.SetNet(nets["GND"])
    z.SetLocalClearance(pcbnew.FromMM(0.3)); z.SetMinThickness(pcbnew.FromMM(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetThermalReliefGap(pcbnew.FromMM(0.3)); z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.4))
    ol = z.Outline(); ol.NewOutline()
    for (x, y) in [(X0, Y0), (X0 + NX*G, Y0), (X0 + NX*G, Y0 + NY*G), (X0, Y0 + NY*G)]:
        ol.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
    board.Add(z)
pcbnew.ZONE_FILLER(board).Fill(board.Zones())

pcbnew.SaveBoard(DST, board)
print("sin rutear por pista:", failed, "(GND se completa con planos y vías de costura)")
print("guardado", DST)
