"""Karttan (kicad_pcb) dizgi firmasina verilecek taslak BOM'u uretir.

Kullanim: python -I bom_uret.py <kart.kicad_pcb> <cikis.csv> [<netlist.net>]
(netlist verilirse degerler oradan tam alinir; kartta 40 karakterde kesik olabiliyor)

Neden karttan: semadaki R6B, RE1B gibi harf ekli referanslari kicad-cli BOM'u "R6B?" diye yaziyor;
yerlesim dosyasi (CPL) ise karttan "R6B" diye cikiyor. Ikisi ayni kaynaktan gelsin diye BOM karttan
uretilir. Sema ile kart DRC parity kontroluyle tutarli tutulur.

Sutunlar: Adet; Deger; Ozellik (dizgi firmasina sart); Kilif; Montaj; Referanslar.
Montaj sinifi:
  SMD dizgi      : firma dizer.
  THT dizgi      : firma lehimleyebilir (ya da kullanici elle).
  Elle (sarim)   : kullanici sarar ve takar (toroidler, trafolar, hava bobinleri).
  Elle (kutu)    : kutuya vidalandiktan sonra lehimlenir (MOSFET'ler, BD139). Firma TAKMAZ.
  Elle (yerel parca): BNC (direnc.net DSTK22917); kullanici temin eder ve lehimler.
Ozellik sutunu kural tabanlidir; MPN dizgi firmasinin stoguna gore netlesecek (uydurma MPN yok).
"""
import csv
import re
import sys
from collections import OrderedDict

import pcbnew

SARIM = re.compile(r"^(L\d+|LE\d+|LC\d+|LF\d+|T\d+)$")
KUTU = {"Q4", "Q6", "Q9"}
A9 = {"J1", "J2"}


def ref_key(r):
    m = re.match(r"([A-Z]+)(\d+)(.*)", r)
    return (m.group(1), int(m.group(2)), m.group(3)) if m else (r, 0, "")


OZEL = {
    "J3": "AMASS XT60PW-F: 90 derece PCB tipi, DISI (kablodaki erkek XT60 buna takilir). Erkek (-M) TAKILMAZ: ayna footprint, kutup ters olur",
    "J4": "CUI SJ1-3523N, 3,5 mm stereo, yatay PCB (footprint bu parcaya gore; muadil sorulmadan kullanilmaz)",
    "U2": "INA180A1IDBVR (20 V/V). A2/A3/A4 DEGIL: asiri akim esigi buna gore (sembol adi A2, deger A1)",
    "U10": "TL431 SOT-23: ped 3 = ANOT olan tip (ornek TL431AIDBZR); pin sirasi ureticiye gore degisir",
    "F1": "15 A ATO bicak sigorta (kutusu Littelfuse/Pudenz 2 pin); kaynak kisa devre akimi >= 60 A olmali",
    "J1": "direnc.net DSTK22917 BNC disi sag acili PCB panel (kullanici temin eder; pul ve somun DAHIL DEGIL, M12x0.75 somun + pul ayrica)",
    "J2": "direnc.net DSTK22917 BNC disi sag acili PCB panel (kullanici temin eder; pul ve somun DAHIL DEGIL, M12x0.75 somun + pul ayrica)",
}


def ozellik(ref, val, fp):
    if ref in OZEL:
        return OZEL[ref]
    v = val.lower()
    if ref.startswith("C"):
        if "C0G" in val and "1210" not in fp:
            return "C0G/NP0 50 V %5"
        if "X5R" in val:
            return "X5R en az 10 V"
        if "100V" in val:
            return "X7R en az 100 V"
        if "1210" in fp and re.match(r"^\d+p\d", v):      # 4p7, 5p6, 6p8: LPF ince ayar (N3, 25 Ara.)
            return "C0G/NP0, en az 500 V, +-0,25 pF (C), 1210. Bulunamazsa DNP birakilabilir (dugumun %2-5'i)"
        if "1210" in fp:
            return "C0G/NP0, en az 500 V (630 V tercih), %5, 1210. 50 V KULLANILAMAZ"
        if re.match(r"^[\d.]+p", v):
            return "C0G/NP0 50 V %5"
        if "1206" in fp:
            return "X7R en az 100 V"
        return "X7R 50 V"
    if ref.startswith("EC"):
        return "Elektrolitik; gerilim ve ozellik degerde yazili"
    if ref.startswith("R"):
        if "Shunt" in fp:
            return "4 uclu 5 mOhm %1 3 W (Kelvin)"
        if "2512" in fp and "2W" in val:
            return "%1 (ya da %5), 2 W anma 2512 (A7: ~0,6-0,8 W harciyor)"
        if "2512" in fp:
            return "%1 (ya da %5), 1 W 2512, kalin film"
        if "1206" in fp:
            return "%1 0,25 W"
        if "0805" in fp:
            return "%1 0,125 W"
    if ref.startswith("K"):
        return "Omron G5V-2-DC12 ya da pin uyumlu 12 V DPDT (muadil kullaniciya sorulacak)"
    return ""


def montaj(ref, fp_obj):
    if ref in KUTU:
        return "Elle (kutu)"
    if ref in A9:
        return "Elle (yerel parca)"
    if SARIM.match(ref):
        return "Elle (sarim)"
    if fp_obj.GetAttributes() & pcbnew.FP_SMD:
        return "SMD dizgi"
    return "THT dizgi"


def tam_degerler(net_yolu):
    """Kartta deger alani 40 karakterde kesik olabiliyor; tam degeri netlistten al."""
    s = open(net_yolu, encoding="utf-8").read()
    return dict(re.findall(r'\(comp\s*\(ref "([^"]+)"\)\s*\(value "([^"]*)"\)', s))


def main():
    b = pcbnew.LoadBoard(sys.argv[1])
    tam = tam_degerler(sys.argv[3]) if len(sys.argv) > 3 else {}
    gruplar = OrderedDict()
    for f in b.Footprints():
        ref = f.GetReference()
        if f.GetAttributes() & pcbnew.FP_EXCLUDE_FROM_BOM or re.match(r"^H\d+$", ref) or f.IsDNP():
            continue
        val = tam.get(ref, f.GetValue())
        fp = str(f.GetFPID().GetLibItemName())
        m = montaj(ref, f)
        gruplar.setdefault((val, fp, m), []).append(ref)
    satirlar = []
    for (val, fp, m), refs in gruplar.items():
        refs.sort(key=ref_key)
        satirlar.append([len(refs), val, ozellik(refs[0], val, fp), fp, m, " ".join(refs)])
    sira = {"SMD dizgi": 0, "THT dizgi": 1, "Elle (sarim)": 2, "Elle (kutu)": 3, "Elle (yerel parca)": 4}
    satirlar.sort(key=lambda s: (sira[s[4]], ref_key(s[5].split()[0])))
    with open(sys.argv[2], "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(["Adet", "Deger", "Ozellik", "Kilif", "Montaj", "Referanslar"])
        w.writerows(satirlar)
    toplam = {}
    for s in satirlar:
        toplam[s[4]] = toplam.get(s[4], 0) + s[0]
    print("satir", len(satirlar), "parca", sum(toplam.values()), toplam)


main()
