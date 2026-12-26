"""D19: yol kapasitesi telafili LPF degerlerinin kontrolu [H]. lpf_yol_c.py'deki modeli kullanir.
Her dugumde iki paralel 1210 C0G (E12) korunur."""
import numpy as np
import importlib.util, sys, io, contextlib
spec = importlib.util.spec_from_file_location("m", __file__.replace("lpf_telafi.py", "lpf_yol_c.py"))
m = importlib.util.module_from_spec(spec)
with contextlib.redirect_stdout(io.StringIO()):
    spec.loader.exec_module(m)
YENI = {  # ref: deger (pF)
 "C301": 100, "C302": 56, "C303": 270, "C304": 33, "C305": 270, "C306": 39, "C307": 120, "C308": 22,
 "C401": 47, "C402": 22, "C403": 180, "C404": 27, "C405": 180, "C406": 33, "C407": 39, "C408": 12,
 "C601": 47, "C602": 12, "C603": 150, "C604": 22, "C605": 150, "C606": 27, "C607": 33, "C608": 22,
}
def dugum(g, a, b): return YENI[f"C{g}0{a}"] + YENI[f"C{g}0{b}"]
for k, g in (("F3 30/20m", 3), ("F4 17/15m", 4), ("F6 12/10m", 6)):
    v = list(m.F[k]); y = m.YOL[k]
    v[0], v[3], v[6], v[9] = dugum(g, 1, 2), dugum(g, 3, 4), dugum(g, 5, 6), dugum(g, 7, 8)
    out = []
    for oran in (0.0, 0.7, 1.0, 1.3):
        ek = (y[0] * oran + 13.9 * (oran - 1), y[1] * oran, y[2] * oran, y[3] * oran + 32.2 * (oran - 1))
        rl = min(m.abcd(f, v, ek, True)[0] for lo, hi in m.BANT[k] for f in np.linspace(lo, hi, 60))
        h2 = min(m.abcd(f, v, ek, True)[1] for lo, hi in m.BANT[k] for f in np.linspace(2 * lo, 2 * hi, 60))
        h3 = min(m.abcd(f, v, ek, True)[1] for lo, hi in m.BANT[k] for f in np.linspace(3 * lo, 3 * hi, 60))
        out.append(f"yol C %{int(oran*100)}: RL {rl:4.1f} H2 {h2:4.1f} H3 {h3:4.1f}")
    print(f"{k:10s} Cin {v[0]} CA {v[3]} CB {v[6]} Cout {v[9]} pF")
    for o in out: print("    ", o)
