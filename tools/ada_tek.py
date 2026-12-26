"""Bagsiz GND pedlerini TEK TEK baglar, zincirleme sokme olmadan.
Her ped icin: yedek al -> el_yol GND sok (EL_YOL_ADA=ped; yalniz o adacik) -> sokulen kurbanlari sira_dene ile
SOKMEDEN yeniden ciz -> biri bile baglanamazsa yedege don (ped bagsiz kalir, raporlanir).
(Taslak 7 denemesi: tum adaciklari birden sokup kurbanlari kuyrukla onarmak 60 surecte yakinsamadi.)
Kullanim: python.exe ada_tek.py kart.kicad_pcb U8.8,U11.7,...
"""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
KART = sys.argv[1]
PEDLER = [p for p in sys.argv[2].split(",") if p]
YEDEK = os.path.splitext(KART)[0] + "_ada_yedek.kicad_pcb"
sonuc = {}
for ped in PEDLER:
    shutil.copy(KART, YEDEK)
    env = dict(os.environ, EL_YOL_ADA=ped)
    r = subprocess.run([sys.executable, os.path.join(HERE, "el_yol.py"), KART, "GND", "F,In2,B", "sok"],
                       capture_output=True, text=True, timeout=1500, env=env)
    out = r.stdout
    print(f"--- {ped}\n{out.strip()}", flush=True)
    if r.returncode or " 0 baglandi" in out:
        shutil.copy(YEDEK, KART)
        sonuc[ped] = "GND yolu bulunamadi (geri alindi)"
        continue
    kurban = sorted({v for line in out.splitlines() if line.startswith("SOKULEN:")
                     for v in line.split(":", 1)[1].strip().split(",") if v})
    if not kurban:
        sonuc[ped] = "baglandi (sokme yok)"
        continue
    arg = [sys.executable, os.path.join(HERE, "sira_dene.py"), KART, ",".join(kurban)]
    if len(kurban) > 4:
        arg.append("--sabit")          # 5! = 120 deneme cok uzun; verilen sira
    r2 = subprocess.run(arg, capture_output=True, text=True, timeout=5400)
    out2 = r2.stdout
    print("\n".join(l for l in out2.splitlines() if l.startswith(("  sira", "SECILEN", "HICBIR"))), flush=True)
    if "SECILEN" in out2 and not r2.returncode:
        sonuc[ped] = f"baglandi; kurbanlar yeniden cizildi: {','.join(kurban)}"
    else:
        shutil.copy(YEDEK, KART)
        sonuc[ped] = f"kurbanlar ({','.join(kurban)}) cizilemedi (geri alindi)"
print("=== OZET ===")
for p, s in sonuc.items():
    print(f"  {p}: {s}")
