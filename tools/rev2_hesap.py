"""MiniPA70 Rev2: alternatif A (~45-50 W, N=3) ve B (~65-70 W, N=4) hesaplari.

Kullanim:  python -I rev2_hesap.py > REV2_HESAP_SONUC.txt
lpf_v2.py ile ayni klasorde calisir (ABCD analizi ve optimizasyon oradan alinir).

[V] = varsayim; olcumle dogrulanmali. Bu betik prototip olcumunun yerine gecmez.
"""
from __future__ import annotations

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lpf_v2 as L  # noqa: E402

# ------------------------------------------------------------------ LPF gruplama
B80 = (3.5, 3.8)
B40 = (7.0, 7.2)
B30 = (10.1, 10.15)
B20 = (14.0, 14.35)
B17 = (18.068, 18.168)
B15 = (21.0, 21.45)
B12 = (24.89, 24.99)
B10 = (28.0, 29.7)
GROUPINGS = {
    "G6 (mevcut, 6 filtre / 5 role)": [[B80], [B40], [B30], [B20], [B17, B15], [B12, B10]],
    "G5 (5 filtre / 4 role)": [[B80], [B40], [B30, B20], [B17, B15], [B12, B10]],
    "G5b (5 filtre / 4 role)": [[B80], [B40], [B30], [B20, B17], [B15, B12, B10]],
    "G5c (5 filtre / 4 role)": [[B80], [B40, B30], [B20], [B17, B15], [B12, B10]],
    "G4 (4 filtre / 3 role)": [[B80], [B40, B30], [B20, B17], [B15, B12, B10]],
}


def air_coil(l_uh, i_rms, f_mhz, wire=1.0, q=200.0):
    """Hava cekirdekli bobin (Wheeler). Cap 8/10/12 mm secenekleri; sarim araligi 1,25 x tel."""
    rows = []
    for d in (8.0, 10.0, 12.0):
        r_in = (d + wire) / 2 / 25.4
        n = 2.0
        for _ in range(60):
            length_in = n * wire * 1.25 / 25.4
            l_calc = (r_in ** 2 * n ** 2) / (9 * r_in + 10 * length_in)
            n *= math.sqrt(l_uh / l_calc)
        length = n * wire * 1.25
        x = 2 * math.pi * f_mhz * 1e6 * l_uh * 1e-6
        p_mw = i_rms ** 2 * x / q * 1000
        area = math.pi * (d + 2 * wire) / 10 * length / 10 * 2      # ic + dis yuzey ~2 x silindir [V]
        dt = (p_mw / area) ** 0.833
        rows.append((d, n, length, p_mw / 1000, dt))
    return rows

# Cekirdekler: ad, Ae cm2, ID mm, OD mm, yukseklik mm, AL(-2), AL(-6), hacim cm3, tedarik
# Boyut ve AL: Micrometals nominal [V]; 2xT50 = iki T50 yapistirilmis.
CORES = [
    ("T50", 0.112, 7.7, 12.7, 4.83, 4.9, 4.0, 0.36, "TR stok (Telektronik)"),
    ("2xT50", 0.224, 7.7, 12.7, 9.66, 9.8, 8.0, 0.72, "TR stok (Telektronik)"),
    ("T68", 0.242, 9.4, 17.5, 4.83, 5.7, 4.7, 1.03, "yurt disi (TME stok yok)"),
    ("T80", 0.231, 12.6, 20.2, 6.35, 5.5, 4.5, 1.19, "yurt disi (TME)"),
    ("T106", 0.659, 14.5, 26.9, 11.1, 13.5, 11.6, 4.28, "yurt disi (TME)"),
    ("T130", 0.698, 19.8, 33.0, 11.1, 11.0, 9.6, 5.78, "TR stok yalniz -2 (Telektronik)"),
]
Q_CORE = 150.0   # yuklu bobin Q'su [V]


def surface_cm2(od, idm, h):
    od, idm, h = od / 10, idm / 10, h / 10
    return math.pi / 2 * (od ** 2 - idm ** 2) + math.pi * h * (od + idm)


def design_group(bands):
    f_top = max(h for _, h in bands)
    g = [0.7970, 1.3924, 1.7481, 1.6331]
    w = 2 * math.pi * f_top * 1.07e6
    x0 = [g[0] / (w * 50) * 1e12, g[2] / (w * 50) * 1e12, g[1] * 50 / w * 1e6, g[3] * 50 / w * 1e6]
    lows = sorted(lo for lo, _ in bands)
    fn4 = 2.03 * lows[0] * 1e6
    fn2 = (2.03 * lows[1] if len(lows) > 1 else 2.9 * lows[0]) * 1e6
    cn4 = 1 / ((2 * math.pi * fn4) ** 2 * x0[3] * 1e-6) * 1e12
    cn2 = 1 / ((2 * math.pi * fn2) ** 2 * x0[2] * 1e-6) * 1e12
    best, _ = L.nelder_mead(lambda q: L.cost(q, bands), x0 + [cn2, cn4], 0.12, 2500)
    best, _ = L.nelder_mead(lambda q: L.cost(q, bands), best, 0.04, 1500)
    c1p, c3p = L.pick_cap(best[0]), L.pick_cap(best[1])
    cn2 = min(L.E24P, key=lambda v: abs(v - best[4]) / best[4])
    cn4 = min(L.E24P, key=lambda v: abs(v - best[5]) / best[5])
    sp = [sum(c1p), sum(c3p), best[2], best[3], cn2, cn4]
    lfit, _ = L.nelder_mead(lambda q: L.cost([sp[0], sp[1], q[0], q[1], cn2, cn4], bands), [best[2], best[3]], 0.03, 400)
    sp[2], sp[3] = lfit
    return sp, c1p, c3p


def mc(sp, bands, n=200):
    rnd = random.Random(1)
    rls, h2, h3 = [], [], []
    for _ in range(n):
        q = [sp[0] * rnd.uniform(.98, 1.02), sp[1] * rnd.uniform(.98, 1.02), sp[2] * rnd.uniform(.97, 1.03),
             sp[3] * rnd.uniform(.97, 1.03), sp[4] * rnd.uniform(.98, 1.02), sp[5] * rnd.uniform(.98, 1.02)]
        rl, _, att = L.metrics(q, bands)
        rls.append(rl)
        h2.append(att[2])
        h3.append(min(att[3], att[4], att[5]))
    p5 = lambda xs: sorted(xs)[len(xs) // 20]
    return p5(rls), p5(h2), p5(h3)


def inductor_stress(sp, bands, p_w):
    scale = math.sqrt(p_w / L.P)
    res = {"C": (0, 0), "Cn": 0}
    for lo, hi in bands:
        for f in (lo, (lo + hi) / 2, hi):
            st = L.branch_stress(sp, f * 1e6)
            for k in (1, 3):
                v, i = st[k]["v"] * scale, st[k]["i"] * scale
                if v > res.get(k, (0, 0, 0))[0]:
                    res[k] = (v, i, f)
            cmax = max(st[k]["i"] for k in (0, 2, 4, 6)) * scale
            vmax = max(st[k]["v"] for k in (0, 2, 4, 6)) * scale
            res["C"] = (max(res["C"][0], vmax), max(res["C"][1], cmax))
            res["Cn"] = max(res["Cn"], max(st[k]["icn"] for k in (1, 3)) * scale)
    return res


def core_eval(l_uh, v_rms, i_rms, f_mhz, mix):
    rows = []
    for name, ae, idm, od, h, al2, al6, vol, src in CORES:
        al = al2 if mix == "-2" else al6
        n = math.sqrt(l_uh * 1000 / al)
        wire = 0.8 if i_rms < 2.0 else 1.0
        fits = n <= math.pi * (idm - wire) / (wire * 1.15)
        b = v_rms * math.sqrt(2) * 1e8 / (2 * math.pi * f_mhz * 1e6 * ae * n)
        ratio = b / L.blim(f_mhz)
        x = 2 * math.pi * f_mhz * 1e6 * l_uh * 1e-6
        p_mw = i_rms ** 2 * x / Q_CORE * 1000
        a = surface_cm2(od, idm, h) * 1.15      # sargi ile ~%15 fazla yuzey [V]
        dt = (p_mw / a) ** 0.833                # Micrometals: dT = (mW/cm2)^0.833
        rows.append((name, n, fits, ratio, p_mw / 1000, dt, src, od, h))
    return rows


# ------------------------------------------------------------------ PA modeli
RDS = 0.044 * 1.75
VSUP, R_PATH = 13.8, 0.02     # 5 mOhm sont + sigorta + yol [V]
GFS = 8.5                     # S [V]
CISS, CRSS, RG_INT = 1960e-12, 40e-12, 1.5
R_FB, R6, R_STOP = 150.0, 15.0, 2.2
BANDS = [("80m", 3.65), ("40m", 7.1), ("30m", 10.12), ("20m", 14.15), ("17m", 18.1), ("15m", 21.2),
         ("12m", 24.94), ("10m", 28.5)]


def pa_sat(nsec):
    rdd = 50 / nsec ** 2
    vdd = VSUP
    for _ in range(30):
        vsat = 0.4
        for _ in range(20):
            ipk = 4 * (vdd - vsat) / rdd
            vsat = ipk * RDS + 0.4
        p_t2 = 2 * (vdd - vsat) ** 2 / rdd
        idc = 2 * ipk / math.pi
        vdd = VSUP - idc * R_PATH
    return rdd, ipk, p_t2


def drive_model(nsec, p_conn):
    rdd, _, _ = pa_sat(nsec)
    p_t2 = p_conn * 10 ** (0.5 / 10)
    vamp = math.sqrt(p_t2 * rdd / 2)
    ipk = 4 * vamp / rdd
    vg = ipk / GFS + 0.3
    av = vamp / vg
    c_eff = CISS + CRSS * (1 + av)
    r_fb_gg = 2 * vg / ((vamp + vg) / R_FB)
    out = []
    for name, f in BANDS:
        w = 2 * math.pi * f * 1e6
        xc = 1 / (1j * w * c_eff)
        zg = R_STOP + RG_INT + xc
        z = 1 / (1 / R6 + 1 / r_fb_gg + 1 / (2 * zg))
        v_node = 2 * vg / abs(xc / zg)
        p_req = 0.5 * v_node ** 2 * (1 / z).real
        out.append((name, f, z, p_req))
    return out, vg, ipk


def mul(m, n):
    return (m[0] * n[0] + m[1] * n[2], m[0] * n[1] + m[1] * n[3], m[2] * n[0] + m[3] * n[2], m[2] * n[1] + m[3] * n[3])


def bridged_t_abcd(f, ra, c, r0=50.0):
    """Kopru-T: R0 (1-3), R0 (3-2), Z1 = Ra || C (1-2), Z2 = R0^2/Z1 (3-toprak)."""
    w = 2 * math.pi * f * 1e6
    z1 = 1 / (1 / ra + 1j * w * c)
    z2 = r0 ** 2 / z1
    g1, gr, g2 = 1 / z1, 1 / r0, 1 / z2
    y11, y12, y13 = g1 + gr, -g1, -gr
    y22, y23 = g1 + gr, -gr
    y33 = 2 * gr + g2
    a11 = y11 - y13 * y13 / y33
    a12 = y12 - y13 * y23 / y33
    a22 = y22 - y23 * y23 / y33
    return (-a22 / a12, -1 / a12, -(a11 * a22 - a12 * a12) / a12, -a11 / a12)


def pad_abcd(att_db, r0=50.0):
    if att_db <= 0:
        return (1, 0, 0, 1)
    k = 10 ** (att_db / 20)
    rsh = r0 * (k + 1) / (k - 1)
    rse = r0 * (k * k - 1) / (2 * k)
    m1 = (1, 0, 1 / rsh, 1)
    return mul(mul(m1, (1, rse, 0, 1)), m1)


def chain_delivery(f, z_gate, ra, c, pad_db, p_src=5.0):
    m = bridged_t_abcd(f, ra, c) if ra > 0 else (1, 0, 0, 1)
    m = mul(m, pad_abcd(pad_db))
    zl = 4 * z_gate
    a, b, cc, d = m
    zin = (a * zl + b) / (cc * zl + d)
    vs = math.sqrt(8 * 50 * p_src)
    v1 = vs * zin / (zin + 50)
    i1 = v1 / zin
    det = a * d - b * cc
    v2 = (d * v1 - b * i1) / det
    i2 = (-cc * v1 + a * i1) / det
    p_load = 0.5 * (v2 * i2.conjugate()).real
    gam = abs((zin - 50) / (zin + 50))
    return p_load, (1 + gam) / (1 - gam)


def solve3(a, b):
    """3x3 karmasik dogrusal sistem (Gauss)."""
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for i in range(3):
        p = max(range(i, 3), key=lambda r: abs(m[r][i]))
        m[i], m[p] = m[p], m[i]
        for r in range(3):
            if r != i:
                k = m[r][i] / m[i][i]
                m[r] = [m[r][j] - k * m[i][j] for j in range(4)]
    return [m[i][3] / m[i][i] for i in range(3)]


def eq_element_power(f, zl, ra, c, p_src, r0=50.0):
    """Kopru-T eleman guclari: kaynak (50 ohm, p_src), dugum 1 giris, 2 cikis (yuk zl), 3 orta."""
    w = 2 * math.pi * f * 1e6
    yc = 1j * w * c
    ya = 1 / ra
    zb = r0 ** 2 / ra + 1j * w * c * r0 ** 2       # Rb + jwL
    g0, gs, gl, gb = 1 / r0, 1 / r0, 1 / zl, 1 / zb
    y = [[gs + g0 + ya + yc, -(ya + yc), -g0],
         [-(ya + yc), g0 + ya + yc + gl, -g0],
         [-g0, -g0, 2 * g0 + gb]]
    vs = math.sqrt(8 * r0 * p_src)
    v1, v2, v3 = solve3(y, [vs * gs, 0, 0])
    p = lambda v, r: 0.5 * abs(v) ** 2 / r
    ib = v3 / zb
    return {"51R giris": p(v1 - v3, r0), "51R cikis": p(v3 - v2, r0), "Ra": p(v1 - v2, ra),
            "Rb": 0.5 * abs(ib) ** 2 * (r0 ** 2 / ra)}


def main():
    print(__doc__)
    print("=" * 90)
    print("1. GUC KATI: doyma ve hedef calisma noktasi (13,8 V, 2 x IRF540N)")
    print("=" * 90)
    for nsec, tgt in ((3, 45), (4, 65)):
        rdd, ipk_s, p_t2_s = pa_sat(nsec)
        p_conn_s = p_t2_s * 10 ** (-0.5 / 10)
        eta = 0.58 if nsec == 3 else 0.55
        print(f"N={nsec}: Rdd {rdd:.2f} ohm, doyma: T2 {p_t2_s:.0f} W, konnektor ~{p_conn_s:.0f} W, "
              f"Ipk/MOS {ipk_s:.1f} A. Nominal {tgt} W ({10*math.log10(p_conn_s/tgt):.1f} dB geri)")
        p_t2 = tgt * 10 ** (0.5 / 10)
        heat = p_t2 / eta - p_t2
        for mode, e, duty in (("FT8/CW tasiyici", eta, 1.0), ("FT8 ortalama (~%45 TX)", eta, 0.45),
                              ("SSB (ortalama ~%25 PEP)", 0.40, 0.25)):
            pdc = p_t2 / e
            h = pdc - p_t2
            print(f"   {mode:24s}: eta {e:.2f} [V], Pdc {pdc:5.0f} W, Idc {pdc/13.6:4.1f} A, "
                  f"isi tepe {h:4.0f} W, ortalama {h*duty:4.0f} W, MOS basina tepe {h/2:4.1f} W")
        for rins in (0.4, 0.8):
            dtj = heat / 2 * (1.15 + rins)
            print(f"   Tj - Tsogutucu (yalitkan {rins} K/W): {dtj:.0f} K -> Tj <= 110 C icin sogutucu <= {110-dtj:.0f} C")
        tamb, ths = 35, 70
        print(f"   Sogutucu Rsa (ic ortam {tamb} C, sogutucu <= {ths} C): surekli tasiyici {(ths-tamb)/(heat+3):.2f} K/W, "
              f"FT8 ortalama {(ths-tamb)/(heat*0.45+2):.2f} K/W")

    print("\n" + "=" * 90)
    print("2. SURUS: gerekli giris gucu ve sabit kopru-T ekolayzer (QMX+ 5 W [V])")
    print("=" * 90)
    for nsec, tgt in ((3, 45), (4, 65)):
        rows, vg, ipk = drive_model(nsec, tgt)
        print(f"N={nsec}, hedef {tgt} W: gate salinimi {vg:.2f} V tepe/taraf, Ipk {ipk:.1f} A")

        def eq_cost(q):
            ra, c = q
            if ra <= 1 or c <= 0:
                return 1e9
            cst = 0
            for name, f, z, preq in rows:
                pdel, swr = chain_delivery(f, z, ra, c * 1e-12, 0)
                cst += (math.log(pdel / preq / 1.15)) ** 2 * 10 + max(0, swr - 1.5) ** 2 * 5
            return cst
        best, _ = L.nelder_mead(eq_cost, [80.0, 300.0], 0.3, 600)
        ra, c = best
        print(f"   Ekolayzer: Ra {ra:.0f} ohm || C {c:.0f} pF; sont kol Rb {2500/ra:.1f} ohm + L {c*1e-12*2500*1e6:.2f} uH; 2 x 51 ohm")
        print(f"   {'bant':>5} {'Pgerek':>7} | ekol. 0 dB: {'teslim':>6} {'oran':>5} {'SWR':>4} | ekol.+3 dB: {'oran':>5} {'SWR':>4} | ekolayzersiz: {'oran':>5} {'SWR':>4}")
        pmax = 0
        for name, f, z, preq in rows:
            p0, s0 = chain_delivery(f, z, ra, c * 1e-12, 0)
            p3, s3 = chain_delivery(f, z, ra, c * 1e-12, 3)
            pn, sn = chain_delivery(f, z, 0, 0, 0)
            pmax = max(pmax, 5.0 - p0)
            print(f"   {name:>5} {preq:6.2f}W | {p0:13.2f}W {p0/preq:5.2f} {s0:4.1f} | {p3/preq:11.2f} {s3:4.1f} | {pn/preq:13.2f} {sn:4.1f}")
        print(f"   Ekolayzer + yansima kaybi en fazla ~{pmax:.1f} W (QMX+ 7 W'ta x1,4)")
        # eleman bazinda guc (7 W QMX+ en kotu [V]); E serisine yuvarlanmis degerlerle
        ra_e, c_e = (150.0, 150e-12) if nsec == 3 else (91.0, 270e-12)
        worst = {}
        for name, f, z, preq in rows:
            for k, v in eq_element_power(f, 4 * z, ra_e, c_e, 7.0).items():
                worst[k] = max(worst.get(k, 0), v)
        print(f"   E serisi: Ra {ra_e:.0f} ohm, C {c_e*1e12:.0f} pF, Rb {2500/ra_e:.1f}, L {c_e*2500*1e6:.2f} uH -> "
              f"7 W girişte en kotu guc: " + ", ".join(f"{k} {v:.2f} W" for k, v in worst.items()))

    print("\n" + "=" * 90)
    print("3. LPF GRUPLAMA SECENEKLERI (eliptik; hedef RL>=20 dB, H2>=50 dB, H3-5>=60 dB)")
    print("=" * 90)
    L.RL_MIN = 20.0
    designs = {}
    for gname, groups in GROUPINGS.items():
        print(f"\n{gname}")
        print(f"  {'grup (alt sinirlar)':26s} {'RL':>5} {'kayip':>6} {'H2':>5} {'H3':>5} {'H4':>5} {'H5':>5} | MC%5: {'RL':>5} {'H2':>5} {'H3+':>5}")
        designs[gname] = []
        for bands in groups:
            sp, c1p, c3p = design_group(bands)
            rl, il, att = L.metrics(sp, bands)
            m = mc(sp, bands)
            lbl = "+".join(f"{lo:g}" for lo, _ in bands) + " MHz"
            print(f"  {lbl:26s} {rl:5.1f} {il:6.2f} {att[2]:5.1f} {att[3]:5.1f} {att[4]:5.1f} {att[5]:5.1f} | "
                  f"{m[0]:9.1f} {m[1]:5.1f} {m[2]:5.1f}")
            designs[gname].append((bands, sp, c1p, c3p))

    for gsel in ("G5 (5 filtre / 4 role)",):
      print("\n" + "=" * 90)
      print(f"4. {gsel}: DEGERLER, ZORLANMA, CEKIRDEK VE HAVA BOBINI SECENEKLERI (50 W / 70 W surekli)")
      print("=" * 90)
      print("dT = (P_mW / A_cm2)^0.833 (Micrometals); P = I^2 X / Q, Q = 150 toroid / 200 hava [V]. B: Amidon orani [V].")
      print("Hedef: dT <= 40 K (Micrometals tasarim olcutu), B orani <= 1,0. '*' = tek katta sigmaz.")
      for bands, sp, c1p, c3p in designs[gsel]:
        mix = "-2" if max(h for _, h in bands) < 16 else "-6"
        lbl = "+".join(f"{lo:g}" for lo, _ in bands)
        print(f"\n[{lbl} MHz] C1/C7 {'+'.join(map(str, c1p))}p, C3/C5 {'+'.join(map(str, c3p))}p, "
              f"L1/L3 {sp[2]:.3f} uH || {sp[4]}p, L2 {sp[3]:.3f} uH || {sp[5]}p ({mix})")
        for pw in (50, 70):
            st = inductor_stress(sp, bands, pw)
            print(f"  {pw} W: sont C maks {st['C'][0]:.0f} Vrms / {st['C'][1]:.2f} Arms, notch C maks {st['Cn']:.2f} Arms")
            for k, lname, l_uh in ((1, "L1/L3", sp[2]), (3, "L2", sp[3])):
                v, i, f = st[k]
                rows = core_eval(l_uh, v, i, f, mix)
                txt = " | ".join(f"{r[0]} {r[1]:.0f}T B{r[3]:.2f} dT{r[5]:.0f}{'' if r[2] else '*'}" for r in rows)
                print(f"    {lname} {v:.0f}V {i:.2f}A @{f:g}: {txt}")
                ac = air_coil(l_uh, i, f)
                print("      hava: " + " | ".join(f"d{r[0]:.0f}mm {r[1]:.1f}T L{r[2]:.0f}mm {r[3]:.2f}W dT{r[4]:.0f}" for r in ac))

    print("\n" + "=" * 90)
    print("5. ROLE KONTAK AKIMI (G5V-2: 2 A tasima [V])")
    for pw in (50, 70):
        i = math.sqrt(pw / 50)
        print(f"  {pw} W: hat {i:.2f} A rms; SWR 2,5 (|G| 0,43) en kotu {i*1.43:.2f} A; SWR 3 {i*1.5:.2f} A")


if __name__ == "__main__":
    main()
