"""LPF bolgesini (toroid + kondansator alani) karttan hesaplar ve bolgeden gecen yabanci aglari listeler.
Yabanci ag: bolgede pedi olmayan ama yolu/viasi bolgeye giren ag (GND haric).
Kullanim: python.exe lpf_analiz.py kart.kicad_pcb
el_yol.py lpf_rect / yerli_aglar'i yasak bolge icin kullanir.
"""
import math
import re
import sys

import pcbnew

T = pcbnew.ToMM


def lpf_rect(board, pay=1.0):
    """LPF toroidleri (Lr0i) ve kondansatorleri (Crnn, r=1..6) govde kutularinin birlesimi + pay (mm)."""
    xs0, ys0, xs1, ys1 = [], [], [], []
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        if re.match(r"L[1-6]0\d$", ref) or re.match(r"C[1-6]\d\d$", ref):
            b = fp.GetBoundingBox(False)
            xs0.append(T(b.GetX()))
            ys0.append(T(b.GetY()))
            xs1.append(T(b.GetRight()))
            ys1.append(T(b.GetBottom()))
    return min(xs0) - pay, min(ys0) - pay, max(xs1) + pay, max(ys1) + pay


def icinde(r, x, y):
    return r[0] <= x <= r[2] and r[1] <= y <= r[3]


def seg_rect(r, x0, y0, x1, y1):
    n = max(1, int(math.hypot(x1 - x0, y1 - y0) / 0.2))
    return sum(1 for k in range(n + 1) if icinde(r, x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n)) * \
        (math.hypot(x1 - x0, y1 - y0) / (n + 1))


def yerli_aglar(board, r):
    return {p.GetNetname() for p in board.GetPads()
            if p.GetNetCode() > 0 and icinde(r, T(p.GetPosition().x), T(p.GetPosition().y))}


if __name__ == "__main__":
    b = pcbnew.LoadBoard(sys.argv[1])
    r = lpf_rect(b)
    print(f"LPF bolgesi: x {r[0]:.1f}..{r[2]:.1f}, y {r[1]:.1f}..{r[3]:.1f}")
    yerli = yerli_aglar(b, r)
    print("bolgede pedi olan aglar:", len(yerli), ",".join(sorted(yerli)))
    ic = {}
    for t in b.GetTracks():
        n = t.GetNetname()
        if n in yerli or n == "GND" or t.GetNetCode() == 0:
            continue
        if t.Type() == pcbnew.PCB_VIA_T:
            if icinde(r, T(t.GetPosition().x), T(t.GetPosition().y)):
                ic.setdefault(n, [0.0, 0])[1] += 1
        else:
            ln = seg_rect(r, T(t.GetStart().x), T(t.GetStart().y), T(t.GetEnd().x), T(t.GetEnd().y))
            if ln > 0:
                ic.setdefault(n, [0.0, 0])[0] += ln
    for n, (ln, v) in sorted(ic.items(), key=lambda kv: -kv[1][0]):
        print(f"  {n:<16} bolge ici {ln:6.1f} mm, {v} via")
    print("YABANCI:", ",".join(sorted(ic)))
