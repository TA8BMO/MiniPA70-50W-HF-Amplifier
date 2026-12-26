"""D19 yeniden: LPF yol kapasitesi telafisi, karttan olculen yol boylariyla (25 Ara. 2026, LPF yeniden yerlesimi sonrasi).

Kullanim:
  python -I lpf_telafi2.py <kart.kicad_pcb> <kart.kicad_pro>                      -> hesap ve tablo [H]
  python -I lpf_telafi2.py <kart> <pro> --uygula <sema.kicad_sch> <net.net>       -> degerleri sema/netlist/karta yazar
Model (lpf_yol_c.py ile ayni ABCD): her dugume yol kapasitesi eklenir. Giris dugumu = F_IN + AMP_OUT + onceki LAD_A'lar,
cikis dugumu = F_OUT + LPF_OUT + CPL_OUT + RF_OUT + onceki LAD_B'ler. Yol C: mikroserit, h 0,2104 mm, er 4,4 (dis katman;
B.Cu altinda In2 GND dokumu var). Ped/via kapasitesi ihmal [V]. Her dugumde iki paralel 1210 C0G (E12) korunur.
"""
import importlib.util
import io
import contextlib
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import pcbnew

H, ER, TK = 0.2104, 4.4, 0.035
spec = importlib.util.spec_from_file_location("m", str(Path(__file__).with_name("lpf_yol_c.py")))
m = importlib.util.module_from_spec(spec)
with contextlib.redirect_stdout(io.StringIO()):
    spec.loader.exec_module(m)


def cpm(w):
    w = w + TK / math.pi * (1 + math.log(2 * H / TK))
    u = w / H
    ee = (ER + 1) / 2 + (ER - 1) / 2 * (1 + 12 / u) ** -0.5
    z = 120 * math.pi / (math.sqrt(ee) * (u + 1.393 + 0.667 * math.log(u + 1.444)))
    return math.sqrt(ee) / (299.792458 * z) * 1000          # pF/mm


b = pcbnew.LoadBoard(sys.argv[1])
yc = {}
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA":
        continue
    n = t.GetNetname()
    yc[n] = yc.get(n, 0.0) + pcbnew.ToMM(t.GetLength()) * cpm(pcbnew.ToMM(t.GetWidth()))
c = lambda n: yc.get(n, 0.0)  # noqa: E731
SABIT = any(f.GetReference() == "LF1" for f in b.Footprints())   # 25 Ara.: sabit 36 MHz LPF (sabit_lpf.py)
# Sabit LPF varsa banka cikisi yalniz LPF_OUT yolunu gorur; kuplor/RF_OUT yollari sabit LPF'in cikis dugumunde.
CIKIS_ORTAK = c("LPF_OUT") if SABIT else c("LPF_OUT") + c("CPL_OUT") + c("RF_OUT")
SIRA = {"1": 0, "2": 1, "3": 2, "4": 3, "6": 3}
ADI = {"1": "F1 80m", "2": "F2 40m", "3": "F3 30/20m", "4": "F4 17/15m", "6": "F6 12/10m"}
E12 = [v * k for k in (0.1, 1, 10, 100) for v in (10, 12, 15, 18, 22, 27, 33, 39, 47, 56, 68, 82)] + [1000]
E12 = sorted(set(round(x, 1) for x in E12 if x >= 4.7))


def cift(hedef):
    best = None
    for a in E12:
        for bb in E12:
            if bb > a:
                continue
            e = abs(a + bb - hedef)
            if best is None or e < best[0] - 1e-9 or (abs(e - best[0]) < 1e-9 and a - bb < best[1] - best[2]):
                best = (e, a, bb)
    return best[1], best[2]


sonuc, yeni = {}, {}
print(f"Ortak cikis (LPF_OUT+CPL_OUT+RF_OUT) {CIKIS_ORTAK:.1f} pF, AMP_OUT {c('AMP_OUT'):.1f} pF [H]")
for n, k in ADI.items():
    s = SIRA[n]
    gir = c(f"F{n}_IN") + c("AMP_OUT") + sum(c(f"LAD_A{i}") for i in range(1, s + 1))
    cik = c(f"F{n}_OUT") + CIKIS_ORTAK + sum(c(f"LAD_B{i}") for i in range(1, s + 1))
    yol = (gir, c(f"F{n}_A"), c(f"F{n}_B"), cik)
    v = list(m.F[k])
    nom = (v[0], v[3], v[6], v[9])
    secim = [cift(max(nm - y, 9.4)) for nm, y in zip(nom, yol)]
    for (a, bb), (i1, i2) in zip(secim, (("01", "02"), ("03", "04"), ("05", "06"), ("07", "08"))):
        yeni[f"C{n}{i1}"], yeni[f"C{n}{i2}"] = a, bb
    vv = list(v)
    vv[0], vv[3], vv[6], vv[9] = (sum(p) for p in secim)
    print(f"\n{k}: yol C (IN A B OUT) {yol[0]:.1f} {yol[1]:.1f} {yol[2]:.1f} {yol[3]:.1f} pF; nominal {nom}; secilen {secim}")
    for oran in (0.0, 0.7, 1.0, 1.3):
        ek = tuple(y * oran for y in yol)
        rl = min(m.abcd(f, vv, ek, False)[0] for lo, hi in m.BANT[k] for f in np.linspace(lo, hi, 60))
        h2 = min(m.abcd(f, vv, ek, False)[1] for lo, hi in m.BANT[k] for f in np.linspace(2 * lo, 2 * hi, 60))
        h3 = min(m.abcd(f, vv, ek, False)[1] for lo, hi in m.BANT[k] for f in np.linspace(3 * lo, 3 * hi, 60))
        print(f"    yol C %{int(oran * 100):3d}: RL {rl:5.1f} dB  H2 {h2:5.1f} dB  H3 {h3:5.1f} dB")
    sonuc[k] = {"yol_pF": [round(x, 1) for x in yol], "secim": secim}
if SABIT:   # sabit LPF: CF1 82p, CF2+CF3 164p (orta), CF4 82p - cikis yol kapasitesi
    cm, co = c("LPF2_M"), c("LPF2_OUT") + c("CPL_OUT") + c("RF_OUT")
    a2, b2 = cift(max(164 - cm, 9.4))
    yeni.update({"CF1": 82, "CF2": a2, "CF3": b2})
    cf4 = min(E12, key=lambda e: abs(e - (82 - co)))
    yeni["CF4"] = cf4

    def sabit_resp(f, ek=1.0):
        w = 2 * np.pi * f * 1e6
        def sh(cc): return np.array([[1, 0], [1j * w * cc * 1e-12, 1]])
        def se(l): return np.array([[1, 1j * w * l * 1e-9], [0, 1]])
        M = sh(82) @ se(324) @ sh(a2 + b2 + cm * ek) @ se(324) @ sh(cf4 + co * ek)
        A, B, C, D = M[0, 0], M[0, 1], M[1, 0], M[1, 1]
        den = A + B / 50 + C * 50 + D
        return -20 * np.log10(abs((A + B / 50 - C * 50 - D) / den) + 1e-12), -20 * np.log10(abs(2 / den))
    print(f"\nSabit LPF: orta yol C {cm:.1f} pF, cikis yol C {co:.1f} pF -> CF2+CF3 {a2}+{b2}, CF4 {cf4} pF")
    for ek in (0.7, 1.0, 1.3):
        rl = min(sabit_resp(f, ek)[0] for f in np.linspace(1.8, 29.7, 200))
        print(f"    yol C %{int(ek * 100)}: RL {rl:.1f} dB | 56 MHz {sabit_resp(56, ek)[1]:.1f} | 63 MHz {sabit_resp(63, ek)[1]:.1f} | 84 MHz {sabit_resp(84, ek)[1]:.1f} dB")
Path(sys.argv[1]).with_name("lpf_telafi2_sonuc.json").write_text(json.dumps({"degerler": yeni, "filtre": sonuc}, indent=1))


def fmt(pf):
    if pf >= 1000:
        return "1n"
    return f"{pf:g}".replace(".", "p") if pf != int(pf) else f"{int(pf)}p"   # 4.7 -> 4p7


if "--uygula" in sys.argv:
    i = sys.argv.index("--uygula")
    sch, net = Path(sys.argv[i + 1]), Path(sys.argv[i + 2])
    s = sch.read_text(encoding="utf-8")
    for ref, pf in yeni.items():
        k = s.find(f'(property "Reference" "{ref}"')
        a = s.rfind("\n\t(symbol\n", 0, k)
        j = s.find('(property "Value" "', a)
        e = s.find('"', j + 19)
        s = s[:j + 19] + fmt(pf) + s[e:]
    sch.write_text(s, encoding="utf-8")
    t = net.read_text(encoding="utf-8")
    for ref, pf in yeni.items():
        t, nn = re.subn(r'(\(ref "' + ref + r'"\)\s*\(value ")[^"]*(")', lambda mm_: mm_.group(1) + fmt(pf) + mm_.group(2), t)
        assert nn == 1, ref
    net.write_text(t, encoding="utf-8")
    for f in b.Footprints():
        if f.GetReference() in yeni:
            f.SetValue(fmt(yeni[f.GetReference()]))
    pcbnew.SaveBoard(sys.argv[1], b)
    print("\nuygulandi:", ", ".join(f"{r}={fmt(v)}" for r, v in sorted(yeni.items())))
