"""A9 (25 Ara. 2026): direnc.net DSTK22917 "BNC Disi Sag Acili PCB Panel Tipi Konnektor" footprint'i.

Kullanim: python -I make_fp_bnc.py <minipa70.pretty>
Olculer saticinin teknik cizimindeki degerlerden (kullanici ekran goruntusu, 25 Ara.):
- 5 x O1,4 delik: merkez (sinyal) 8 x 8 mm karenin ortasinda, 4 kose GND.
- Govde 10 mm (eksen boyunca) x 12,1 mm; merkez pin govdenin ortasinda (arka yuzden 5 mm).
- Govde onunde 3,4 mm flans (panel dayanagi), sonra M12x0,75 disli bolum 8,7 mm, BNC agzi 11,9 mm; toplam 34 mm.
- Eksen yuksekligi ~6,05 mm (12,1 / 2) [V: cizimden]. Pul ve somun urune dahil degil.
Footprint yonu: BNC agzi +x (kart kenarina dogru). Orijin = merkez pin. Onerilen kart kenari x = +7 mm
(kose pedleri kenara 1,8 mm; flans kenardan 1,4 mm tasar, panel ic yuzu kenardan 1,4 mm disarida).
"""
import sys

import pcbnew

mm = pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))  # noqa: E731
lib = sys.argv[1]
f = pcbnew.FOOTPRINT(None)
f.SetFPID(pcbnew.LIB_ID("minipa70", "BNC_DSTK22917_Dik"))
f.SetAttributes(pcbnew.FP_THROUGH_HOLE)
f.SetLibDescription("BNC disi, sag acili PCB panel tipi, direnc.net DSTK22917 (cizim: 5x O1.4, 8x8 mm kare, govde 10x12.1, M12x0.75)")
f.SetKeywords("BNC coax right angle panel")
f.Reference().SetPosition(V(0, -7.6))
f.Reference().SetLayer(pcbnew.F_SilkS)
f.Value().SetPosition(V(12, 0))
f.Value().SetLayer(pcbnew.F_Fab)


def ped(no, x, y):
    p = pcbnew.PAD(f)
    p.SetNumber(no)
    p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
    p.SetShape(pcbnew.PAD_SHAPE_CIRCLE if no == "2" else pcbnew.PAD_SHAPE_ROUNDRECT)
    if no == "1":
        p.SetRoundRectRadiusRatio(0.25)
    p.SetSize(V(2.4, 2.4))
    p.SetDrillSize(V(1.4, 1.4))
    p.SetLayerSet(pcbnew.PAD.PTHMask())
    p.SetPosition(V(x, y))
    f.Add(p)


ped("1", 0, 0)
for x in (-4, 4):
    for y in (-4, 4):
        ped("2", x, y)


def cizgi(lay, pts, w=0.12, kapali=True):
    seq = pts + ([pts[0]] if kapali else [])
    for (x1, y1), (x2, y2) in zip(seq, seq[1:]):
        s = pcbnew.PCB_SHAPE(f)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(V(x1, y1))
        s.SetEnd(V(x2, y2))
        s.SetLayer(lay)
        s.SetWidth(mm(w))
        f.Add(s)


h = 12.1 / 2
cizgi(pcbnew.F_SilkS, [(-5.5, -h - 0.12), (5.5, -h - 0.12), (5.5, h + 0.12), (-5.5, h + 0.12)])   # kose pedleri x +-5,2'ye uzaniyor
cizgi(pcbnew.F_CrtYd, [(-5.8, -h - 0.4), (7.0, -h - 0.4), (7.0, h + 0.4), (-5.8, h + 0.4)], 0.05)
cizgi(pcbnew.F_Fab, [(-5, -h), (5, -h), (5, h), (-5, h)], 0.1)                     # govde
cizgi(pcbnew.F_Fab, [(5, -h), (8.4, -h), (8.4, h), (5, h)], 0.1)                  # flans
cizgi(pcbnew.F_Fab, [(8.4, -6), (17.1, -6), (17.1, 6), (8.4, 6)], 0.1)            # M12x0,75 dis
cizgi(pcbnew.F_Fab, [(17.1, -4.8), (29, -4.8), (29, 4.8), (17.1, 4.8)], 0.1)       # BNC agzi O9,6
cizgi(pcbnew.Dwgs_User, [(7.0, -8), (7.0, 8)], 0.1, kapali=False)                 # onerilen kart kenari
t = pcbnew.PCB_TEXT(f)
t.SetText("kart kenari / panel ic yuzu +1,4 mm")
t.SetPosition(V(7.3, -9))
t.SetLayer(pcbnew.Dwgs_User)
t.SetTextSize(V(0.8, 0.8))
f.Add(t)
pcbnew.FootprintSave(lib, f)
print("yazildi BNC_DSTK22917_Dik")
