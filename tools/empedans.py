"""RF siniflarindaki yollarin mikroserit empedansi ve toprağa sont kapasitesi [H].
Hammerstad-Jensen (t=0.035 ihmal edilmedi: etkin genislik duzeltmesi), h=0.2104 mm, er=4.4 (stackup kabulu [V])."""
import sys, json, math, collections, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
pro = json.load(open(sys.argv[2], encoding="utf-8"))
pat = pro["net_settings"].get("netclass_patterns", [])
cls = {p["pattern"]: p["netclass"] for p in pat}
H, ER, T = 0.2104, 4.4, 0.035
def z0(w):
    # kalinlik duzeltmesi
    w = w + T / math.pi * (1 + math.log(2 * H / T))
    u = w / H
    ee = (ER + 1) / 2 + (ER - 1) / 2 * (1 + 12 / u) ** -0.5
    z = 120 * math.pi / (math.sqrt(ee) * (u + 1.393 + 0.667 * math.log(u + 1.444)))
    return z, ee
def cpm(w):  # pF/mm
    z, ee = z0(w); return math.sqrt(ee) / (299.792458 * z) * 1000
hedef = {"RF_GUC", "RF_GIRIS", "DRAIN"}
veri = collections.defaultdict(lambda: collections.defaultdict(float))
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA": continue
    n = t.GetNetname(); c = cls.get(n)
    if c not in hedef: continue
    veri[(c, n)][(t.GetLayerName(), round(pcbnew.ToMM(t.GetWidth()), 2))] += pcbnew.ToMM(t.GetLength())
for w in (0.37, 0.4, 0.5, 0.75, 1.0, 2.5, 3.0):
    z, ee = z0(w); print(f"w {w} mm: Z0 {z:.1f} ohm, eeff {ee:.2f}, C {cpm(w)*1000:.0f} fF/mm")
print()
for (c, n), d in sorted(veri.items()):
    tot = sum(d.values()); cpf = 0; parts = []
    for (ly, w), L in sorted(d.items()):
        if ly in ("F.Cu", "B.Cu"): cpf += cpm(w) * L
        parts.append(f"{ly}:{w}x{L:.1f}")
    print(f"{c:8s} {n:12s} {tot:6.1f} mm  ~{cpf:4.1f} pF (dis katman)  " + " ".join(parts))
