"""MiniPA70 Rev2: yollu kartin ayrintili kontrolu (DRC'nin bakmadigi tasarim kurallari).

Kullanim (KiCad'in Python'u):  python.exe kontrol.py <kart.kicad_pcb>
Yalniz okur; karti degistirmez.

Bakilanlar:
1. Guc ve RF siniflarinin yollari ic katmana inmis mi (In1 GND duzlemi, In2 ince bakir [V]).
2. Sinif genisliginin altina dusen yol parcalari (Freerouting ped girisinde inceltir).
3. 6,4 A yolunun uzunlugu ve direnci [H] (1 oz = 35 um dis katman varsayimi [V]).
4. Via sayisi ve boyutlari.
5. Kopuk GND dokum parcalari: icinde via ya da THT GND pedi olmayan F/B/In2 parcalarindaki GND pedleri
   (bunlar gercekten topraksiz kalir).
"""
import collections
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
T = pcbnew.ToMM
CLS = {"DRAIN": 2.5, "RF_GUC": 1.0, "GUC": 2.5, "VBAT": 0.8, "RF_GIRIS": 0.8, "BESLEME": 0.6, "Default": 0.3}
DIS = {"DRAIN", "RF_GUC", "GUC", "VBAT", "RF_GIRIS"}
RHO = 1.72e-8
CU = 35e-6


def cls(net):
    try:
        c = net.GetNetClassName()
    except Exception:
        c = net.GetNetClass().GetName()
    c = c.split(",")[0]
    return c if c in CLS else "Default"


tracks = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T]
vias = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
print(f"yol parcasi {len(tracks)}, via {len(vias)}")
print("katman:", dict(collections.Counter(b.GetLayerName(t.GetLayer()) for t in tracks)))

print("\n1) Guc/RF siniflari ic katmanda:")
ic = collections.Counter()
for t in tracks:
    if t.GetLayer() in (pcbnew.In1_Cu, pcbnew.In2_Cu) and cls(t.GetNet()) in DIS:
        ic[(t.GetNetname(), b.GetLayerName(t.GetLayer()))] += 1
print("   yok" if not ic else "\n".join(f"   {n} {L}: {k} parca" for (n, L), k in ic.items()))
in1 = [t for t in tracks if t.GetLayer() == pcbnew.In1_Cu]
print(f"   In1 (GND duzlemi) uzerinde yol: {len(in1)}")

print("\n2) Sinif genisliginin altindaki parcalar (ag: adet, en ince, toplam boy):")
dar = collections.defaultdict(list)
for t in tracks:
    c = cls(t.GetNet())
    w = T(t.GetWidth())
    if c != "Default" and w < CLS[c] - 0.01:
        dar[(t.GetNetname(), c)].append((w, T(t.GetLength())))
for (n, c), v in sorted(dar.items(), key=lambda kv: -sum(x[1] for x in kv[1])):
    print(f"   {n} [{c} {CLS[c]}]: {len(v)} parca, en ince {min(x[0] for x in v):.2f} mm, "
          f"toplam {sum(x[1] for x in v):.1f} mm")

print("\n3) 6,4 A yolu [H] (dis katman 35 um [V]):")
top_R = 0.0
for n in ("VIN_RAW", "VBAT", "VDRAIN", "T2_CT", "DA", "DB"):
    ts = [t for t in tracks if t.GetNetname() == n and T(t.GetWidth()) >= 1.5]
    L = sum(T(t.GetLength()) for t in ts)
    R = sum(RHO * T(t.GetLength()) * 1e-3 / (T(t.GetWidth()) * 1e-3 * CU) for t in ts)
    if n in ("VIN_RAW", "VDRAIN", "T2_CT"):
        top_R += R
    lay = sorted({b.GetLayerName(t.GetLayer()) for t in ts})
    print(f"   {n}: >=1,5 mm parcalar {L:.1f} mm, {R * 1000:.1f} mOhm, katman {lay}")
print(f"   VIN_RAW+VDRAIN+T2_CT: {top_R * 1000:.1f} mOhm -> 6,4 A'de {top_R * 6.4 * 1000:.0f} mV, "
      f"{top_R * 6.4 ** 2:.2f} W  (VBAT'in agir kismi F1->R45 ayrica ~6 mm)")

print("\n4) Via boyutlari:")
print("  ", dict(collections.Counter((round(T(v.GetWidth(pcbnew.F_Cu)), 2), round(T(v.GetDrillValue()), 2))
                                       for v in vias)))

print("\n5) Kopuk GND dokum parcalari (F/B/In2) ve icindeki GND pedleri:")
gnd = b.FindNet("GND").GetNetCode()
anchors = [v.GetPosition() for v in vias if v.GetNetCode() == gnd]
anchors += [p.GetPosition() for p in b.GetPads() if p.GetNetCode() == gnd and p.GetDrillSize().x > 0]
smd = [p for p in b.GetPads() if p.GetNetCode() == gnd and p.GetDrillSize().x <= 0]
n_is, bos = 0, 0
for z in b.Zones():
    if z.GetNetCode() != gnd or z.GetLayer() == pcbnew.In1_Cu:
        continue
    L = z.GetLayer()
    ps = z.GetFilledPolysList(L)
    for i in range(ps.OutlineCount()):
        ch = ps.Outline(i)
        if any(ch.PointInside(a) for a in anchors):
            continue
        n_is += 1
        icp = [p for p in smd if p.IsOnLayer(L) and ch.PointInside(p.GetPosition())]
        bb = ch.BBox()
        yer = f"{b.GetLayerName(L)} x {T(bb.GetX()):.0f}-{T(bb.GetRight()):.0f}, y {T(bb.GetY()):.0f}-{T(bb.GetBottom()):.0f}"
        if icp:
            print(f"   {yer}: " + ", ".join(f"{p.GetParentFootprint().GetReference()}.{p.GetNumber()}" for p in icp))
        else:
            bos += 1
print(f"   toplam {n_is} kopuk parca; {bos} tanesinde ped yok (yuzen bakir, anten gibi davranabilir)")
