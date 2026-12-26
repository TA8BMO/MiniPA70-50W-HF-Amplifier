"""Bir ag parcasini (baslangic noktasi, katmani) baska katmandaki ayni ag bakirina kisa duz yol + via ile baglar.
Adaylar 0,2 mm izgarada r mm icinde; via (0,6/0,3) tum katmanlarda baska ag bakirindan (kendi + karsi sinif
araligi), deliklerden 0,25 mm ve kart kenarindan 0,5 mm uzak olmali; hedef katmanda ayni agin dokum dolgusu
ya da yolu viaya degmeli. Baslangictan viaya yol (w mm) baska ag bakirina carpmamali. En kisa aday secilir.
Kullanim: python via_bul.py kart AG x y BASLANGIC_KATMANI HEDEF_KATMANI [r] [w]"""
import math
import sys

import pcbnew

PCB, NET = sys.argv[1], sys.argv[2]
X, Y = float(sys.argv[3]), float(sys.argv[4])
LM = {"F": pcbnew.F_Cu, "In1": pcbnew.In1_Cu, "In2": pcbnew.In2_Cu, "B": pcbnew.B_Cu}
LS, LT = LM[sys.argv[5]], LM[sys.argv[6]]
R = float(sys.argv[7]) if len(sys.argv) > 7 else 4.0
W = float(sys.argv[8]) if len(sys.argv) > 8 else 0.3
VD, VH = 0.6, 0.3
mm, T = pcbnew.FromMM, pcbnew.ToMM
V = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))
b = pcbnew.LoadBoard(PCB)
net = b.FindNet(NET)
nc = net.GetNetCode()
CU = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]
BEN = 0.25 if NET == "GND" else 0.2
_own = [p for p in b.GetPads() if p.GetNetCode() == nc]
if _own:                                # kendi sinif araligi (or. BESLEME 0,25) + yuvarlama payi
    BEN = max(BEN, T(_own[0].GetOwnClearance(pcbnew.F_Cu)))
BEN += 0.01

obs = {L: [] for L in CU}           # (shape, gereken aralik)
holes = []
for p in b.GetPads():
    if p.GetDrillSize().x > 0:
        holes.append((T(p.GetPosition().x), T(p.GetPosition().y), T(p.GetDrillSize().x) / 2))
    if p.GetNetCode() == nc:
        continue
    for L in CU:
        if p.IsOnLayer(L):
            obs[L].append((p.GetEffectiveShape(L), max(BEN, T(p.GetOwnClearance(L)))))
for t in b.GetTracks():
    via = t.Type() == pcbnew.PCB_VIA_T
    if via:
        holes.append((T(t.GetPosition().x), T(t.GetPosition().y), T(t.GetDrillValue()) / 2))
    if t.GetNetCode() == nc:
        continue
    for L in CU:
        if (via and t.IsOnLayer(L)) or (not via and t.GetLayer() == L):
            obs[L].append((t.GetEffectiveShape(L), max(BEN, T(t.GetOwnClearance(L)))))
edge = b.GetBoardEdgesBoundingBox()
EX0, EY0, EX1, EY1 = T(edge.GetX()), T(edge.GetY()), T(edge.GetRight()), T(edge.GetBottom())
hedef_dolgu = [z.GetFilledPolysList(LT) for z in b.Zones() if z.GetNetCode() == nc and z.IsOnLayer(LT)]
hedef_yol = [t for t in b.GetTracks() if t.GetNetCode() == nc and t.Type() == pcbnew.PCB_TRACE_T
             and t.GetLayer() == LT]


def carpar(shape, L):
    return any(s.Collide(shape, mm(c)) for s, c in obs[L])


def via_sekli(x, y):
    return pcbnew.SHAPE_CIRCLE(V(x, y), mm(VD / 2))


def hedefe_deger(x, y):
    c = via_sekli(x, y)
    if any(P.Contains(V(x, y)) for P in hedef_dolgu):
        return True
    return any(t.GetEffectiveShape(LT).Collide(c, 0) for t in hedef_yol)


best = None
n = int(R / 0.2)
for i in range(-n, n + 1):
    for j in range(-n, n + 1):
        x, y = X + i * 0.2, Y + j * 0.2
        d = math.hypot(x - X, y - Y)
        if d > R or (best and d >= best[0]):
            continue
        if x - VD / 2 < EX0 + 0.5 or x + VD / 2 > EX1 - 0.5 or y - VD / 2 < EY0 + 0.5 or y + VD / 2 > EY1 - 0.5:
            continue
        if any(math.hypot(x - hx, y - hy) < hr + VH / 2 + 0.25 for hx, hy, hr in holes):
            continue
        vs = via_sekli(x, y)
        if any(carpar(vs, L) for L in CU):
            continue
        if not hedefe_deger(x, y):
            continue
        if d > 0.01:
            seg = pcbnew.SHAPE_SEGMENT(V(X, Y), V(x, y), mm(W))
            if carpar(seg, LS):
                continue
        best = (d, x, y)
if not best:
    print(f"{NET} ({X},{Y}): uygun via yeri yok (r={R})")
    sys.exit(1)
d, x, y = best
v = pcbnew.PCB_VIA(b)
v.SetPosition(V(x, y))
v.SetWidth(mm(VD))
v.SetDrill(mm(VH))
v.SetNetCode(nc)
v.SetLocked(True)
b.Add(v)
if d > 0.01:
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(V(X, Y))
    t.SetEnd(V(x, y))
    t.SetWidth(mm(W))
    t.SetLayer(LS)
    t.SetNetCode(nc)
    t.SetLocked(True)
    b.Add(t)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(PCB, b)
print(f"{NET}: via ({x:.2f},{y:.2f}), yol {d:.2f} mm")
