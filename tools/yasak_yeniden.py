"""LPF bolgesinden gecen yabanci aglari yasak bolgeyle bastan cizer (HATA_DEFTERI D17).
Her ag ayri el_yol sureci (Remove sonrasi SWIG guvenilmezligi). Sokulen kurbanlar kuyruga girer:
yabanciysa 'yeniden', degilse 'sok' moduyla onarilir. Kisa (HPWL) aglar once.
Kullanim: python.exe yasak_yeniden.py kart.kicad_pcb AG1,AG2,... [en_cok_surec] [yeniden|sok]
Son arguman verilen aglarin modu: 'yeniden' (LPF'ten gecen yabanci aglar, varsayilan) ya da 'sok' (yalniz
eksik baglantiyi onar). 'sok'ta hicbir ag bastan silinmez (yanlislikla yeniden modunda BIAS_GATE/BW_A1/BASE
birbirini sokup durdu).
"""
import os
import subprocess
import sys
from collections import deque

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
KART = sys.argv[1]
YABANCI = [n for n in sys.argv[2].split(",") if n]
LIMIT = int(sys.argv[3]) if len(sys.argv) > 3 else 80
T = pcbnew.ToMM

b = pcbnew.LoadBoard(KART)


def hpwl(n):
    ps = [p.GetPosition() for p in b.GetPads() if p.GetNetname() == n]
    if not ps:
        return 0.0
    xs, ys = [T(p.x) for p in ps], [T(p.y) for p in ps]
    return max(xs) - min(xs) + max(ys) - min(ys)


q = deque(sorted(YABANCI, key=hpwl))
del b
yab = set(YABANCI) if (len(sys.argv) <= 4 or sys.argv[4] == "yeniden") else set()
durum, n_run = {}, 0
while q and n_run < LIMIT:
    n = q.popleft()
    mod = "yeniden" if n in yab else "sok"
    r = subprocess.run([sys.executable, os.path.join(HERE, "el_yol.py"), KART, n, "F,In2,B", mod],
                       capture_output=True, text=True, timeout=1500)
    n_run += 1
    out = r.stdout + (("\nHATA: " + r.stderr[-800:]) if r.returncode else "")
    print(f"--- [{n_run}] {n} ({mod})\n{out.strip()}", flush=True)
    for line in out.splitlines():
        if line.startswith("SOKULEN:"):
            for v in line.split(":", 1)[1].strip().split(","):
                if v and v not in q:
                    q.append(v)
    durum[n] = "BAGLANAMADI" if ("BAGLANAMADI" in out or r.returncode) else "tamam"
print("=== OZET ===")
for n, d in durum.items():
    print(f"  {n}: {d}")
if q:
    print("kuyrukta kalan (sinir doldu):", ",".join(q))
