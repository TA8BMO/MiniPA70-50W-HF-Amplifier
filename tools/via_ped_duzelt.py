"""Inceleme N1 (25 Ara. 2026): SMD ped icindeki/pede degen via'lari pedin disina tasir (kopek kemigi).

Kullanim: python -I via_ped_duzelt.py <kart.kicad_pcb>   (yaninda .kicad_pro; sonra isil_dolu.py + DRC)
Her via icin: degdigi SMD ped(ler) bulunur; pedin cevresinde, ped kenarindan >= 0,25 mm, baska aglara (tum katmanlar)
>= 0,3 mm (RF siniflari 0,55 mm) bos bir nokta aranir. Via oraya tasinir; pedden yeni via'ya ped katmaninda kisa boyun yol,
eski via konumunda biten diger katman yollarina da eski -> yeni konum uzatma yolu eklenir (cakismasizsa).
Yer bulunamayan via'lar raporlanir (elle ya da dolgulu via-in-pad).
"""
import math
import sys

import pcbnew

mm = pcbnew.FromMM
T = pcbnew.ToMM
b = pcbnew.LoadBoard(sys.argv[1])
ESIK = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0   # ped kenari-via kenari bu mesafeden yakinsa da tasi (mm)
CU = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]
RF = ("AMP_OUT", "LPF_OUT", "CPL_OUT", "RF_OUT", "DA", "DB", "LAD_", "F1_", "F2_", "F3_", "F4_", "F6_")
RFG = ("RF_IN", "BYP_IN", "P1_", "PAD_", "EQ_", "AMP_IN", "T1_IN", "GA", "GB", "GX_", "GS_", "FB_")   # RF_GIRIS 0,3 mm


def acik(n):
    return 0.55 if n.startswith(RF) else (0.35 if n.startswith(RFG) else 0.22)   # Default 0,2 mm


smd = []        # (katman, sekil, ag, ped)
engel = []      # (katman, sekil, ag)
for f in b.Footprints():
    for p in f.Pads():
        for L in CU:
            if p.IsOnLayer(L):
                sh = p.GetEffectiveShape(L)
                engel.append((L, sh, p.GetNetname()))
                if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
                    smd.append((L, sh, p.GetNetname(), p))
vias, tracks = [], []
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA":
        vias.append(t)
    else:
        tracks.append(t)
for t in tracks + vias:
    for L in (CU if t.GetClass() == "PCB_VIA" else [t.GetLayer()]):
        engel.append((L, t.GetEffectiveShape(L), t.GetNetname()))
kenar = b.GetBoardEdgesBoundingBox()
kenar.Inflate(-mm(0.8))

plan = []       # (eski via, yeni konum, [(katman, baslangic, genislik)])
yoksa = []
for v in vias:
    pos = v.GetPosition()
    n = v.GetNetname()
    deg = [(L, sh, pn, p) for (L, sh, pn, p) in smd
           if sh.BBox().Distance(pos) < mm(2) and v.GetEffectiveShape(L).Collide(sh, mm(ESIK))]
    if not deg:
        continue
    vr = T(v.GetWidth(pcbnew.F_Cu)) / 2
    ek = [t for t in tracks if t.GetNetname() == n and
          ((t.GetStart() - pos).EuclideanNorm() < mm(vr) or (t.GetEnd() - pos).EuclideanNorm() < mm(vr))]
    L0, _, _, p0 = deg[0]
    pc = p0.GetPosition()
    pr = max(T(p0.GetBoundingBox().GetWidth()), T(p0.GetBoundingBox().GetHeight())) / 2
    bulundu = None
    for d in [pr + 0.25 + vr + 0.05 * i for i in range(0, 110)]:   # ~5,5 mm yaricapa kadar
        for k in range(36):
            a = k * math.pi / 18
            q = pcbnew.VECTOR2I(int(pc.x + mm(d * math.cos(a))), int(pc.y + mm(d * math.sin(a))))
            if not kenar.Contains(q):
                continue
            nv = pcbnew.PCB_VIA(b)
            nv.SetPosition(q)
            nv.SetWidth(v.GetWidth(pcbnew.F_Cu))
            nv.SetDrill(v.GetDrillValue())
            ok = True
            for (L, sh, en) in engel:
                if en == n or sh.BBox().Distance(q) > mm(3):
                    continue
                if nv.GetEffectiveShape(L).Collide(sh, mm(max(acik(n), acik(en)))):
                    ok = False
                    break
            if ok:      # ayni agin SMD pedlerine de degmesin
                for (L, sh, pn, p) in smd:
                    if sh.BBox().Distance(q) < mm(2) and nv.GetEffectiveShape(L).Collide(sh, mm(0.25)):
                        ok = False
                        break
            if not ok:
                continue
            segs = [(L0, pc, max(0.25, min(0.4, T(v.GetWidth(pcbnew.F_Cu)) - 0.2)))]
            for t in ek:
                if t.GetLayer() != L0:
                    segs.append((t.GetLayer(), pos, T(t.GetWidth())))
            for (L, a0, w) in segs:
                s = pcbnew.PCB_TRACK(b)
                s.SetStart(a0)
                s.SetEnd(q)
                s.SetWidth(mm(w))
                s.SetLayer(L)
                for (L2, sh, en) in engel:
                    if L2 == L and en != n and sh.BBox().Distance(q) < mm(5):
                        if s.GetEffectiveShape(L).Collide(sh, mm(max(acik(n), acik(en)) - 0.05)):
                            ok = False
                            break
                if not ok:
                    break
            if ok:
                bulundu = (q, segs)
                break
        if bulundu:
            break
    if bulundu:
        plan.append((v, bulundu[0], bulundu[1]))
    else:
        yoksa.append((n, round(T(pos.x), 2), round(T(pos.y), 2), deg[0][3].GetParentFootprint().GetReference()))

for v, q, segs in plan:
    n = v.GetNet()
    nv = pcbnew.PCB_VIA(b)
    nv.SetPosition(q)
    nv.SetWidth(v.GetWidth(pcbnew.F_Cu))
    nv.SetDrill(v.GetDrillValue())
    nv.SetNet(n)
    nv.SetLocked(v.IsLocked())
    b.Add(nv)
    for (L, a0, ww) in segs:
        s = pcbnew.PCB_TRACK(b)
        s.SetStart(a0)
        s.SetEnd(q)
        s.SetWidth(mm(ww))
        s.SetLayer(L)
        s.SetNet(n)
        s.SetLocked(v.IsLocked())
        b.Add(s)
for v, q, segs in plan:
    b.Remove(v)
pcbnew.SaveBoard(sys.argv[1], b)
print("tasinan via", len(plan))
print("yer bulunamayan", len(yoksa), yoksa)
