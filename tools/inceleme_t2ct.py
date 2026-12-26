"""B4/A11 (25 Ara. 2026): C46 (100n) ve C47 (1u) T2.2 (orta uc) pedinin hemen yanina, alt yuz; GND pedlerine via.
Kullanim: python -I inceleme_t2ct.py <kart.kicad_pcb>. Yolunu kestigi REF_2V5 silinir (el_yol ile yeniden).
"""
import sys
import pcbnew
mm = pcbnew.FromMM
T = pcbnew.ToMM
V = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))  # noqa: E731
b = pcbnew.LoadBoard(sys.argv[1])
fp = {f.GetReference(): f for f in b.Footprints()}
for ref, x, y in (("C46", 125.4, 67.8), ("C47", 127.6, 68.4)):
    f = fp[ref]
    f.SetOrientationDegrees(270)     # alt yuzde 270: ped 1 ustte (T2.2 tarafi)
    f.SetPosition(V(x, y))
    p1 = next(p for p in f.Pads() if p.GetNumber() == "1")
    p2 = next(p for p in f.Pads() if p.GetNumber() == "2")
    print(ref, "ped1", T(p1.GetPosition().x), T(p1.GetPosition().y), "ped2", T(p2.GetPosition().x), T(p2.GetPosition().y))
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(V(T(p2.GetPosition().x), T(p2.GetPosition().y) + 1.3))
    v.SetWidth(mm(0.6)); v.SetDrill(mm(0.3)); v.SetNet(b.FindNet("GND")); b.Add(v)
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(p2.GetPosition()); t.SetEnd(v.GetPosition()); t.SetWidth(mm(0.8)); t.SetLayer(pcbnew.B_Cu)
    t.SetNet(b.FindNet("GND")); b.Add(t)
# C46 ped 1 -> T2.2
p1 = next(p for p in fp["C46"].Pads() if p.GetNumber() == "1")
t2 = next(p for p in fp["T2"].Pads() if p.GetNumber() == "2")
t = pcbnew.PCB_TRACK(b)
t.SetStart(p1.GetPosition()); t.SetEnd(t2.GetPosition()); t.SetWidth(mm(1.2)); t.SetLayer(pcbnew.B_Cu)
t.SetNet(b.FindNet("T2_CT")); t.SetLocked(True); b.Add(t)
sil = [x for x in b.GetTracks() if x.GetNetname() == "REF_2V5" and x.GetClass() != "PCB_VIA"
       and min(T(x.GetStart().x), T(x.GetEnd().x)) < 129 and max(T(x.GetStart().y), T(x.GetEnd().y)) > 64
       and min(T(x.GetStart().y), T(x.GetEnd().y)) < 74 and max(T(x.GetStart().x), T(x.GetEnd().x)) > 121]
for x in sil:
    b.Remove(x)
print("REF_2V5 silinen", len(sil))
pcbnew.SaveBoard(sys.argv[1], b)
print("kaydedildi")
