"""DRC json'daki track_dangling ogelerini (kilitsiz yol/via) uuid ile siler. Kullanim: python sarkan_sil.py kart drc.json"""
import json
import sys
import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
d = json.load(open(sys.argv[2], encoding="utf-8"))
ids = {it["uuid"] for v in d.get("violations", []) if v["type"] in ("track_dangling", "via_dangling")
       for it in v["items"]}
sil = [t for t in b.GetTracks() if t.m_Uuid.AsString() in ids and not t.IsLocked()]
if len(sys.argv) > 3:                     # yalniz k'inci oge (sirali uuid)
    sil.sort(key=lambda t: t.m_Uuid.AsString())
    k = int(sys.argv[3])
    sil = sil[k:k + 1]
if "--zincir" in sys.argv and sil:
    # zincir: silinen parcanin serbest kalan ucuna yalniz bu zincirin parcasi bagliysa onu da sil (kavsak/ped/via'da dur)
    nc = sil[0].GetNetCode()
    trk = [t for t in b.GetTracks() if t.GetNetCode() == nc and t.Type() != pcbnew.PCB_VIA_T and not t.IsLocked()]
    sabit = [(p.GetPosition(), p) for p in b.GetPads() if p.GetNetCode() == nc]
    vias = [t.GetPosition() for t in b.GetTracks() if t.GetNetCode() == nc and t.Type() == pcbnew.PCB_VIA_T]

    def key(p):
        return (p.x // 1000, p.y // 1000)          # 1 um

    zincir, uc = list(sil), [sil[0].GetStart(), sil[0].GetEnd()]
    kalan = [t for t in trk if t not in zincir]
    for _ in range(200):
        ilerledi = False
        for u in list(uc):
            if any(key(v) == key(u) for v in vias) or any(p.HitTest(u) for _, p in sabit):
                continue
            komsu = [t for t in kalan if key(t.GetStart()) == key(u) or key(t.GetEnd()) == key(u)]
            if len(komsu) != 1:
                continue
            t = komsu[0]
            zincir.append(t)
            kalan.remove(t)
            uc.remove(u)
            uc.append(t.GetEnd() if key(t.GetStart()) == key(u) else t.GetStart())
            ilerledi = True
        if not ilerledi:
            break
    sil = zincir
for t in sil:
    b.Remove(t)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[1], b)
print(f"sarkan: {len(ids)} bildirildi, {len(sil)} silindi (kilitliler korundu)")
