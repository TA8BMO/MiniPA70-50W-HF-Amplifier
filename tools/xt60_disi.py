"""J3'u erkek XT60PW-M yerine DISI XT60PW-F yapar (1 Ara. kullanici karari).

Kullanim: python -I xt60_disi.py <kart.kicad_pcb> <minipa70.pretty>
Disi footprint erkegin aynasi: ayni deliklere (y 42,4 ve 49,6; tutturma tirnaklari 39,25 / 52,75) oturur,
ama '+' USTTEKI delige (y 42,4) gelir. Bu yuzden:
- VIN_RAW ust delik (ped 1), GND alt delik (ped 2).
- Eski VIN_RAW yolu (alt delik -> F1) silinir; yeni yol el_yol.py ile cizilir (VIN_RAW:3.0 F,B).
Dokumu doldurmaz (Remove sonrasi ayni surecte ZONE_FILLER coker): ardindan isil_dolu.py.
"""
import sys
import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
old = next(f for f in b.Footprints() if f.GetReference() == "J3")
path = old.GetPath()
nets = {p.GetNumber(): p.GetNet() for p in old.Pads() if p.GetNumber()}
b.Remove(old)

fp = pcbnew.FootprintLoad(sys.argv[2], "XT60PW-F_Giris")
fp.SetFPID(pcbnew.LIB_ID("minipa70", "XT60PW-F_Giris"))
fp.SetReference("J3")
fp.SetValue("13.8V IN XT60PW-F (PCB 90 derece, disi)")
fp.SetPath(path)
b.Add(fp)
fp.SetOrientationDegrees(-90)
fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(172.65), pcbnew.FromMM(49.6)))
for p in fp.Pads():
    if p.GetNumber():
        p.SetNet(nets[p.GetNumber()])
    print(p.GetNumber() or "-", p.GetNetname(), pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y))

# eski VIN_RAW yolu: alt delik (172,65; 49,6) -> (172,65; 57,85) -> F1 (178,2; 63,4)
eski = [((172.65, 49.6), (172.65, 57.85)), ((172.65, 57.85), (178.2, 63.4))]
sil = []
for t in b.GetTracks():
    if t.GetNetname() != "VIN_RAW" or t.GetClass() == "PCB_VIA":
        continue
    s = (round(pcbnew.ToMM(t.GetStart().x), 2), round(pcbnew.ToMM(t.GetStart().y), 2))
    e = (round(pcbnew.ToMM(t.GetEnd().x), 2), round(pcbnew.ToMM(t.GetEnd().y), 2))
    if (s, e) in eski or (e, s) in eski:
        sil.append(t)
for t in sil:
    b.Remove(t)
print("silinen VIN_RAW yolu", len(sil))
pcbnew.SaveBoard(sys.argv[1], b)
print("kaydedildi")
