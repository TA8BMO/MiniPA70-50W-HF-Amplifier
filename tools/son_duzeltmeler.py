"""Inceleme B9/B10 (25 Ara. 2026): J4 0,5 mm iceri + 0,6 mm yuvalar; her yuzde 3 fiducial.

Kullanim: python -I son_duzeltmeler.py <kart.kicad_pcb> <KiCad footprints klasoru>
- J4'un NPTH tutturma delikleri kart kenarina 0,2 mm kaliyordu: J4 x yonunde 0,5 mm iceri (yollar el_yol ile
  yeniden baglanir). Kaplamali yuvalar 0,4 -> 0,6 mm (minipa70.pretty ile ayni).
- Fiducial_1mm_Mask2mm: ust ve alt yuzde ucer tane, kartin uc kosesine yakin bos yerde (L seklinde, dizgi icin).
"""
import math
import sys

import pcbnew

mm = pcbnew.FromMM
T = pcbnew.ToMM
V = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))  # noqa: E731
b = pcbnew.LoadBoard(sys.argv[1])
KLIB = sys.argv[2]
fp = {f.GetReference(): f for f in b.Footprints()}

j4 = fp["J4"]
j4.Move(V(-0.5, 0))
for p in j4.Pads():
    d = p.GetDrillSize()
    if p.GetDrillShape() == pcbnew.PAD_DRILL_SHAPE_OBLONG:
        if abs(T(d.x) - 0.4) < 0.01 and abs(T(d.y) - 1.4) < 0.01:
            p.SetDrillSize(V(0.6, 1.5))
        elif abs(T(d.x) - 1.4) < 0.01 and abs(T(d.y) - 0.4) < 0.01:
            p.SetDrillSize(V(1.5, 0.6))
print("J4", T(j4.GetPosition().x), T(j4.GetPosition().y), [(p.GetNumber(), T(p.GetDrillSize().x), T(p.GetDrillSize().y)) for p in j4.Pads()])


def bos(f):
    f.BuildCourtyardCaches()
    lay = pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd
    cy = f.GetCourtyard(lay).BBox()
    cy.Inflate(mm(0.5))
    k = b.GetBoardEdgesBoundingBox()
    k.Inflate(-mm(1.0))
    if not (k.Contains(cy.GetOrigin()) and k.Contains(cy.GetEnd())):
        return False
    cu = pcbnew.B_Cu if f.IsFlipped() else pcbnew.F_Cu
    for g in b.Footprints():
        if g.GetReference() == f.GetReference():
            continue
        if g.IsFlipped() == f.IsFlipped() and g.GetCourtyard(lay).BBox().Intersects(cy):
            return False
        for p in g.Pads():
            if p.IsOnLayer(cu) and p.GetBoundingBox().Intersects(cy):
                return False
    for t in b.GetTracks():
        if (t.GetClass() == "PCB_VIA" or t.GetLayer() == cu) and t.GetBoundingBox().Intersects(cy):
            return False
    for d in b.GetDrawings():
        if d.GetLayer() in (cu, pcbnew.F_SilkS if cu == pcbnew.F_Cu else pcbnew.B_SilkS) and d.GetBoundingBox().Intersects(cy):
            return False
    return True


no = 1
for alt in (False, True):
    for kx, ky in ((3.0, 3.0), (186.0, 3.0), (3.0, 111.0)):
        f = pcbnew.FootprintLoad(f"{KLIB}/Fiducial.pretty", "Fiducial_1mm_Mask2mm")
        f.SetReference(f"FID{no}")
        f.SetValue("Fiducial")
        b.Add(f)
        if alt:
            f.SetLayerAndFlip(pcbnew.B_Cu)
        yer = None
        for r in [x * 0.5 for x in range(0, 50)]:
            for k in range(max(1, int(2 * math.pi * r / 0.5))):
                a = k * 0.5 / r if r else 0
                f.SetPosition(V(kx + r * math.cos(a), ky + r * math.sin(a)))
                if bos(f):
                    yer = (round(kx + r * math.cos(a), 2), round(ky + r * math.sin(a), 2))
                    break
            if yer:
                break
        if yer is None:
            b.Remove(f)
            print("FID", no, "yer yok", kx, ky, "alt" if alt else "ust")
        else:
            print("FID", no, "alt" if alt else "ust", yer)
        no += 1
pcbnew.SaveBoard(sys.argv[1], b)
print("kaydedildi")
