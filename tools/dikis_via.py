"""GND dikis via'lari ve RF yol citleri (inceleme B2/B3, 25 Ara. 2026).

Kullanim: python -I dikis_via.py <kart.kicad_pcb> [izgara_mm=5] [cit_adim_mm=3]
Ardindan isil_dolu.py ile dokum yeniden doldurulur.
- Izgara: her noktada 0,6/0,3 mm GND via; yalniz F.Cu VE B.Cu GND dokumunun DOLU alaninin icindeyse ve hicbir
  katmanda baska agin bakirina (ped, yol, via) 0,35 mm'den yakin degilse, THT parca govdesi disindaysa.
- Cit: RF agi yollari (AMP_OUT, LPF_OUT, CPL_OUT, RF_OUT, DA, DB, F*_OUT) boyunca her iki yanda,
  yol kenarindan 1,2 mm disarida, cit_adim aralikla ayni kurallarla.
Mevcut GND via'larina 1,5 mm'den yakin yeni via konmaz.
"""
import math
import sys

import pcbnew

mm = pcbnew.FromMM
T = pcbnew.ToMM
b = pcbnew.LoadBoard(sys.argv[1])
IZ = float(sys.argv[2]) if len(sys.argv) > 2 else 5.0
CA = float(sys.argv[3]) if len(sys.argv) > 3 else 3.0
GND = b.FindNet("GND")
CU = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]
CIT_AG = {"AMP_OUT", "LPF_OUT", "CPL_OUT", "RF_OUT", "DA", "DB"} | {f"F{n}_OUT" for n in (1, 2, 3, 4, 6)}

gnd_zon = {L: [z for z in b.Zones() if z.GetNetname() == "GND" and z.IsOnLayer(L)] for L in (pcbnew.F_Cu, pcbnew.B_Cu)}
engel = []          # (katman, sekil, ag, ped tipi)
for f in b.Footprints():
    for p in f.Pads():
        for L in CU:
            if p.IsOnLayer(L):   # GND SMD pedleri de engel: via pede girmesin (inceleme N1, 25 Ara.)
                engel.append((L, p.GetEffectiveShape(L), p.GetNetname(), p.GetAttribute()))
for t in b.GetTracks():
    if t.GetNetname() == "GND" and t.GetClass() != "PCB_VIA":
        continue
    lays = CU if t.GetClass() == "PCB_VIA" else [t.GetLayer()]
    for L in lays:
        engel.append((L, t.GetEffectiveShape(L), t.GetNetname(), None))
for d in b.GetDrawings():                       # bakir yazilar (TA8BMO) de engel
    if d.GetLayer() in (pcbnew.F_Cu, pcbnew.B_Cu):
        engel.append((d.GetLayer(), d.GetEffectiveShape(d.GetLayer()), "", None))
gvia = [t.GetPosition() for t in b.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() == "GND"]
govde = []          # THT parcalarin govdesi (via govde altina konmaz)
for f in b.Footprints():
    if f.GetAttributes() & pcbnew.FP_THROUGH_HOLE and not f.GetReference().startswith("H"):
        govde.append(f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd).BBox())
kenar = b.GetBoardEdgesBoundingBox()
kenar.Inflate(-mm(1.0))
eklenen = []


def uygun(x, y):
    p = pcbnew.VECTOR2I(mm(x), mm(y))
    if not kenar.Contains(p):
        return False
    # en az bir dis yuzde GND dokumu dolu olmali (B3 kalanlari: yalniz bir yuzu GND olan adaciklar da dikilsin)
    if not any(any(z.HitTestFilledArea(L, p) for z in gnd_zon[L]) for L in (pcbnew.F_Cu, pcbnew.B_Cu)):
        return False
    if any(c.Contains(p) for c in govde):
        return False
    for q in gvia + eklenen:
        if math.hypot(T(q.x) - x, T(q.y) - y) < 1.5:
            return False
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(p)
    v.SetWidth(mm(0.6))
    v.SetDrill(mm(0.3))
    for (L, sh, n, at) in engel:
        if n == "GND" and at is None:          # GND yol/via: ayni ag, via ustune binebilir
            continue
        if at == pcbnew.PAD_ATTRIB_SMD and n == "GND":   # GND SMD ped: via pede degmesin, 0,25 mm pay
            if sh.BBox().Distance(p) < mm(2.0) and v.GetEffectiveShape(L).Collide(sh, mm(0.25)):
                return False
            continue
        if sh.BBox().Distance(p) > mm(4.0):
            continue
        # GND kaplamali delik (montaj deligi vb.): delik-delik araligi icin yine engel. RF sinifi 0,5 mm + pay.
        if v.GetEffectiveShape(L).Collide(sh, mm(0.6)):
            return False
    return True


def koy(x, y):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    v.SetWidth(mm(0.6))
    v.SetDrill(mm(0.3))
    v.SetNet(GND)
    b.Add(v)
    eklenen.append(v.GetPosition())


n_cit = 0
for t in list(b.GetTracks()):
    if t.GetClass() == "PCB_VIA" or t.GetNetname() not in CIT_AG:
        continue
    s, e = t.GetStart(), t.GetEnd()
    x1, y1, x2, y2 = T(s.x), T(s.y), T(e.x), T(e.y)
    L = math.hypot(x2 - x1, y2 - y1)
    if L < 0.5:
        continue
    ux, uy = (x2 - x1) / L, (y2 - y1) / L
    off = T(t.GetWidth()) / 2 + 1.2
    k = 0.0
    while k <= L:
        for sgn in (1, -1):
            x, y = x1 + ux * k - uy * off * sgn, y1 + uy * k + ux * off * sgn
            if uygun(x, y):
                koy(x, y)
                n_cit += 1
        k += CA
n_iz = 0
y = kenar.GetTop()
while y <= kenar.GetBottom():
    x = kenar.GetLeft()
    while x <= kenar.GetRight():
        if uygun(T(x), T(y)):
            koy(T(x), T(y))
            n_iz += 1
        x += mm(IZ)
    y += mm(IZ)
pcbnew.SaveBoard(sys.argv[1], b)
print(f"cit via {n_cit}, izgara via {n_iz}, onceki GND via {len(gvia)}")
