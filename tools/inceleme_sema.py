"""Uretim oncesi RF incelemesi (25 Ara. 2026, iki ajan) sema duzeltmeleri.

Kullanim: python -I inceleme_sema.py <minipa70_rev2.kicad_sch>
Yapilanlar (bulgu kimlikleri inceleme raporundan; HATA_DEFTERI bolum G):
  A1  K3 3 dB pad iki kutuplu anahtarlama: pad tam guc konumunda iki ucundan da ayrilir.
      K3.8 -> PAD_BYP, K3.9 -> PAD_BYP, K3.11 -> PAD_OUT, K3.13 -> P1_OUT; R14/R14B.2 ve R15.1 -> PAD_OUT.
  A2  Q1 RX'te kapanmiyordu: R1 10k -> 1k, R35 47k -> 22k.
  A3  Asiri akim esigi 20 A -> ~11,9 A: R56 2k -> 10k, R57 8k2 -> 9k1; F1 20 A -> 15 A.
  A7  R4/R5 ve RE1..RE1D 2 W 2512 (deger alani).
  A8  EC4 100u -> 22u 16V (bias acilma/kapanma suresi).
  A9  C32 100n -> 10u (TL431 kararlilik bolgesi disi).
  A10 D20 1N4148W -> 1N5819HW (ayni SOD-123).
  A11 I_SENSE -> 1k + 100n -> U9.4 (I_SENSE_F); SR_LATCH 10k asagi cekme; J4 uclarina 1n RF baypas.
  B4  T2_CT'ye ek 100n + 1u (100 V X7R).   B6  FWD_ADC / REV_ADC 10n.   B8  Q10 baz-GND 10n.
  A6  T2 cikisina (AMP_OUT) DNP 1210 C0G kompanzasyon pedi.
  B10 U2 sembolu INA180A2 -> INA180A1 (deger zaten A1, 20 V/V).
Yeni semboller A1 kagidinin altina (y 565) etiketlerle eklenir; baglanti yalniz etiketle.
"""
import re
import sys
import uuid
from pathlib import Path

P = Path(sys.argv[1])
s = P.read_text(encoding="utf-8")


def u():
    return str(uuid.uuid4())


def blok(ref):
    k = s.find(f'(property "Reference" "{ref}"')
    if k < 0:
        raise SystemExit(f"{ref} yok")
    a = s.rfind("\n\t(symbol\n", 0, k) + 1
    d, i = 0, a
    while True:
        c = s[i]
        if c == "(":
            d += 1
        elif c == ")":
            d -= 1
            if d == 0:
                return a, i + 1
        i += 1


def deger(ref, yeni):
    global s
    a, b = blok(ref)
    bl = s[a:b]
    bl2, n = re.subn(r'(\(property "Value" )"[^"]*"', lambda m: m.group(1) + '"' + yeni + '"', bl, count=1)
    assert n == 1, ref
    s = s[:a] + bl2 + s[b:]
    print("deger", ref, "->", yeni)


def etiket_ad(eski, x, y, yeni):
    global s
    pat = re.compile(r'\(label "' + re.escape(eski) + r'"\s*\(at ' + re.escape(x) + r" " + re.escape(y) + r" ")
    s, n = pat.subn('(label "' + yeni + '"\n\t\t(at ' + x + " " + y + " ", s)
    assert n == 1, (eski, x, y, n)
    print("etiket", eski, x, y, "->", yeni)


def nc_sil(x, y):
    global s
    pat = re.compile(r'\n\t\(no_connect\n\t\t\(at ' + re.escape(x) + " " + re.escape(y) + r'\)\n\t\t\(uuid "[^"]+"\)\n\t\)')
    s, n = pat.subn("", s)
    assert n == 1, (x, y, n)
    print("no_connect silindi", x, y)


def etiket_txt(ad, x, y, ust):
    aci, just = ("90", "left bottom") if ust else ("270", "right bottom")
    return (f'\n\t(label "{ad}"\n\t\t(at {x} {y} {aci})\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n'
            f'\t\t\t)\n\t\t\t(justify {just})\n\t\t)\n\t\t(uuid "{u()}")\n\t)')


ekler = []


def ekle(sablon, ref, val, fp, x, y, net1, net2, dnp=False):
    a, b = blok(sablon)
    bl = s[a:b]
    m = re.search(r"\(at ([\d\.\-]+) ([\d\.\-]+) ([\d\.\-]+)\)", bl)
    x0, y0 = float(m.group(1)), float(m.group(2))
    dx, dy = x - x0, y - y0

    def kay(mm):
        return f"(at {float(mm.group(1)) + dx:.2f} {float(mm.group(2)) + dy:.2f} {mm.group(3)})"
    bl = re.sub(r"\(at ([\d\.\-]+) ([\d\.\-]+) ([\d\.\-]+)\)", kay, bl)
    bl = re.sub(r'\(uuid "[^"]+"\)', lambda _: f'(uuid "{u()}")', bl)
    bl = re.sub(r'\(property "Reference" "[^"]*"', f'(property "Reference" "{ref}"', bl)
    bl = re.sub(r'\(property "Value" "[^"]*"', f'(property "Value" "{val}"', bl)
    bl = re.sub(r'\(property "Footprint" "[^"]*"', f'(property "Footprint" "{fp}"', bl)
    bl = re.sub(r'\(reference "[^"]*"\)', f'(reference "{ref}")', bl)
    if dnp:
        bl = bl.replace("(dnp no)", "(dnp yes)")
    ekler.append("\n\t" + bl)
    ekler.append(etiket_txt(net1, f"{x:.2f}", f"{y - 3.81:.2f}", True))    # pin 1 ustte
    ekler.append(etiket_txt(net2, f"{x:.2f}", f"{y + 3.81:.2f}", False))   # pin 2 altta
    print("ekle", ref, val, net1, net2)


# --- A2, A3, A7-A10 deger degisiklikleri
deger("R1", "1k (Q1 RX'te kapali, A2)")
deger("R35", "22k")
deger("R56", "10k")
deger("R57", "9k1")
deger("F1", "15A ATO")
deger("EC4", "22u 16V soft-start")
deger("C32", "10u 10V X5R (TL431)")
deger("D20", "1N5819HW L7805 ters besleme korumasi (cikis->giris)")
deger("R4", "150R 2512 2W")
deger("R5", "150R 2512 2W")
deger("RE1", "200R 2512 2W (RE1/B/C/D paralel = 50R)")
for r in ("RE1B", "RE1C", "RE1D"):
    deger(r, "200R 2512 2W")

# --- A1 K3 ikinci kutup
for x, y in (("97.79", "31.749999999999996"), ("92.71000000000001", "31.749999999999996"), ("95.25", "46.989999999999995")):
    nc_sil(x, y)
etiket_ad("P1_OUT", "87.63000000000001", "31.749999999999996", "PAD_BYP")
etiket_ad("P1_OUT", "91.44", "93.98", "PAD_OUT")
etiket_ad("P1_OUT", "104.14", "86.36", "PAD_OUT")
etiket_ad("P1_OUT", "160.02", "504.19", "PAD_OUT")
ekler.append(etiket_txt("PAD_BYP", "97.79", "31.75", True))
ekler.append(etiket_txt("PAD_OUT", "92.71", "31.75", True))
ekler.append(etiket_txt("P1_OUT", "95.25", "46.99", False))

# --- A11 I_SENSE suzgeci: U9.4 etiketi ayri aga
etiket_ad("I_SENSE", "591.82", "302.26000000000005", "I_SENSE_F")

# --- B10 INA180A2 -> INA180A1 (sembol adi; deger zaten A1)
# (INA180A2 sembol adi degistirilmedi: kutuphane kopyasiyla uyumsuzluk uyarisi veriyor; deger alani A1, BOM ozelligi A1 diyor)

# --- yeni parcalar (y 565: pin1 ustte, pin2 altta)
Y = 566.42  # 1,27 mm izgarasinda (446 x 1,27)
yeni = [
    ("C32", "C42", "1n C0G PTT RF baypas", "Capacitor_SMD:C_0805_2012Metric", "PTT_T", "GND", False),
    ("C32", "C43", "1n C0G PTT RF baypas", "Capacitor_SMD:C_0805_2012Metric", "PTT_R", "GND", False),
    ("C32", "C44", "10n FWD_ADC suzgec", "Capacitor_SMD:C_0805_2012Metric", "FWD_ADC", "GND", False),
    ("C32", "C45", "10n REV_ADC suzgec", "Capacitor_SMD:C_0805_2012Metric", "REV_ADC", "GND", False),
    ("C32", "C46", "100n 100V X7R T2_CT", "Capacitor_SMD:C_1206_3216Metric", "T2_CT", "GND", False),
    ("C32", "C47", "1u 100V X7R T2_CT", "Capacitor_SMD:C_1206_3216Metric", "T2_CT", "GND", False),
    ("C32", "C48", "10n Q10 baz", "Capacitor_SMD:C_0805_2012Metric", "Q10B", "GND", False),
    ("C32", "C49", "DNP T2 cikis kompanzasyon (C0G 500V, VNA ile)", "Capacitor_SMD:C_1210_3225Metric", "AMP_OUT", "GND", True),
    ("C32", "C50", "100n I_SENSE suzgec", "Capacitor_SMD:C_0805_2012Metric", "I_SENSE_F", "GND", False),
    ("R36", "R82", "1k I_SENSE suzgec", "Resistor_SMD:R_0805_2012Metric", "I_SENSE", "I_SENSE_F", False),
    ("R36", "R83", "10k SR_LATCH asagi cekme", "Resistor_SMD:R_0805_2012Metric", "SR_LATCH", "GND", False),
]
for i, (sab, ref, val, fp, n1, n2, dnp) in enumerate(yeni):
    ekle(sab, ref, val, fp, 30.48 + i * 15.24, Y, n1, n2, dnp)

# yeni ogeler kok seviyede sheet_instances (yoksa dosya sonu) oncesine
k = s.rfind("\n\t(sheet_instances")
if k < 0:
    k = s.rfind("\n)")
s = s[:k] + "".join(ekler) + s[k:]
P.write_text(s, encoding="utf-8")
print("kaydedildi")
