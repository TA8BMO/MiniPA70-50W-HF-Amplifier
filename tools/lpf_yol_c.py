"""LPF'lerin ideal (kayipsiz) S11/S21'i: sema degerleri vs + yol kapasitesi [H]."""
import numpy as np
F = {  # Cin, L1, Cn1, CA, L2, Cn2, CB, L3, Cn3, Cout (pF, uH)
 "F1 80m":    (550, 1.995, 130, 1040, 1.838, 270, 1040, 1.995, 130, 550),
 "F2 40m":    (168, 1.557, 36, 309, 1.532, 82, 309, 1.557, 36, 168),
 "F3 30/20m": (200, 0.546, 39, 326, 0.386, 160, 326, 0.546, 39, 200),
 "F4 17/15m": (112, 0.331, 30, 230, 0.302, 62, 230, 0.331, 30, 112),
 "F6 12/10m": (110, 0.204, 27, 192, 0.145, 68, 192, 0.204, 27, 110),
}
YOL = {  # IN, A, B, OUT (pF, dis katman, empedans.py) ; giris +AMP_OUT 13.9, cikis +LPF_OUT 15.1 +CPL_OUT 13.6 +RF_OUT 3.5
 "F1 80m": (27.5, 33.0, 19.6, 23.2), "F2 40m": (30.0, 21.0, 20.5, 25.0), "F3 30/20m": (29.8, 21.9, 15.8, 27.8),
 "F4 17/15m": (28.8, 20.9, 15.0, 27.4), "F6 12/10m": (35.6, 17.7, 15.8, 23.1)}
BANT = {"F1 80m": [(3.5, 4.0)], "F2 40m": [(7.0, 7.3)], "F3 30/20m": [(10.1, 10.15), (14.0, 14.35)],
        "F4 17/15m": [(18.068, 18.168), (21.0, 21.45)], "F6 12/10m": [(24.89, 24.99), (28.0, 29.7)]}
Z0 = 50.0
def abcd(f, v, ek=(0, 0, 0, 0), ortak=True):
    w = 2 * np.pi * f * 1e6
    cin, l1, n1, ca, l2, n2, cb, l3, n3, cout = v
    cin += ek[0] + (13.9 if ortak else 0); ca += ek[1]; cb += ek[2]; cout += ek[3] + (32.2 if ortak else 0)
    def sh(c): return np.array([[1, 0], [1j * w * c * 1e-12, 1]])
    def se(l, cn):
        y = 1 / (1j * w * l * 1e-6) + 1j * w * cn * 1e-12
        return np.array([[1, 1 / y], [0, 1]])
    M = sh(cin) @ se(l1, n1) @ sh(ca) @ se(l2, n2) @ sh(cb) @ se(l3, n3) @ sh(cout)
    A, B, C, D = M[0, 0], M[0, 1], M[1, 0], M[1, 1]
    den = A + B / Z0 + C * Z0 + D
    s11 = (A + B / Z0 - C * Z0 - D) / den; s21 = 2 / den
    return -20 * np.log10(abs(s11) + 1e-12), -20 * np.log10(abs(s21))
for k, v in F.items():
    for durum, ek, ortak in (("sema   ", (0, 0, 0, 0), False), ("+yol C ", YOL[k], True)):
        rl = min(abcd(f, v, ek, ortak)[0] for lo, hi in BANT[k] for f in np.linspace(lo, hi, 40))
        lo_all = min(lo for lo, hi in BANT[k]); hi_all = max(hi for lo, hi in BANT[k])
        h2 = min(abcd(f, v, ek, ortak)[1] for lo, hi in BANT[k] for f in np.linspace(2 * lo, 2 * hi, 40))
        h3 = min(abcd(f, v, ek, ortak)[1] for lo, hi in BANT[k] for f in np.linspace(3 * lo, 3 * hi, 40))
        # -3 dB kesim
        fs = np.linspace(lo_all, 3 * hi_all, 3000)
        fc = next((f for f in fs if abcd(f, v, ek, ortak)[1] > 3), None)
        print(f"{k:10s} {durum} RL_min {rl:5.1f} dB | H2 {h2:5.1f} dB | H3 {h3:5.1f} dB | -3dB {fc:5.2f} MHz")

print("\nTelafi: sont C'den tahmini yol C cikarilirsa (yol C gercekte %70 / %100 / %130 ise)")
for k in ("F3 30/20m", "F4 17/15m", "F6 12/10m"):
    v = list(F[k]); y = YOL[k]
    ekin, ekout = y[0] + 13.9, y[3] + 32.2
    t = v[:]; t[0] -= ekin; t[3] -= y[1]; t[6] -= y[2]; t[9] -= ekout
    out = []
    for oran in (0.7, 1.0, 1.3):
        ek = (y[0] * oran + 13.9 * (oran - 1), y[1] * oran, y[2] * oran, y[3] * oran + 32.2 * (oran - 1))
        rl = min(abcd(f, t, ek, True)[0] for lo, hi in BANT[k] for f in np.linspace(lo, hi, 40))
        h2 = min(abcd(f, t, ek, True)[1] for lo, hi in BANT[k] for f in np.linspace(2 * lo, 2 * hi, 40))
        out.append(f"%{int(oran*100)}: RL {rl:4.1f} H2 {h2:4.1f}")
    print(f"{k:10s} yeni Cin {t[0]:.0f} CA {t[3]:.0f} CB {t[6]:.0f} Cout {t[9]:.0f} pF | " + " | ".join(out))
