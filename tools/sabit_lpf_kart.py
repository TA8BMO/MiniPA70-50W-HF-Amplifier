"""Sabit LPF parcalarini karta yerlestirir (kart_guncelle.py ekledikten sonra). Kullanim: python -I sabit_lpf_kart.py <kart>
LF1 (102,5; 99,5), LF2 (119; 99,5) ust yuz; CF1..CF4 alt yuz, GND pedlerine via. Cakisan yabanci yollar ve LPF_OUT silinir.
"""
import math
import sys
import pcbnew
mm = pcbnew.FromMM
T = pcbnew.ToMM
V = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))  # noqa: E731
b = pcbnew.LoadBoard(sys.argv[1])
fp = {f.GetReference(): f for f in b.Footprints()}
CU = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]
for r, x, y in (("LF1", 102.0, 99.5), ("LF2", 118.4, 99.5)):
    f = fp[r]
    if f.IsFlipped():
        f.SetLayerAndFlip(pcbnew.F_Cu)
    f.SetOrientationDegrees(0)
    f.SetPosition(V(x, y))
# kondansatorler: (ref, x, y, ped1 yukari mi)
for r, x, y, yukari in (("CF1", 97.0, 103.0, True), ("CF2", 110.2, 96.0, False), ("CF3", 110.2, 103.0, True), ("CF4", 124.9, 96.0, False)):
    f = fp[r]
    if not f.IsFlipped():
        f.SetLayerAndFlip(pcbnew.B_Cu)
    f.SetPosition(V(x, y))
    f.SetOrientationDegrees(90)                       # alt yuz 90: ped 1 altta (+y)
    p1 = next(p for p in f.Pads() if p.GetNumber() == "1")
    if (p1.GetPosition().y > f.GetPosition().y) == yukari:
        f.SetOrientationDegrees(270)
yeni = []
for r in ("LF1", "LF2", "CF1", "CF2", "CF3", "CF4"):
    for p in fp[r].Pads():
        for L in CU:
            if p.IsOnLayer(L):
                yeni.append((L, p.GetEffectiveShape(L), p.GetNetname()))
sil, ag = [], {}
for t in b.GetTracks():
    n = t.GetNetname()
    if n in ("LPF_OUT", "LPF2_M", "LPF2_OUT") or (t.GetClass() == "PCB_VIA" and n == "GND" and any((t.GetPosition() - q.GetPosition()).EuclideanNorm() < mm(4) for r_ in ("CF1", "CF2", "CF3", "CF4") for q in fp[r_].Pads())):
        sil.append(t)
        continue
    lays = CU if t.GetClass() == "PCB_VIA" else [t.GetLayer()]
    for L in lays:
        if any(L2 == L and n2 != n and t.GetEffectiveShape(L).Collide(s2, mm(0.55)) for (L2, s2, n2) in yeni):
            sil.append(t)
            ag[n] = ag.get(n, 0) + 1
            break
for t in sil:
    b.Remove(t)
g = b.FindNet("GND")
for r in ("CF1", "CF2", "CF3", "CF4"):
    p2 = next(p for p in fp[r].Pads() if p.GetNumber() == "2")
    c = fp[r].GetPosition()
    dy = 1.3 if p2.GetPosition().y > c.y else -1.3
    for dx in (-0.75, 0.75):
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(V(T(p2.GetPosition().x) + dx, T(p2.GetPosition().y) + dy))
        v.SetWidth(mm(0.6)); v.SetDrill(mm(0.3)); v.SetNet(g); b.Add(v)
for r in ("LF1", "LF2", "CF1", "CF2", "CF3", "CF4"):
    print(r, [(p.GetNumber(), p.GetNetname(), round(T(p.GetPosition().x), 2), round(T(p.GetPosition().y), 2)) for p in fp[r].Pads()])
pcbnew.SaveBoard(sys.argv[1], b)
print("silinen", len(sil), "cakisan:", ag)
print("YENIDEN CIZILECEK:", ",".join(sorted(k for k in ag if k != "GND")))
