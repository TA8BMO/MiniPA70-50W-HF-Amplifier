"""LPF bolgesini yeniden yerlestirir ve LPF dugum yollarini cizer (inceleme B1, B2, A5; 25 Ara. 2026).

Kullanim: python -I lpf_yeniden.py <kart.kicad_pcb>   (yaninda ayni adli .kicad_pro olmali)
Ardindan: isil_dolu.py (dokum), sonra el_yol.py ile AMP_OUT, LPF_OUT, LAD_A* (F), LAD_B* (B), KB*_LO, VBAT
ve bu betigin sildigi yabanci aglar (cikti sonundaki liste).

Duzen (her filtre satiri Y):
- Roleler K5..K8 270 derece: NO pinleri (8, 9) LPF'e bakar (x 83,1). Pin 8 = F_IN, pin 9 = F_OUT, pin 9 satiri
  filtrenin cikis bandi (Y + 8,5) ile ayni yukseklikte.
- Toroidler 180 derece: L*01 (x 68) pin 1 sagda (roleye yakin). Satirlar 1,7 mm yukari (Y = 8,3 ... 76,3).
- Butun filtre B.Cu'da tek cizgi (y = Y): IN | L01 ve notch C*11 | A | L02 ve C*12 | B | L03 ve C*13 | OUT.
  Notch kondansatorleri kendi toroidinin altinda, iki pedinin arasinda. Sont ciftleri dugumun iki yaninda (Y -/+ 2,9),
  her birinin GND pedinde 2 via.
- F_IN ust yuzde (roleden L01.1'e ~10 mm). F_OUT alt yuzde, satirin 8,5 mm altindaki bantta, sol uctan (x 2)
  roleye. IN ust, OUT alt: In1 GND duzlemi ikisini ayirir. F1'in alt bandi dar: y 83,6.
- F6 (12/10 m) K8'in NC kutbunda (pin 6 / 11): F6_IN ust yuzde rolenin ustunden dolasir, F6_OUT alt yuzde
  K8 pin 11'den rolenin altindan (pin 6 ile 4 arasi, x 90,75) F6 bandina cikar.
"""
import math
import sys

import pcbnew

mm = pcbnew.FromMM
T = pcbnew.ToMM
V = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))  # noqa: E731

b = pcbnew.LoadBoard(sys.argv[1])
fp = {f.GetReference(): f for f in b.Footprints()}
F, B = pcbnew.F_Cu, pcbnew.B_Cu
W = 1.0                      # RF_GUC yol genisligi
SATIR = {"1": 76.3, "2": 59.3, "3": 42.3, "4": 25.3, "6": 8.3}
BANT = {"1": 83.6, "2": 67.8, "3": 50.8, "4": 33.8, "6": 16.8}
ROLE = {"K5": 83.6 - 7.62, "K6": 67.8 - 7.62, "K7": 50.8 - 7.62, "K8": 33.8 - 7.62}   # pin 8 satiri
LPF_AG = [f"F{n}_{s}" for n in SATIR for s in ("IN", "A", "B", "OUT")]
SIL_AG = set(LPF_AG) | {"LAD_A1", "LAD_A2", "LAD_A3", "LAD_B1", "LAD_B2", "LAD_B3", "AMP_OUT", "LPF_OUT",
                        "KB1_LO", "KB2_LO", "KB3_LO", "KB4_LO"}

# --- 1. eski yollar
eski_pin16 = [(T(p.GetPosition().x), T(p.GetPosition().y)) for r in ROLE for p in fp[r].Pads() if p.GetNumber() == "16"]
sil = []
for t in b.GetTracks():
    n = t.GetNetname()
    if n in SIL_AG:
        sil.append(t)
    elif n == "VBAT" and t.GetClass() != "PCB_VIA":
        for e in (t.GetStart(), t.GetEnd()):
            if any(math.hypot(T(e.x) - x, T(e.y) - y) < 0.3 for x, y in eski_pin16):
                sil.append(t)
                break
for t in sil:
    b.Remove(t)
print("silinen eski yol/via", len(sil))

# --- 2. yerlesim
for r, y8 in ROLE.items():
    f = fp[r]
    f.SetOrientationDegrees(270)
    f.SetPosition(V(83.10 + 17.78, y8))
for n, Y in SATIR.items():
    for i, x in (("01", 68.0), ("02", 41.0), ("03", 14.0)):
        f = fp[f"L{n}{i}"]
        f.SetOrientationDegrees(180)
        f.SetPosition(V(x, Y))
    for i, x in (("11", 68.0), ("12", 41.0), ("13", 14.0)):
        f = fp[f"C{n}{i}"]
        f.SetOrientationDegrees(180)          # alt yuzde: ped 1 sagda (roleye dogru)
        f.SetPosition(V(x, Y))
    for (ust, alt), x in ((("01", "02"), 76.6), (("03", "04"), 54.5), (("05", "06"), 27.5), (("07", "08"), 5.4)):
        f = fp[f"C{n}{ust}"]
        f.SetOrientationDegrees(90)           # ped 1 altta (dugum cizgisine)
        f.SetPosition(V(x, Y - 2.9))
        f = fp[f"C{n}{alt}"]
        f.SetOrientationDegrees(270)          # ped 1 ustte
        f.SetPosition(V(x, Y + 2.9))

# --- 3. yollar
yeni = []


def net(ad):
    return b.FindNet(ad)


def yol(ad, pts, lay, w=W):
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(V(x1, y1))
        t.SetEnd(V(x2, y2))
        t.SetWidth(mm(w))
        t.SetLayer(lay)
        t.SetNet(net(ad))
        t.SetLocked(True)
        b.Add(t)
        yeni.append(t)


def via(ad, x, y):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(V(x, y))
    v.SetWidth(mm(0.6))
    v.SetDrill(mm(0.3))
    v.SetNet(net(ad))
    b.Add(v)
    yeni.append(v)


def pad(ref, no):
    p = next(p for p in fp[ref].Pads() if p.GetNumber() == no)
    return (T(p.GetPosition().x), T(p.GetPosition().y))


for n, Y in SATIR.items():
    c = lambda i, k: pad(f"C{n}{i}", k)  # noqa: E731
    # dugumler (B.Cu, y = Y)
    yol(f"F{n}_IN", [c("11", "1"), (76.6, Y)], B)
    yol(f"F{n}_IN", [(76.6, Y), c("01", "1")], B)
    yol(f"F{n}_IN", [(76.6, Y), c("02", "1")], B)
    yol(f"F{n}_A", [c("12", "1"), c("11", "2")], B)
    yol(f"F{n}_A", [(54.5, Y), c("03", "1")], B)
    yol(f"F{n}_A", [(54.5, Y), c("04", "1")], B)
    yol(f"F{n}_B", [c("13", "1"), c("12", "2")], B)
    yol(f"F{n}_B", [(27.5, Y), c("05", "1")], B)
    yol(f"F{n}_B", [(27.5, Y), c("06", "1")], B)
    yol(f"F{n}_OUT", [(2.0, Y), c("13", "2")], B)
    yol(f"F{n}_OUT", [(5.4, Y), c("07", "1")], B)
    yol(f"F{n}_OUT", [(5.4, Y), c("08", "1")], B)
    # sont kondansatorlerinin GND pedine 2'ser via (pedin disina)
    for i in ("01", "03", "05", "07"):
        gx, gy = c(i, "2")
        for dx in (-0.75, 0.75):
            via("GND", gx + dx, gy - 1.05)
    for i in ("02", "04", "06", "08"):
        gx, gy = c(i, "2")
        for dx in (-0.75, 0.75):
            via("GND", gx + dx, gy + 1.05)

# F_IN (F.Cu) ve F_OUT (B.Cu bant)
for n, k in (("1", "K5"), ("2", "K6"), ("3", "K7"), ("4", "K8")):
    Y, Yb = SATIR[n], BANT[n]
    yol(f"F{n}_IN", [pad(k, "8"), pad(f"L{n}01", "1")], F)
    yol(f"F{n}_OUT", [(2.0, Y), (2.0, Yb), pad(k, "9")], B)
Y6, Yb6 = SATIR["6"], BANT["6"]
p6, p11 = pad("K8", "6"), pad("K8", "11")
yol("F6_IN", [p6, (p6[0], 22.0), (81.5, 15.3), (81.5, 10.0), (79.8, Y6), pad("L601", "1")], F)
yol("F6_OUT", [(2.0, Y6), (2.0, Yb6), (86.0, Yb6), (90.75, 21.55), (90.75, 31.25), p11], B)

# --- 4. yeni bakirla cakisan yabanci yol/via'lari sil (yeniden cizilecek)
yeni_sekil = []
for o in yeni:
    lays = [F, pcbnew.In1_Cu, pcbnew.In2_Cu, B] if o.GetClass() == "PCB_VIA" else [o.GetLayer()]
    for L in lays:
        yeni_sekil.append((L, o.GetEffectiveShape(L), o.GetNetname()))
for r in list(ROLE) + [f"L{n}{i}" for n in SATIR for i in ("01", "02", "03")] + \
        [f"C{n}{i}" for n in SATIR for i in ("01", "02", "03", "04", "05", "06", "07", "08", "11", "12", "13")]:
    for p in fp[r].Pads():
        for L in (F, pcbnew.In1_Cu, pcbnew.In2_Cu, B):
            if p.IsOnLayer(L):
                yeni_sekil.append((L, p.GetEffectiveShape(L), p.GetNetname()))
silinen_ag = {}
kaldir = []
for t in b.GetTracks():
    if t in yeni or t.GetNetname() in SIL_AG:
        continue
    is_via = t.GetClass() == "PCB_VIA"
    lays = [F, pcbnew.In1_Cu, pcbnew.In2_Cu, B] if is_via else [t.GetLayer()]
    hit = False
    for L in lays:
        sh = t.GetEffectiveShape(L)
        for (L2, s2, n2) in yeni_sekil:
            if L2 == L and n2 != t.GetNetname() and sh.Collide(s2, mm(0.55)):
                hit = True
                break
        if hit:
            break
    if hit:
        kaldir.append(t)
for t in kaldir:
    silinen_ag[t.GetNetname()] = silinen_ag.get(t.GetNetname(), 0) + 1
    b.Remove(t)
print("cakisan yabanci oge silindi:", sum(silinen_ag.values()), dict(sorted(silinen_ag.items())))
pcbnew.SaveBoard(sys.argv[1], b)
print("YENIDEN CIZILECEK:", ",".join(sorted(k for k in silinen_ag if k != "GND")))
print("kaydedildi")
