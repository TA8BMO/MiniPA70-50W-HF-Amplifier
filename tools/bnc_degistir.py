"""A9 (25 Ara. 2026): J1/J2'yi direnc.net DSTK22917 BNC footprint'iyle degistirir.

Kullanim: python -I bnc_degistir.py <kart.kicad_pcb> <minipa70.pretty>
Merkez pin (182; 10) ve (182; 92), agiz +x (arka kenar x 189). RF_IN / RF_OUT yollari silinir (el_yol ile yeniden:
RF_OUT:1.0 F, RF_IN F,B); yeni pedlerle cakisan yabanci yollar silinir ve listelenir.
"""
import sys

import pcbnew

mm = pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))  # noqa: E731
b = pcbnew.LoadBoard(sys.argv[1])
fp = {f.GetReference(): f for f in b.Footprints()}
CU = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]
YER = {"J1": (182.0, 10.0, "RF IN (QMX+) BNC disi dik aci PCB panel (direnc.net DSTK22917)"),
       "J2": (182.0, 92.0, "RF OUT (ATU-100) BNC disi dik aci PCB panel (direnc.net DSTK22917)")}
bilgi = {}
for r in YER:
    o = fp[r]
    bilgi[r] = (o.GetPath(), {p.GetNumber(): p.GetNet() for p in o.Pads() if p.GetNumber() in ("1", "2")})
for r in YER:
    b.Remove(fp[r])
yeni_ped = []
fp_yeni = {}
for r, (x, y, val) in YER.items():
    f = pcbnew.FootprintLoad(sys.argv[2], "BNC_DSTK22917_Dik")
    f.SetFPID(pcbnew.LIB_ID("minipa70", "BNC_DSTK22917_Dik"))
    f.SetReference(r)
    f.SetValue(val)
    f.SetPath(bilgi[r][0])
    b.Add(f)
    fp_yeni[r] = f
    f.SetOrientationDegrees(0)
    f.SetPosition(V(x, y))
    for p in f.Pads():
        p.SetNet(bilgi[r][1][p.GetNumber()])
        for L in CU:
            yeni_ped.append((L, p.GetEffectiveShape(L), p.GetNetname()))
    print(r, [(p.GetNumber(), p.GetNetname(), round(pcbnew.ToMM(p.GetPosition().x), 2), round(pcbnew.ToMM(p.GetPosition().y), 2)) for p in f.Pads()])
# yeni pedlerin altinda kalan alt yuz SMD parcalari: bos yere tasi, pedlerine bagli yollari sil
import math
merkez = [p.GetPosition() for r in YER for p in fp_yeni[r].Pads()]
tasi = []
for g in b.Footprints():
    if g.GetReference() in YER or not g.IsFlipped():
        continue
    for q in g.Pads():
        if any(q.GetEffectiveShape(pcbnew.B_Cu).Collide(s2, mm(0.6)) for (L2, s2, n2) in yeni_ped if L2 == pcbnew.B_Cu):
            tasi.append(g)
            break


def bos(g):
    g.BuildCourtyardCaches()
    cy = g.GetCourtyard(pcbnew.B_CrtYd).BBox()
    cy.Inflate(mm(0.3))
    for h in b.Footprints():
        if h.GetReference() == g.GetReference():
            continue
        if h.IsFlipped() and h.GetCourtyard(pcbnew.B_CrtYd).BBox().Intersects(cy):
            return False
        for q in h.Pads():
            if q.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and q.GetBoundingBox().Intersects(cy):
                return False
    for t in b.GetTracks():
        if (t.GetClass() == "PCB_VIA" or t.GetLayer() == pcbnew.B_Cu) and t.GetBoundingBox().Intersects(cy):
            return False
    k = b.GetBoardEdgesBoundingBox()
    k.Inflate(-mm(1))
    return k.Contains(cy.GetOrigin()) and k.Contains(cy.GetEnd())


tasinan_ag = set()
for g in tasi:
    for q in g.Pads():
        tasinan_ag.add(q.GetNetname())
    ox, oy = pcbnew.ToMM(g.GetPosition().x), pcbnew.ToMM(g.GetPosition().y)
    eski_rot = g.GetOrientationDegrees()
    for t in list(b.GetTracks()):
        if t.GetNetname() in tasinan_ag and t.GetNetname() != "GND":
            pass
    yer = None
    for rr in [x * 0.5 for x in range(4, 40)]:
        for k in range(int(2 * math.pi * rr / 0.5)):
            a = k * 0.5 / rr
            for rot in (0, 90):
                g.SetOrientationDegrees(rot)
                g.SetPosition(V(ox - 6 + rr * math.cos(a), oy + rr * math.sin(a)))
                if bos(g):
                    yer = (round(ox - 6 + rr * math.cos(a), 2), round(oy + rr * math.sin(a), 2), rot)
                    break
            if yer:
                break
        if yer:
            break
    if yer is None:                       # yer yoksa eski yerine geri koy (ayni ag GND temasi zararsiz)
        g.SetOrientationDegrees(eski_rot)
        g.SetPosition(V(ox, oy))
    print("tasindi", g.GetReference(), "->", yer)
sil, ag = [], {}
for t in b.GetTracks():
    if t.GetNetname() in tasinan_ag and t.GetNetname() != "GND" and t.GetNetname() not in ("RF_IN", "RF_OUT"):
        sil.append(t)
        ag[t.GetNetname()] = ag.get(t.GetNetname(), 0) + 1
    elif t.GetClass() == "PCB_VIA" and t.GetNetname() == "GND" and any((t.GetPosition() - c).EuclideanNorm() < mm(2.2) for c in merkez):
        sil.append(t)
sil_id = {t.m_Uuid.AsString() for t in sil}
for t in b.GetTracks():
    if t.m_Uuid.AsString() in sil_id:
        continue
    n = t.GetNetname()
    if n in ("RF_IN", "RF_OUT"):
        sil.append(t)
        continue
    lays = CU if t.GetClass() == "PCB_VIA" else [t.GetLayer()]
    for L in lays:
        sh = t.GetEffectiveShape(L)
        if any(L2 == L and n2 != n and sh.Collide(s2, mm(0.55)) for (L2, s2, n2) in yeni_ped):
            sil.append(t)
            ag[n] = ag.get(n, 0) + 1
            break
for t in sil:
    b.Remove(t)
pcbnew.SaveBoard(sys.argv[1], b)
print("silinen", len(sil), "cakisan yabanci:", ag)
print("YENIDEN CIZILECEK:", ",".join(sorted(k for k in ag if k != "GND")))
