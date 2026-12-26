"""Sinyal aglarinin dolasma oranini olcer: toplam yol boyu / pedlerin kapsadigi dikdortgenin yari cevresi (HPWL).
Kullanim: python uzun_yol.py kart [--kilit-ac]
--kilit-ac: Default sinifli tum yol/via kilitlerini acar (guc/RF/besleme kilitleri kalir) ve kaydeder."""
import sys
from collections import defaultdict

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
T = pcbnew.ToMM


def cls(net):
    try:
        c = net.GetNetClassName()
    except Exception:
        c = net.GetNetClass().GetName()
    return c.split(",")[0]


L = defaultdict(float)
nv = defaultdict(int)
acilan = 0
for t in b.GetTracks():
    if cls(t.GetNet()) != "Default" or t.GetNetname() in ("", "GND"):
        continue
    if "--kilit-ac" in sys.argv and t.IsLocked():
        t.SetLocked(False)
        acilan += 1
    if t.Type() == pcbnew.PCB_VIA_T:
        nv[t.GetNetname()] += 1
    else:
        L[t.GetNetname()] += T(t.GetLength())
pads = defaultdict(list)
for p in b.GetPads():
    pads[p.GetNetname()].append((T(p.GetPosition().x), T(p.GetPosition().y)))
rows = []
for n, ln in L.items():
    ps = pads.get(n, [])
    if len(ps) < 2:
        continue
    xs, ys = [p[0] for p in ps], [p[1] for p in ps]
    hp = (max(xs) - min(xs)) + (max(ys) - min(ys))
    rows.append((ln / max(hp, 3.0), ln, hp, nv[n], n))
rows.sort(reverse=True)
tek = [a for a in sys.argv[2:] if not a.startswith("--")]
if tek:                                # tek ag: her zaman yazdir (liste disina dustugunde de)
    for r, ln, hp, v, n in rows:
        if n == tek[0]:
            print(f"{r:5.1f} {ln:7.1f} {hp:6.1f} {v:4d}  {n}")
    sys.exit(0)
print("oran  boy(mm)  HPWL  via  ag")
for r, ln, hp, v, n in rows[:25]:
    isaret = "  <-- UZUN" if ln > 40 and r > 3 else ""
    print(f"{r:5.1f} {ln:7.1f} {hp:6.1f} {v:4d}  {n}{isaret}")
print("UZUN:", ",".join(n for r, ln, hp, v, n in rows if ln > 40 and r > 3))
if "--kilit-ac" in sys.argv:
    pcbnew.SaveBoard(sys.argv[1], b)
    print(f"kilidi acilan Default oge: {acilan}")
