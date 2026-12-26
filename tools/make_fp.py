"""MiniPA70 Rev2 ozel footprint ureticisi (minipa70.pretty).

Kullanim: python -I make_fp.py <minipa70.pretty klasoru>
Olculer parca katalog nominalidir [V]; prototipte gercek parca ile kontrol edilmeli.
"""
import sys
from pathlib import Path

OUT = Path(sys.argv[1])


def rect(x1, y1, x2, y2, layer, w, dash=False):
    t = "dash" if dash else "default"
    return (f'\t(fp_rect\n\t\t(start {x1} {y1})\n\t\t(end {x2} {y2})\n\t\t(stroke\n\t\t\t(width {w})\n'
            f'\t\t\t(type {t})\n\t\t)\n\t\t(fill none)\n\t\t(layer "{layer}")\n\t)\n')


def pad(num, x, y, size, drill, shape="circle"):
    return (f'\t(pad "{num}" thru_hole {shape}\n\t\t(at {x} {y})\n\t\t(size {size} {size})\n'
            f'\t\t(drill {drill})\n\t\t(layers "*.Cu" "*.Mask")\n\t)\n')


def text(s, x, y, layer, size=0.8):
    return (f'\t(fp_text user "{s}"\n\t\t(at {x} {y} 0)\n\t\t(layer "{layer}")\n\t\t(effects\n\t\t\t(font\n'
            f'\t\t\t\t(size {size} {size})\n\t\t\t\t(thickness 0.12)\n\t\t\t)\n\t\t)\n\t)\n')


def dot(x, y, r=0.4, layer="F.SilkS"):
    """Dolu daire (sargi faz noktasi)."""
    return (f'\t(fp_circle\n\t\t(center {x} {y})\n\t\t(end {x + r} {y})\n\t\t(stroke\n\t\t\t(width 0.1)\n'
            f'\t\t\t(type solid)\n\t\t)\n\t\t(fill solid)\n\t\t(layer "{layer}")\n\t)\n')


def footprint(name, descr, tags, crt, silk, fab, notes, pads, extra=""):
    s = (f'(footprint "{name}"\n\t(version 20240108)\n\t(generator "pcbnew")\n\t(layer "F.Cu")\n'
         f'\t(descr "{descr}")\n\t(tags "{tags}")\n'
         f'\t(property "Reference" "REF**"\n\t\t(at 0 {crt[1] - 1.5} 0)\n\t\t(layer "F.SilkS")\n\t\t(effects\n\t\t\t(font\n'
         f'\t\t\t\t(size 1 1)\n\t\t\t\t(thickness 0.15)\n\t\t\t)\n\t\t)\n\t)\n'
         f'\t(property "Value" "{name}"\n\t\t(at 0 {crt[3] + 1.5} 0)\n\t\t(layer "F.Fab")\n\t\t(effects\n\t\t\t(font\n'
         f'\t\t\t\t(size 1 1)\n\t\t\t\t(thickness 0.15)\n\t\t\t)\n\t\t)\n\t)\n\t(attr through_hole)\n')
    s += rect(*crt, "F.CrtYd", 0.05)
    s += rect(*silk, "F.SilkS", 0.12)
    for f in fab:
        s += rect(*f, "F.Fab", 0.1, dash=True)
    for n in notes:
        s += text(*n)
    for p in pads:
        s += pad(*p)
    s += extra
    s += ")\n"
    (OUT / f"{name}.kicad_mod").write_text(s, encoding="utf-8")
    print("yazildi", name, len(pads), "ped")


# T1: BN43-202 (~13.3 x 14 x 7.5 mm) yatik. Primer 1-2 bir uc, sekonder 3 (GA) 4 (CT) 5 (GB) diger uc.
footprint("BN43-202_T1_2T_1TCT_Yatik",
          "T1 giris trafosu: Fair-Rite BN43-202 (ikiz delik, ~13.3 x 14 x 7.5 mm) yatik. Pad 1-2 primer (2 tur), 3-4-5 sekonder (1 tur orta uclu). Govde karta yapistirilir.",
          "transformer binocular BN43-202 MiniPA70",
          (-11.5, -8.5, 11.5, 8.5), (-7, -7.5, 7, 7.5), [(-6.7, -7, 6.7, 7)], [("BN43-202", 0, 0, "F.Fab")],
          [(1, -9.5, -2.54, 2.0, 1.0), (2, -9.5, 2.54, 2.0, 1.0),
           (3, 9.5, -3.81, 2.0, 1.0), (4, 9.5, 0, 2.0, 1.0), (5, 9.5, 3.81, 2.0, 1.0)])

# T2: iki yigin x 2 FT82-43 (OD 21, h 2x6.35) yan yana, delik eksenleri karta paralel (yatik).
footprint("T2_Binokuler_2x2_FT82_Yatik",
          "T2 cikis trafosu: 2 yigin x 2 adet FT82-43 yan yana binokuler (~42 x 13 x 21 mm). 1 tur orta uclu primer (boru veya 2.5 mm2 tel), N tur sekonder. Pad 1 DA, 2 CT, 3 DB, 4 cikis, 5 toprak. Eski kartin tup trafosu da oturabilsin diye pad araliklari genis.",
          "transformer binocular FT82 push-pull output MiniPA70",
          (-14, -23, 14, 23), (-8, -22, 8, 22), [(-6.5, -21.5, 6.5, -0.5), (-6.5, 0.5, 6.5, 21.5)],
          [("2xFT82", 0, -11, "F.Fab"), ("2xFT82", 0, 11, "F.Fab")],
          [(1, -11, -10.5, 4.0, 2.6), (3, -11, 10.5, 4.0, 2.6), (2, 11, 0, 4.0, 2.6),
           (4, -11, -3.5, 2.5, 1.3), (5, -11, 3.5, 2.5, 1.3)])

# T3/T4: FT82-43 dik (sargiyla ~23 x 9 mm). Pad 1-2 bir sargi, 3-4 diger sargi.
# Faz noktalari (HATA_DEFTERI E5): KiCad'in Transformer_1P_1S sembolunde nokta yok, kuplor yonu sargi yonune
# bagli. Kabul: pad 1 ve pad 3 ayni faz (akim pad 1'e girerken pad 3'ten cikar). Bu kabulle semada D11 (CPL_F)
# ileri, D12 (CPL_R) yansiyan dalgayi olcer [H]. Serigrafi noktalari pad 1 ve pad 3'un yaninda.
footprint("FT82_Dikey_Kuplor_4Pin",
          "Kuplor trafosu T3/T4: FT82-43 dik (sargiyla ~23 x 9 mm). Pad 1-2: 1 turluk hat (T3) veya 48 tur (T4); pad 3-4: diger sargi. Faz: pad 1 ve pad 3 ayni uc (serigrafi noktasi).",
          "toroid FT82 coupler tandem MiniPA70",
          (-12.5, -5.5, 12.5, 5.5), (-12, -5, 12, 5), [(-10.5, -3.5, 10.5, 3.5)], [("FT82", 0, 0, "F.Fab")],
          [(1, -6.35, -2.54, 2.2, 1.3), (2, 6.35, -2.54, 2.2, 1.3), (3, -3.81, 2.54, 1.8, 0.9), (4, 3.81, 2.54, 1.8, 0.9)],
          extra=dot(-8.4, -2.54) + dot(-5.6, 2.54))

# L1: besleme soku, T130-2 veya eski sok, dik. DC 6.4 A, 1.5 mm tel.
footprint("Sok_T130_Dikey_2Pin",
          "L1 drain besleme soku: T130-2 (OD 33, h 11.1) dik veya eski kartin soku. 1.5 mm2 tel icin 2.0 mm delik.",
          "choke toroid T130 MiniPA70",
          (-18, -8, 18, 8), (-17.5, -7.5, 17.5, 7.5), [(-16.5, -6.5, 16.5, 6.5)], [("T130", 0, 0, "F.Fab")],
          [(1, -7.62, 0, 3.5, 2.0), (2, 7.62, 0, 3.5, 2.0)])

# J1 / J2: sase BNC'den gelen kisa RG-316 koaks (orta iletken ped 1, orgu ped 2).
footprint("Koaks_Pigtail_RG316",
          "Sase tipi BNC/SO-239 icin kisa RG-316 koaks baglantisi: ped 1 orta iletken (1.0 mm delik), ped 2 orgu (1.8 mm delik, genis toprak pedi). Orgu en kisa yoldan toprak duzlemine.",
          "coax pigtail RG316 BNC MiniPA70",
          (-4.5, -3.5, 4.5, 3.5), (-4, -3, 4, 3), [(-3.5, -2.5, 3.5, 2.5)], [("koaks", 0, 2, "F.Fab", 0.6)],
          [(1, -1.9, 0, 2.0, 1.0), (2, 1.9, 0, 3.2, 1.8)])

# LE1 / LC1: hava bobini (cap 6-8 mm, ~10 mm boy) veya 0R tel kopru.
footprint("HavaBobini_P12.7_2Pin",
          "Hava cekirdekli bobin (cap 6-8 mm, boy <= 11 mm, 1 mm tel) veya 0 ohm tel kopru. Pad araligi 12.7 mm.",
          "air coil inductor jumper MiniPA70",
          (-8.5, -5, 8.5, 5), (-8, -4.5, 8, 4.5), [(-5.5, -4, 5.5, 4)], [("hava", 0, 0, "F.Fab")],
          [(1, -6.35, 0, 2.2, 1.3), (2, 6.35, 0, 2.2, 1.3)])
