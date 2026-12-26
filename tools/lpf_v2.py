"""MiniPA70 rev1: 7 grup eliptik (notch'lu) LPF tasarimi, ABCD analizi ve nuve zorlanmasi.

Kullanim:  python -I lpf_v2.py > LPF_V2_SONUC.txt

Yapi (her grup, simetrik): C1 - (L2 || Cn2) - C3 - (L4 || Cn4) - C3 - (L2 || Cn2) - C1
Bobin Q = 150, kondansator Q = 1000 [V]. Role, PCB yolu ve parazitikler yok: VNA ile olculmeli.
Bant sinirlari IARU Bolge 1 [V: BTK tablosu ile karsilastirin].
"""
from __future__ import annotations

import math

R0 = 50.0
QL, QC = 150.0, 1000.0
P = 100.0
E12 = [10, 12, 15, 18, 22, 27, 33, 39, 47, 56, 68, 82]
CAPS = sorted({m * 10 ** d for m in E12 for d in range(0, 4)})
E24 = [10, 11, 12, 13, 15, 16, 18, 20, 22, 24, 27, 30, 33, 36, 39, 43, 47, 51, 56, 62, 68, 75, 82, 91]
E24P = sorted({m * 10 ** d for m in E24 for d in range(0, 3)})   # notch: tek E24 parca

GROUPS = [
    ("160m", [(1.81, 2.0)], "-2"),
    ("80m", [(3.5, 3.8)], "-2"),
    ("40m", [(7.0, 7.2)], "-2"),
    ("30m", [(10.1, 10.15)], "-2"),
    ("20m", [(14.0, 14.35)], "-2"),
    ("17-15m", [(18.068, 18.168), (21.0, 21.45)], "-6"),
    ("12-10m", [(24.89, 24.99), (28.0, 29.7)], "-6"),
]
A2, A3 = 50.0, 60.0          # hedef bastirma (dB): 2. harmonik, 3.-5. harmonik
RL_MIN = 22.0                # gecis bandi geri donus kaybi hedefi (SWR 1,17)

# Micrometals nominal [V]: Ae cm2, ID mm, AL nH/T^2 (-2, -6)
CORES = [("T68", 0.242, 9.4, 5.7, 4.7), ("T80", 0.231, 12.6, 5.5, 4.5),
         ("T94", 0.362, 14.2, 8.4, 7.0), ("T106", 0.659, 14.5, 13.5, 11.6),
         ("T130", 0.698, 19.8, 11.0, 9.6)]
# Amidon demir tozu onerilen en yuksek aki (gauss, tepe) [V]
BLIM = [(1, 150), (7, 57), (14, 42), (21, 36), (28, 30)]
BOM: list = []


def blim(f_mhz: float) -> float:
    pts = BLIM
    if f_mhz <= pts[0][0]:
        return float(pts[0][1])
    for (f1, b1), (f2, b2) in zip(pts, pts[1:]):
        if f_mhz <= f2:
            break
    t = math.log(f_mhz / f1) / math.log(f2 / f1)
    return math.exp(math.log(b1) + t * math.log(b2 / b1))


def elems(p):
    c1, c3, l2, l4, cn2, cn4 = p
    return [("C", c1, 0), ("L", l2, cn2), ("C", c3, 0), ("L", l4, cn4), ("C", c3, 0), ("L", l2, cn2), ("C", c1, 0)]


def z_series(w, l_uh, cn_pf, lossy=True):
    zl = 1j * w * l_uh * 1e-6
    if lossy:
        zl += abs(zl) / QL
    if cn_pf > 0:
        yn = 1j * w * cn_pf * 1e-12
        if lossy:
            yn += abs(yn) / QC
        return 1 / (1 / zl + yn)
    return zl


def analyze(p, f_hz):
    w = 2 * math.pi * f_hz
    a, b, c, d = 1, 0, 0, 1
    for kind, val, cn in elems(p):
        if kind == "C":
            y = 1j * w * val * 1e-12
            y += abs(y) / QC
            m = (1, 0, y, 1)
        else:
            m = (1, z_series(w, val, cn), 0, 1)
        a, b, c, d = (a * m[0] + b * m[2], a * m[1] + b * m[3], c * m[0] + d * m[2], c * m[1] + d * m[3])
    zin = (a * R0 + b) / (c * R0 + d)
    return (zin - R0) / (zin + R0), 2 / (a + b / R0 + c * R0 + d)


def branch_stress(p, f_hz):
    """100 W eslesmis yukte eleman zorlanmalari (rms). Yukten geriye cozulur."""
    w = 2 * math.pi * f_hz
    k = math.sqrt(P * R0)            # yuk gerilimi rms
    v, i = 1.0 + 0j, 1.0 / R0
    out = []
    for kind, val, cn in reversed(elems(p)):
        if kind == "C":
            ic = v * 1j * w * val * 1e-12
            out.append({"t": "C", "v": abs(v) * k, "i": abs(ic) * k})
            i += ic
        else:
            vl = i * z_series(w, val, cn, lossy=False)
            il = vl / (1j * w * val * 1e-6)
            icn = vl * 1j * w * cn * 1e-12
            out.append({"t": "L", "v": abs(vl) * k, "i": abs(il) * k, "icn": abs(icn) * k})
            v += vl
    out.reverse()
    return out


def metrics(p, bands):
    rl_min, il_max = 99.0, 0.0
    for lo, hi in bands:
        for j in range(9):
            gam, s21 = analyze(p, (lo + (hi - lo) * j / 8) * 1e6)
            rl_min = min(rl_min, -20 * math.log10(max(abs(gam), 1e-9)))
            il_max = max(il_max, -20 * math.log10(abs(s21)))
    att = {}
    for kh in (2, 3, 4, 5):
        a_min = 999.0
        for lo, hi in bands:
            for j in range(7):
                _, s21 = analyze(p, kh * (lo + (hi - lo) * j / 6) * 1e6)
                a_min = min(a_min, -20 * math.log10(abs(s21)))
        att[kh] = a_min
    return rl_min, il_max, att


def cost(p, bands):
    if min(p) <= 0:
        return 1e9
    rl, il, att = metrics(p, bands)
    c = max(0, RL_MIN - rl) ** 2 * 20 + il * 10
    c += max(0, A2 - att[2]) ** 2 + sum(max(0, A3 - att[k]) ** 2 for k in (3, 4, 5))
    c -= 0.05 * min(att[2] - A2, 15) + 0.02 * min(rl - RL_MIN, 8)
    return c


def nelder_mead(fn, x0, step, iters):
    n = len(x0)
    pts = [list(x0)] + [[x0[j] * (1 + (step if i == j else 0)) for j in range(n)] for i in range(n)]
    vals = [fn(q) for q in pts]
    for _ in range(iters):
        order = sorted(range(n + 1), key=lambda k: vals[k])
        pts, vals = [pts[k] for k in order], [vals[k] for k in order]
        cen = [sum(pts[k][j] for k in range(n)) / n for j in range(n)]
        xr = [2 * cen[j] - pts[-1][j] for j in range(n)]
        fr = fn(xr)
        if fr < vals[0]:
            xe = [3 * cen[j] - 2 * pts[-1][j] for j in range(n)]
            fe = fn(xe)
            pts[-1], vals[-1] = (xe, fe) if fe < fr else (xr, fr)
        elif fr < vals[-2]:
            pts[-1], vals[-1] = xr, fr
        else:
            xc = [(cen[j] + pts[-1][j]) / 2 for j in range(n)]
            fc = fn(xc)
            if fc < vals[-1]:
                pts[-1], vals[-1] = xc, fc
            else:
                for k in range(1, n + 1):
                    pts[k] = [(pts[0][j] + pts[k][j]) / 2 for j in range(n)]
                    vals[k] = fn(pts[k])
    b = min(range(n + 1), key=lambda k: vals[k])
    return pts[b], vals[b]


def pick_cap(c_pf):
    best = None
    for v in CAPS:
        cand = (abs(v - c_pf) / c_pf, (v,))
        if best is None or cand[0] < best[0]:
            best = cand
    for i, v1 in enumerate(CAPS):
        for v2 in CAPS[: i + 1]:
            err = abs(v1 + v2 - c_pf) / c_pf + 0.004
            if err < best[0]:
                best = (err, (v1, v2))
    return best[1]


def cores_for(l_uh, vl_by_f, il_rms, mix):
    wire = 0.8 if il_rms < 2.2 else 1.0
    rows = []
    for name, ae, idm, al2, al6 in CORES:
        n = math.sqrt(l_uh * 1000 / (al2 if mix == "-2" else al6))
        fit = math.pi * (idm - wire) / (wire * 1.1)
        ratio = max(vl * math.sqrt(2) * 1e8 / (2 * math.pi * f * 1e6 * ae * n) / blim(f) for f, vl in vl_by_f.items())
        rows.append((name + mix, n, n <= fit, ratio, wire))
    ok = [r for r in rows if r[2] and r[3] <= 1.0]
    return (ok[0] if ok else min(rows, key=lambda r: r[3])), rows


def main():
    print(__doc__)
    print(f"Hedef: gecis RL >= {RL_MIN} dB; 2. harmonik >= {A2} dB; 3.-5. harmonik >= {A3} dB")
    print("Aki: B = Vtepe/(w N Ae); siniri Amidon onerisi 150 G @1, 57 @7, 42 @14, 36 @21, 30 @28 MHz [V]\n")
    g = [0.7970, 1.3924, 1.7481, 1.6331]   # 7 kutup Chebyshev 0,01 dB
    summary = []
    for name, bands, mix in GROUPS:
        f_top = max(h for _, h in bands)
        f_low = min(lo for lo, _ in bands)
        w = 2 * math.pi * f_top * 1.07e6
        x0 = [g[0] / (w * R0) * 1e12, g[2] / (w * R0) * 1e12, g[1] * R0 / w * 1e6, g[3] * R0 / w * 1e6]
        rl0, il0, att0 = metrics(x0 + [0, 0], bands)
        fn4 = 2.05 * f_low * 1e6 if f_top / f_low < 1.3 else 2.0 * f_top * 1e6
        fn2 = 2.9 * f_low * 1e6 if f_top / f_low < 1.3 else 2.0 * f_low * 1e6
        cn4 = 1 / ((2 * math.pi * fn4) ** 2 * x0[3] * 1e-6) * 1e12
        cn2 = 1 / ((2 * math.pi * fn2) ** 2 * x0[2] * 1e-6) * 1e12
        best, _ = nelder_mead(lambda q: cost(q, bands), x0 + [cn2, cn4], 0.12, 2500)
        best, _ = nelder_mead(lambda q: cost(q, bands), best, 0.04, 1500)
        picks = {k: pick_cap(best[k]) for k in (0, 1)}
        picks.update({k: (min(E24P, key=lambda v: abs(v - best[k]) / best[k]),) for k in (4, 5)})
        sp = [sum(picks[0]), sum(picks[1]), best[2], best[3], sum(picks[4]), sum(picks[5])]
        # kondansatorler sabit, bobinler (sarimla ayarlanabilir) yeniden optimize edilir
        lfit, _ = nelder_mead(lambda q: cost([sp[0], sp[1], q[0], q[1], sp[4], sp[5]], bands), [sp[2], sp[3]], 0.03, 400)
        sp[2], sp[3] = lfit
        rl, il, att = metrics(sp, bands)
        fn2r = 1 / (2 * math.pi * math.sqrt(sp[2] * 1e-6 * sp[4] * 1e-12)) / 1e6
        fn4r = 1 / (2 * math.pi * math.sqrt(sp[3] * 1e-6 * sp[5] * 1e-12)) / 1e6
        print("-" * 96)
        print(f"{name}  bant: " + ", ".join(f"{lo}-{hi} MHz" for lo, hi in bands))
        print(f"  Mevcut Chebyshev : RL {rl0:4.1f} dB, kayip {il0:4.2f} dB, H2 {att0[2]:4.1f}, H3 {att0[3]:4.1f}, "
              f"H4 {att0[4]:4.1f}, H5 {att0[5]:4.1f} dB")
        print(f"  Yeni eliptik E12 : RL {rl:4.1f} dB, kayip {il:4.2f} dB, H2 {att[2]:4.1f}, H3 {att[3]:4.1f}, "
              f"H4 {att[4]:4.1f}, H5 {att[5]:4.1f} dB")
        print(f"  C1=C7 {'+'.join(map(str, picks[0]))} pF | C3=C5 {'+'.join(map(str, picks[1]))} pF | "
              f"L2=L6 {sp[2]:.3f} uH || {'+'.join(map(str, picks[4]))} pF (notch {fn2r:.2f} MHz) | "
              f"L4 {sp[3]:.3f} uH || {'+'.join(map(str, picks[5]))} pF (notch {fn4r:.2f} MHz)")
        BOM.append((name, picks, sp, mix))
        worst = {}
        vl = {1: {}, 3: {}, 5: {}}
        for lo, hi in bands:
            for f in (lo, hi):
                for k, s in enumerate(branch_stress(sp, f * 1e6)):
                    prev = worst.get(k, {})
                    worst[k] = {key: max(prev.get(key, 0), s.get(key, 0)) for key in ("v", "i", "icn")}
                    if s["t"] == "L":
                        vl[k][f] = s["v"]
        cv = max(worst[k]["v"] for k in (0, 2, 4, 6))
        ci = max(worst[k]["i"] for k in (0, 2, 4, 6))
        cni = max(worst[k]["icn"] for k in (1, 3))
        print(f"  100 W eslesik: sont C maks {cv:.0f} Vrms / {ci:.2f} Arms, notch C maks {cni:.2f} Arms")
        for k, lbl, l_uh in ((1, "L2/L6", sp[2]), (3, "L4", sp[3])):
            ch, rows = cores_for(l_uh, vl[k], worst[k]["i"], mix)
            alts = ", ".join(f"{r[0]} {r[1]:.0f}T {r[3]:.2f}{'' if r[2] else '*'}" for r in rows)
            print(f"  {lbl}: {worst[k]['v']:.0f} Vrms, {worst[k]['i']:.2f} Arms -> {ch[0]} {ch[1]:.0f} tur {ch[4]} mm "
                  f"(B/Bmax {ch[3]:.2f}) | {alts}")
        summary.append((name, rl0, att0[2], att0[3], rl, il, att[2], att[3]))
    print("\nSEMA DEGERLERI (Cx01/Cx02 giris, x03/x04 C3, x05/x06 C5, x07/x08 cikis, x11 L1 notch, x12 L2 notch, x13 L3 notch)")
    for name, pk, sp, mix in BOM:
        c1 = list(pk[0]) + ["DNP"] * (2 - len(pk[0]))
        c3 = list(pk[1]) + ["DNP"] * (2 - len(pk[1]))
        print(f"  {name:7s} C1/C7: {c1[0]}p {c1[1]}{'p' if c1[1] != 'DNP' else ''} | C3/C5: {c3[0]}p {c3[1]}{'p' if c3[1] != 'DNP' else ''} | "
              f"notch L1/L3: {pk[4][0]}p, L2: {pk[5][0]}p | L1/L3 {sp[2]:.3f}uH, L2 {sp[3]:.3f}uH ({mix})")
    import random
    random.seed(1)
    print("\nTOLERANS (Monte Carlo, 300 deneme): C +-2 % (C0G), L +-3 % (LCR ile ayarli) [V]")
    print(f"{'grup':8s} {'RL %5':>6} {'H2 %5':>6} {'H3 %5':>6}  (en kotu %5'lik dilim)")
    for name, pk, sp, mix in BOM:
        bands = next(b for n, b, _ in GROUPS if n == name)
        rls, h2s, h3s = [], [], []
        for _ in range(300):
            q = [sp[0] * random.uniform(0.98, 1.02), sp[1] * random.uniform(0.98, 1.02),
                 sp[2] * random.uniform(0.97, 1.03), sp[3] * random.uniform(0.97, 1.03),
                 sp[4] * random.uniform(0.98, 1.02), sp[5] * random.uniform(0.98, 1.02)]
            rl, _, att = metrics(q, bands)
            rls.append(rl)
            h2s.append(att[2])
            h3s.append(min(att[3], att[4], att[5]))
        p5 = lambda xs: sorted(xs)[len(xs) // 20]
        print(f"{name:8s} {p5(rls):6.1f} {p5(h2s):6.1f} {p5(h3s):6.1f}")
    print("Not: Monte Carlo simetriyi korur (L1 = L3); gercekte her eleman ayri sapar.")
    print("\nOZET (* = sarim tek katta sigmaz)")
    print(f"{'grup':8s} {'RL eski':>7} {'H2 eski':>7} {'H3 eski':>7} | {'RL yeni':>7} {'kayip':>6} {'H2 yeni':>7} {'H3 yeni':>7}")
    for s in summary:
        print(f"{s[0]:8s} {s[1]:7.1f} {s[2]:7.1f} {s[3]:7.1f} | {s[4]:7.1f} {s[5]:6.2f} {s[6]:7.1f} {s[7]:7.1f}")


if __name__ == "__main__":
    main()
