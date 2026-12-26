"""DRC json'dan: sarkan yollari (kilitli de) ve korunan aglar disindaki clearance yollarini siler.
Kullanim: python drc_temizle.py kart drc.json KORUNAN1,KORUNAN2"""
import json, sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); d = json.load(open(sys.argv[2], encoding="utf-8"))
kor = set(sys.argv[3].split(",")) if len(sys.argv) > 3 else set()
ids = set()
for v in d["violations"]:
    if v["type"] in ("track_dangling", "via_dangling"):
        ids |= {it["uuid"] for it in v["items"]}
    elif v["type"] in ("clearance", "shorting_items"):
        for it in v["items"]:
            ids.add(it["uuid"])
sil = [t for t in b.GetTracks() if t.m_Uuid.AsString() in ids and t.GetNetname() not in kor]
for t in sil:
    print("sil", t.GetNetname(), b.GetLayerName(t.GetLayer()))
    b.Remove(t)
pcbnew.SaveBoard(sys.argv[1], b)
print("silinen", len(sil))
