"""Birbirini soken ag kumesini (sokme dongusu) cozer: kumenin tum yollari silinir, sonra aglar SOKMEDEN
(sert engellerle) farkli siralarda cizilir; hepsi baglanan siralardan en kisa toplam boylusu karta yazilir.
Her deneme ayri el_yol sureci, kartin kopyasinda (yanina ayni adli .kicad_pro kopyalanir).
Kullanim: python.exe sira_dene.py kart.kicad_pcb AG1,AG2,AG3
"""
import itertools
import os
import re
import shutil
import subprocess
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
KART = sys.argv[1]
NETS = [n for n in sys.argv[2].split(",") if n]
kok = os.path.splitext(KART)[0]
TABAN, DENE = kok + "_sira_taban.kicad_pcb", kok + "_sira_dene.kicad_pcb"
for yol in (TABAN, DENE):
    shutil.copy(kok + ".kicad_pro", os.path.splitext(yol)[0] + ".kicad_pro")

b = pcbnew.LoadBoard(KART)
sil = [t for t in b.GetTracks() if t.GetNetname() in NETS]
for t in sil:
    b.Remove(t)
pcbnew.SaveBoard(TABAN, b)
del b
print(f"{len(sil)} oge silindi ({','.join(NETS)})", flush=True)

en_iyi = None
# --sabit: yalniz verilen sira (en kisa toplam, duyarli bir agi uzun/ince yola itebiliyor: BIAS_GATE 52,9 mm 0,2 mm)
siralar = [tuple(NETS)] if "--sabit" in sys.argv else itertools.permutations(NETS)
for sira in siralar:
    shutil.copy(TABAN, DENE)
    r = subprocess.run([sys.executable, os.path.join(HERE, "el_yol.py"), DENE, ",".join(sira), "F,In2,B"],
                       capture_output=True, text=True, timeout=1500)
    out = r.stdout
    hata = out.count("BAGLANAMADI") + (1 if r.returncode else 0)
    boy = sum(float(m) for m in re.findall(r"\) ([\d.]+) mm,", out))
    print(f"  sira {'>'.join(sira)}: baglanamayan {hata}, yeni yol {boy:.1f} mm", flush=True)
    if hata == 0 and (en_iyi is None or boy < en_iyi[0]):
        en_iyi = (boy, sira, out)
        shutil.copy(DENE, KART)
if en_iyi:
    print(f"SECILEN: {'>'.join(en_iyi[1])} ({en_iyi[0]:.1f} mm)\n{en_iyi[2].strip()}")
else:
    shutil.copy(TABAN, KART)
    print("HICBIR SIRA TUTMADI: kart kume silinmis halde birakildi (taban)")
