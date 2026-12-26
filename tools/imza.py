"""Karta TA8BMO imzasi (kullanici istegi, 1 Ara.): serigrafi (ust/alt) ve bakir (F.Cu/B.Cu, silinemez).

Kullanim: python -I imza.py <kart.kicad_pcb>   (ardindan isil_dolu.py ile dokum yeniden doldurulur)
Yerler bos alan taramasiyla secildi (ped, yol, via, courtyard ve serigrafiden uzak; bakir yazilar LPF
bolgesinin x 1-81 / y 0,5-85 disinda). Bakir yazilar agsiz; dokum etraflarinda bosluk birakir.
Alt yuz yazilari aynalanir (alttan bakinca okunur). Tekrar calistirilirsa eski imzalar silinip yeniden eklenir.
"""
import sys
import pcbnew

IMZA = "TA8BMO"
YER = [  # (katman, x, y, yazi yuksekligi mm, kalinlik mm)
    ("F.SilkS", 38.5, 86.2, 2.5, 0.3), ("F.SilkS", 134.4, 110.2, 2.5, 0.3), ("F.SilkS", 160.4, 110.2, 2.5, 0.3),
    ("B.SilkS", 137.4, 5.2, 2.5, 0.3), ("B.SilkS", 37.5, 14.2, 2.5, 0.3), ("B.SilkS", 41.0, 50.8, 2.5, 0.3),
    ("B.SilkS", 41.0, 67.8, 2.5, 0.3),
    ("F.Cu", 95.5, 4.8, 1.8, 0.3), ("F.Cu", 132.4, 104.8, 1.8, 0.3),
    ("B.Cu", 38.5, 93.8, 1.8, 0.3), ("B.Cu", 152.4, 99.8, 1.8, 0.3),  # (89.5;17.8) 25 Ara. kaldirildi: F6_OUT bandi
]

b = pcbnew.LoadBoard(sys.argv[1])
for d in list(b.GetDrawings()):
    if isinstance(d, pcbnew.PCB_TEXT) and d.GetText() == IMZA:
        b.Remove(d)
for lay, x, y, h, w in YER:
    t = pcbnew.PCB_TEXT(b)
    t.SetText(IMZA)
    L = b.GetLayerID(lay)
    t.SetLayer(L)
    t.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
    t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(h), pcbnew.FromMM(h)))
    t.SetTextThickness(pcbnew.FromMM(w))
    t.SetMirrored(lay.startswith("B."))
    t.SetLocked(True)
    b.Add(t)
    print("imza", lay, x, y)
pcbnew.SaveBoard(sys.argv[1], b)
print("kaydedildi")
