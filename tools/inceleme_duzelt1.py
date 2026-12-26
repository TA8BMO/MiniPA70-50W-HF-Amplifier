"""Inceleme sonrasi DRC duzeltmeleri, tur 1 (25 Ara. 2026). Kullanim: python -I inceleme_duzelt1.py <kart>
C49 yonu, C46/C47 yeri, R8 (K6 bobin pini altindan) tasima, B.Cu TA8BMO yazisinin F6_OUT bandindan kaldirilmasi,
J4/LPF_OUT/C46 ile cakisan sinyallerin (FC_A, FC_S, K2_LO, DIV4, PTT_T, PTT_R, LED_A) silinmesi (el_yol ile yeniden).
"""
import math
import sys
import pcbnew
mm = pcbnew.FromMM
T = pcbnew.ToMM
V = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))  # noqa: E731
b = pcbnew.LoadBoard(sys.argv[1])
fp = {f.GetReference(): f for f in b.Footprints()}
GND, T2CT, AMP = b.FindNet("GND"), b.FindNet("T2_CT"), b.FindNet("AMP_OUT")


def pad(ref, no):
    return next(p for p in fp[ref].Pads() if p.GetNumber() == no)


def yol(net, a, c, w, lay=pcbnew.B_Cu):
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(a); t.SetEnd(c); t.SetWidth(mm(w)); t.SetLayer(lay); t.SetNet(net); t.SetLocked(True); b.Add(t)


def via(x, y):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(V(x, y)); v.SetWidth(mm(0.6)); v.SetDrill(mm(0.3)); v.SetNet(GND); b.Add(v)
    return v


sil = []
# C46/C47 ve C49 eski yollari/via'lari
bolge = lambda x, y, x0, y0, x1, y1: x0 <= x <= x1 and y0 <= y <= y1  # noqa: E731
for t in b.GetTracks():
    s, e = t.GetStart(), t.GetEnd()
    sx, sy, ex, ey = T(s.x), T(s.y), T(e.x), T(e.y)
    n = t.GetNetname()
    if n == "AMP_OUT" and t.GetClass() != "PCB_VIA" and t.GetLayer() == pcbnew.B_Cu:
        sil.append(t)
    elif n in ("T2_CT", "GND") and (bolge(sx, sy, 123.5, 65.5, 128.6, 72.5) or bolge(ex, ey, 123.5, 65.5, 128.6, 72.5)) \
            and not (n == "T2_CT" and t.GetWidth() >= mm(2.4)):
        sil.append(t)
    elif n in ("FC_A", "FC_S", "K2_LO", "DIV4", "PTT_T", "PTT_R", "LED_A"):
        sil.append(t)
    elif t.GetClass() == "PCB_VIA" and n == "GND" and abs(sx - 77.5) < 0.05 and abs(sy - 2.5) < 0.05:
        sil.append(t)
for t in sil:
    b.Remove(t)
print("silinen", len(sil))

c49 = fp["C49"]
c49.SetOrientationDegrees(270)
p1 = pad("C49", "1")
if T(p1.GetPosition().y) > T(pad("C49", "2").GetPosition().y):
    c49.SetOrientationDegrees(90)
p1 = pad("C49", "1")
print("C49 ped1", T(p1.GetPosition().x), T(p1.GetPosition().y), "ped2", T(pad("C49", "2").GetPosition().y))
yol(AMP, p1.GetPosition(), pad("T2", "4").GetPosition(), 1.0)

t22 = pad("T2", "2").GetPosition()
for ref, x, y in (("C46", 125.0, 68.7), ("C47", 127.45, 69.1)):
    f = fp[ref]
    f.SetOrientationDegrees(270)
    f.SetPosition(V(x, y))
    q1, q2 = pad(ref, "1"), pad(ref, "2")
    if q1.GetPosition().y > q2.GetPosition().y:
        f.SetOrientationDegrees(90)
        q1, q2 = pad(ref, "1"), pad(ref, "2")
    yol(T2CT, q1.GetPosition(), t22, 1.2)
    v = via(T(q2.GetPosition().x), T(q2.GetPosition().y) + 1.35)
    yol(GND, q2.GetPosition(), v.GetPosition(), 0.8)
    print(ref, "ped1", T(q1.GetPosition().x), T(q1.GetPosition().y))

# R8: K6 pin 16'nin altindan bos yere
r8 = fp["R8"]
r8.Move(V(0, -3.2))
print("R8 ->", T(r8.GetPosition().x), T(r8.GetPosition().y))

# B.Cu TA8BMO (89.5; 17.8) F6_OUT bandinda: kaldir
for d in list(b.GetDrawings()):
    if isinstance(d, pcbnew.PCB_TEXT) and d.GetText() == "TA8BMO" and d.GetLayer() == pcbnew.B_Cu \
            and abs(T(d.GetPosition().x) - 89.5) < 0.1 and abs(T(d.GetPosition().y) - 17.8) < 0.1:
        b.Remove(d)
        print("TA8BMO B.Cu (89.5;17.8) kaldirildi")
pcbnew.SaveBoard(sys.argv[1], b)
print("kaydedildi")
