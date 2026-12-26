"""Yollu kartta bir alt yuz SMD parcasini yakindaki serbest bir yere tasir.
Kullanim: python parca_tasi.py kart.kicad_pcb REF [yaricap_mm]
Kosullar: ayni yuzdeki avlulara girmez; pedler baska aglarin bakirindan (yol, via, ped) >= 0,3 mm uzak.
Maliyet: her pedin kendi aginin (bu parca disindaki) en yakin bakirina uzakligi."""
import math
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
REF = sys.argv[2]
RAD = float(sys.argv[3]) if len(sys.argv) > 3 else 12.0
KTH = int(sys.argv[4]) if len(sys.argv) > 4 else 0       # k'inci en iyi aday (0 = en iyi)
T, mm = pcbnew.ToMM, pcbnew.FromMM
CLS_CLR = {"DRAIN": 0.5, "RF_GUC": 0.5, "GUC": 0.4, "VBAT": 0.3, "RF_GIRIS": 0.3, "BESLEME": 0.25}


import functools


@functools.lru_cache(maxsize=None)
def clr_of(netname):
    n = b.FindNet(netname)
    if n is None or not netname:
        return 0.25
    try:
        c = n.GetNetClassName()
    except Exception:
        c = n.GetNetClass().GetName()
    return CLS_CLR.get(c.split(",")[0], 0.2) + 0.05
f = b.FindFootprintByReference(REF)
layer = pcbnew.B_Cu if f.IsFlipped() else pcbnew.F_Cu
cyl = pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd
x0c, y0c = T(f.GetPosition().x), T(f.GetPosition().y)
rot0 = f.GetOrientationDegrees()


def bb(o):
    r = o.BBox() if hasattr(o, "BBox") else o.GetBoundingBox()
    return T(r.GetX()), T(r.GetY()), T(r.GetRight()), T(r.GetBottom())


def segd(px, py, x0, y0, x1, y1):
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - x0) * dx + (py - y0) * dy) / L2))
    return math.hypot(px - (x0 + t * dx), py - (y0 + t * dy))


crts = []
for g in b.GetFootprints():
    if g is f or g.IsFlipped() != f.IsFlipped():
        continue
    ps = g.GetCourtyard(cyl)
    if ps.OutlineCount():
        crts.append(bb(ps))
copper = []        # (net, kind, geom, half)
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T:
        copper.append((t.GetNetname(), "v", (T(t.GetPosition().x), T(t.GetPosition().y)) * 2,
                       T(t.GetWidth(pcbnew.F_Cu)) / 2))
    elif t.GetLayer() == layer:
        copper.append((t.GetNetname(), "t", (T(t.GetStart().x), T(t.GetStart().y), T(t.GetEnd().x), T(t.GetEnd().y)),
                       T(t.GetWidth()) / 2))
for p in b.GetPads():
    if p.GetParentFootprint().GetReference() == REF:
        continue
    if p.IsOnLayer(layer) or p.GetDrillSize().x > 0:
        x1, y1, x2, y2 = bb(p)
        copper.append((p.GetNetname(), "r", (x1, y1, x2, y2), 0.0))

M = RAD + 6
copper = [c for c in copper
          if (min(c[2][0], c[2][2]) < x0c + M and max(c[2][0], c[2][2]) > x0c - M
              and min(c[2][1], c[2][3]) < y0c + M and max(c[2][1], c[2][3]) > y0c - M)]
cands = []
steps = [i * 0.5 for i in range(int(-RAD * 2), int(RAD * 2) + 1)]
for rot in (0, 90, 180, 270):
    for dx in steps:
        for dy in steps:
            if dx * dx + dy * dy > RAD * RAD:
                continue
            f.SetOrientationDegrees(rot)
            f.SetPosition(pcbnew.VECTOR2I(mm(x0c + dx), mm(y0c + dy)))
            c = bb(f.GetCourtyard(cyl))
            if c[0] < 1 or c[1] < 1 or c[2] > 188 or c[3] > 105:
                continue
            if any(c[0] < o[2] and o[0] < c[2] and c[1] < o[3] and o[1] < c[3] for o in crts):
                continue
            ok, cost = True, 0.0
            for p in f.Pads():
                pb = bb(p)
                pn = p.GetNetname()
                cx, cy = (pb[0] + pb[2]) / 2, (pb[1] + pb[3]) / 2
                hr = max(pb[2] - pb[0], pb[3] - pb[1]) / 2
                near = 1e9
                for n, kind, g, half in copper:
                    if kind == "r":
                        d = math.hypot(max(g[0] - pb[2], pb[0] - g[2], 0), max(g[1] - pb[3], pb[1] - g[3], 0))
                    else:
                        d = segd(cx, cy, *g) - half - hr
                    if n != pn or not pn:
                        if d < clr_of(n):
                            ok = False
                            break
                    else:
                        near = min(near, max(0.0, d))
                if not ok:
                    break
                cost += near if near < 1e9 else 50.0
            if ok:
                cands.append((cost, rot, x0c + dx, y0c + dy))
cands.sort()
secim = []
for c_ in cands:                      # birbirinden >= 1,5 mm uzak adaylar
    if all(math.hypot(c_[2] - s[2], c_[3] - s[3]) >= 1.5 for s in secim):
        secim.append(c_)
if len(secim) <= KTH:
    print(f"{REF}: {KTH}. aday yok ({len(secim)} aday, {RAD} mm icinde)")
    sys.exit(1)
best = secim[KTH]
_, rot, x, y = best
f.SetOrientationDegrees(rot)
f.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[1], b)
print(f"{REF}: ({x0c:.2f},{y0c:.2f}) rot {rot0:.0f} -> ({x:.2f},{y:.2f}) rot {rot}, maliyet {best[0]:.1f}")
print("  pedler:", [(p.GetNumber(), p.GetNetname(), round(T(p.GetPosition().x), 2), round(T(p.GetPosition().y), 2))
                    for p in f.Pads()])
