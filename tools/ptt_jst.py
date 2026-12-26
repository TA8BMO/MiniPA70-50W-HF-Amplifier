"""KULLANILMIYOR (1 Ara.): kullanici PTT jakinin karta lehimli kalmasini istedi; kart taslak 9a (SJ1-3523N) ile devam.
Kablolu JST denemesi yedekler/taslak9b_jst.kicad_pcb.

A4: J4 PTT jaki karta lehimli CUI SJ1-3523N yerine JST-XH 3 pin + kablolu panel jaki.

Kullanim: python -I ptt_jst.py <kart.kicad_pcb> <KiCad footprints klasoru>
Pin 1 = PTT_T (uc), 2 = PTT_R (halka), 3 = GND (govde). Pinler dikey sirada x 185,1; y 25,5 / 28,0 / 30,5 (-90 derece). Yatay dizilim (y 27-28) EQ_OUT (F) ya da
FC_A (B) yoluna degiyordu.
Eski In2 yollarinin uclari (180,7;23) ve (180,7;33) yeni pinlere baglanir. Dokumu doldurmaz:
ardindan isil_dolu.py calistirilir (Remove sonrasi ayni surecte ZONE_FILLER coker).
"""
import sys
import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
old = next(f for f in b.Footprints() if f.GetReference() == "J4")
path = old.GetPath()
nets = {p.GetNumber(): p.GetNet() for p in old.Pads() if p.GetNumber()}
b.Remove(old)

fp = pcbnew.FootprintLoad(sys.argv[2] + "/Connector_JST.pretty", "JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical")
fp.SetFPID(pcbnew.LIB_ID("Connector_JST", "JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical"))
fp.SetReference("J4")
fp.SetValue("PTT JST-XH 3p > panel 3.5mm jak (1 uc, 2 halka, 3 govde)")
fp.SetPath(path)
b.Add(fp)
fp.SetOrientationDegrees(-90)
fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(185.1), pcbnew.FromMM(25.5)))
for p in fp.Pads():
    p.SetNet(nets[p.GetNumber()])
    print(p.GetNumber(), p.GetNetname(), pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y))
cy = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
print("courtyard", pcbnew.ToMM(cy.GetLeft()), pcbnew.ToMM(cy.GetTop()), pcbnew.ToMM(cy.GetRight()), pcbnew.ToMM(cy.GetBottom()))

L = b.GetLayerID("In2.Cu")
def yol(net, pts):
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(x1), pcbnew.FromMM(y1)))
        t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(x2), pcbnew.FromMM(y2)))
        t.SetWidth(pcbnew.FromMM(0.3)); t.SetLayer(L); t.SetNet(nets[net]); b.Add(t)
yol("1", [(180.7, 23.0), (180.7, 25.5), (185.1, 25.5)])
yol("2", [(180.7, 33.0), (180.7, 28.0), (185.1, 28.0)])
pcbnew.SaveBoard(sys.argv[1], b)
print("kaydedildi")
