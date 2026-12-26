"""MiniPA70 Rev2: netlistten PCB olusturur ve bolgelere gore ilk yerlesimi yapar.

Calistirma (KiCad'in kendi Python'u ile):
  "<KiCad>/bin/python.exe" build_pcb.py <netlist> <kicad_footprints> <proje_pretty> <cikti.kicad_pcb>

Bu bir ILK TASLAK yerlesimdir: yollar cizilmez. Buyuk parcalar elle verilen koordinatlara,
kucuk SMD parcalar kendi islev bolgelerinin altina (alt yuz) raf usulu dizilir.
Koordinat: x saga, y asagi (mm). Kart 0..W x 0..H.
"""
import re
import sys
from collections import defaultdict
from pathlib import Path

import pcbnew

NET, KDIR, PDIR, OUT = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]
# v5: LPF toroid araligi acildi (sira 13,5 -> 17 mm, sira ici 25 -> 27 mm). LPF 5 mm uzadi (DX),
# 5. sira kontrol seridine indi, kart 189 x 106 mm.
# v6 (30 Kas., kullanici: "kartı gerekirse 10mm büyüt yeter ki kart görevini düzgün bir şekilde yapabilsin"):
# LPF yasagiyla kontrol seridi (y 86..H) kapasite sinirindaydi (5-8 GND pedi baglanamadi). H 106 -> 114:
# serit 20 -> 28 mm. Serit parcalari (Nano, J6-J9) +2 mm, alt kenara dayali parcalar (IC1/IC2, D20, R63,
# alt montaj delikleri) +8 mm; Nano'nun altinda kart boyu ~7 mm'lik yol koridoru acilir.
W, H = 189.0, 114.0
SY = H - 106.0          # alt kenara dayali parcalarin kaymasi
DX = 5.0                                   # LPF'ten sonraki her sey (guc kati, giris, arka) bu kadar kayar
OFFBOARD = {"SW1", "SW2", "SW3"}          # panel butonlari (J9 ile kablolu)
GAP = 0.6

mm = pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))

txt = open(NET, encoding="utf-8").read()
comps = {}
for m in re.finditer(r'\(comp\s+\(ref "([^"]+)"\)(.*?)\n\t\t\)', txt, re.S):
    b = m.group(2)
    comps[m.group(1)] = (re.search(r'\(value "([^"]*)"\)', b).group(1),
                         re.search(r'\(footprint "([^"]*)"\)', b).group(1))
pinnet = {}
for blk in re.split(r'\n\s*\(net\s', txt)[1:]:
    nm = re.search(r'\(name "([^"]*)"\)', blk).group(1).lstrip("/")
    for r, p in re.findall(r'\(node\s+\(ref "([^"]+)"\)\s+\(pin "([^"]+)"\)', blk):
        pinnet[(r, p)] = nm

board = pcbnew.CreateEmptyBoard()
nets = {}


def net(name):
    if name not in nets:
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        nets[name] = ni
    return nets[name]


fps = {}
for ref, (val, fp) in comps.items():
    if ref in OFFBOARD:
        continue
    lib, name = fp.split(":", 1)
    libpath = str(PDIR if lib == "minipa70" else KDIR / f"{lib}.pretty")
    f = pcbnew.FootprintLoad(libpath, name)
    if f is None:
        raise SystemExit(f"footprint yuklenemedi: {ref} {fp}")
    f.SetReference(ref)
    f.SetValue(val[:40])
    board.Add(f)
    for pad in f.Pads():
        n = pinnet.get((ref, pad.GetNumber()))
        if n:
            pad.SetNet(net(n))
    fps[ref] = f


def crt_bbox(f):
    for layer in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
        try:
            ps = f.GetCourtyard(layer)
            if ps.OutlineCount():
                b = ps.BBox()
                return (pcbnew.ToMM(b.GetX()), pcbnew.ToMM(b.GetY()),
                        pcbnew.ToMM(b.GetRight()), pcbnew.ToMM(b.GetBottom()))
        except Exception:
            pass
    b = f.GetBoundingBox(False, False)
    return (pcbnew.ToMM(b.GetX()), pcbnew.ToMM(b.GetY()), pcbnew.ToMM(b.GetRight()), pcbnew.ToMM(b.GetBottom()))


placed = set()


def place(ref, x, y, rot=0, bottom=False):
    f = fps[ref]
    f.SetPosition(V(0, 0))
    f.SetOrientationDegrees(rot)
    if bottom and f.GetLayer() == pcbnew.F_Cu:
        f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    x0, y0, x1, y1 = crt_bbox(f)
    f.SetPosition(V(x - (x0 + x1) / 2, y - (y0 + y1) / 2))
    placed.add(ref)


def place_edge(ref, side, y):
    f = fps[ref]
    best = None
    for rot in (0, 90, 180, 270):
        f.SetPosition(V(0, 0))
        f.SetOrientationDegrees(rot)
        x0, y0, x1, y1 = crt_bbox(f)
        px = sum(pcbnew.ToMM(p.GetPosition().x) for p in f.Pads()) / len(f.Pads())
        py = sum(pcbnew.ToMM(p.GetPosition().y) for p in f.Pads()) / len(f.Pads())
        if side == "bottom":
            score = (y0 + y1) / 2 - py
        else:
            score = ((x0 + x1) / 2 - px) * (-1 if side == "left" else 1)
        if best is None or score > best[0]:
            best = (score, rot)
    f.SetPosition(V(0, 0))
    f.SetOrientationDegrees(best[1])
    pads_x = [pcbnew.ToMM(p.GetPosition().x) for p in f.Pads()]
    pads_y = [pcbnew.ToMM(p.GetPosition().y) for p in f.Pads()]
    if side == "bottom":                      # y parametresi burada x konumu
        dx = y - sum(pads_x) / len(pads_x)
        dy = (H - 4.5) - max(pads_y)
    else:
        dx = (4.5 - min(pads_x)) if side == "left" else ((W - 4.5) - max(pads_x))
        dy = y - sum(pads_y) / len(pads_y)
    f.SetPosition(V(dx, dy))
    placed.add(ref)


def place_rear(ref, y, face, out):
    """Arka panel konnektoru: kartin sag kisa kenarina (x = W) dayanir.

    face: footprint'in yerel y ekseninde panel/kart kenarina gelen yuzun konumu (mm).
    out : yerel eksende disari bakan yon (+1 veya -1). Govde kartta, agiz/namlu disarida kalir.
    """
    f = fps[ref]
    rot = 90 if out > 0 else 270            # yerel (0, out) -> kart (+x)
    f.SetPosition(V(0, 0))
    f.SetOrientationDegrees(rot)
    for p in f.Pads():                      # donusum kontrolu (KiCad CCW, y asagi)
        lx, ly = pcbnew.ToMM(p.GetFPRelativePosition().x), pcbnew.ToMM(p.GetFPRelativePosition().y)
        if abs(lx) + abs(ly) > 1:
            s = 1 if rot == 90 else -1
            bx, by = pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)
            if abs(bx - ly * s) > 0.01 or abs(by + lx * s) > 0.01:
                raise SystemExit(f"{ref}: donusum beklenenden farkli")
            break
    x0, y0, x1, y1 = crt_bbox(f)
    f.SetPosition(V(W - face * out, y - (y0 + y1) / 2))
    placed.add(ref)


# Arka panel = sag KISA kenar (x = W): J1 RF IN ust, J4 PTT jak, J3 XT60 besleme, J2 RF OUT alt.
# On panel = sol kisa kenar (x = 0): OLED (J8) ve buton (J9) kablolari buradan cikar.
# Sinyal U seklinde akar: J1 -> giris (arka ust) -> guc kati (orta) -> LPF (on) -> kuplor/K2 (arka alt) -> J2.
place("J1", 182.6, 10.0, 0)                  # A9 (25 Ara.): DSTK22917, merkez pin (182; 10), agiz +x (courtyard -5,8..+7)
place_rear("J4", 28, 3.3, 1)
place("J3", 179.3, 46.0, -90)               # 1 Ara.: DISI XT60PW-F (kullanici); + ust delik y 42,4, - alt 49,6
place("J2", 182.6, 92.0, 0)                  # A9: merkez pin (182; 92)
# A: giris (arka ust)
place("K1", 162.5 + DX, 13)
place("K3", 150.5 + DX, 13)
place("LE1", 154 + DX, 30)
place("LC1", 154 + DX, 42)
place("EC2", 151 + DX, 52)
place("Q8", 160 + DX, 52)
place("Q10", 160 + DX, 58)
# B: guc kati. T1 giris tarafinda ve MOSFET gate'lerine yakin.
place("T1", 132 + DX, 12, 180)             # 3-4-5 (gate) pinleri MOSFET tarafina
# 6,4 A besleme yolu (taslak 4 incelemesi, HATA_DEFTERI D14): L1 eskiden sol ustteydi (109; 14) ve
# R45 -> L1 -> T2 orta ucu ~180 mm 3 mm yol gerektiriyordu. L1 artik T2'nin hemen altinda yatay
# (180: L1.1 VDRAIN ucu +x'te R45'e, L1.2 T2_CT ucu -x'te T2 pad 2'ye ~12 mm). VR1/VR3 ve EC4
# L1'in eski yerine (sol ust) tasindi; ayar trimerleri ustten erisilebilir kalir, gate'lere ~25 mm.
place("L1", 135 + DX, 74, 180)
place("VR3", 104 + DX, 7)
place("VR1", 104 + DX, 14.5)
place("EC4", 104 + DX, 22.5)               # BIAS_TOP yumusak baslatma, VR1/VR3'un yaninda
# EC3 (VDRAIN toplu kapasite) R45 ile L1.1 arasindaki yolun uzerinde; + ucu (pad 1) R45 tarafinda
place("EC3", 150.8 + DX, 62, 180)
# 100n dekuplaj: C7 L1.1 (VDRAIN) ucunda, C1 T2 orta ucu ile L1.2 arasinda (alt yuz)
place("C7", 144.5 + DX, 74, 90, bottom=True)
place("C1", 126 + DX, 69.5, 0, bottom=True)
# R2 (Q1 BASE/Q1_DRV): paketleyici onu kilitli guc/RF yollarinin kusattigi bir cebe koyuyordu (taslak 6, BASE
# baglanamadi). Yollu kartta parca_tasi ile bulunan erisilebilir yer:
place("R2", 132.22, 63.49, 180, bottom=True)
# 270: DA bacagi (pad 1) Q4'un, DB bacagi (pad 3) Q6'nin onune (y 43) gelir; drain yolu ~8 mm.
# (90'da v4 aynalamasindan sonra drainler T2'nin altinda caprazlanip ~30 mm gidiyordu.)
place("T2", 122 + DX, 54, 270)
# C: LPF bankasi (on). Roleler guc katina bakan uca, toroidler one dogru.
# Toroid araligi (T80 sargili ~22 x 8,5 / 2xT50 ~14 x 11 mm [V]): sira 17 mm, sira ici 27 mm.
# Yuz yuze bosluk 2xT50'de ~6 mm, T80'de ~8,5 mm; yan yana T80'de ~5 mm.
# Sira tersine cevrildi (HATA_DEFTERI B4): merdivenin giris/cikis rolesi K5 (80 m) en altta, kuplore (T3/T4,
# y ~83) yakin. LPF_OUT ~90 mm -> ~45 mm. Rolesiz varsayilan 12/10 m sirasi en ustte.
rows = {"6": 10, "4": 27, "3": 44, "2": 61, "1": 78}
relay = {"1": "K5", "2": "K6", "3": "K7", "4": "K8"}   # 6. sira (12/10 m) rolesiz varsayilan
for r, yc in rows.items():
    if r in relay:
        place(relay[r], 92, yc, 90)
    for i, x in enumerate((68, 41, 14)):
        place(f"L{r}0{i + 1}", x, yc)
# D: kuplor, cikis rolesi K2, besleme sigortasi (arka alt)
place("T3", 133.5 + DX, 85.5)              # L1 (y 68-80) icin 2,5 mm asagi
place("T4", 133.5 + DX, 97.5)
place("D11", 148.5 + DX, 88, 90)
place("D12", 151.5 + DX, 88, 90)
place("K2", 160 + DX, 90.5)
# 270: F1.1 (VIN_RAW) ustte J3'e bakar, F1.2 (VBAT) altta R45'e (HATA_DEFTERI D14)
place("F1", 172 + DX, 68, 270)
place("D13", 161 + DX, 70, 90)
# E: kontrol. LPF'in altinda on taraf (y 86+); regulatorler rolesiz 6. sira yuvasinin altinda.
# OLED (J8) ve butonlar (J9) on panele kabloyla.
place("J8", 20, 91)
place("J9", 20, 101.5)
place("A1", 51.5, 97.5, 90)
place("J6", 79, 91)
place("J7", 79, 101.5)
# regulatorler DIK (TO-220-3_Vertical), alt kenarda, 180: tirnak kart kenarina, bacak sirasi y 101.
# Yatik halleri seridin tum yuksekligini kapatiyor, AMP_OUT/LPF_OUT bacaklardan kacmak icin seridin
# ortasindan dolasiyordu (30 Kas., LPF yasakli taslak; 8 GND pedi baglanamadi). Merkez = courtyard merkezi:
# IC1 pad 1 (PA_VCC) (92.4; 101), IC2 pad 1 (VBAT) (103; 101).
place("IC1", 89.86, 101.95 + SY, 180)
place("IC2", 100.46, 101.95 + SY, 180)
place("EC1", 109.5 + DX, 80.5)
place("EC5", 109.5 + DX, 90)

# alt yuz, ana besleme yolu: sont (R45), INA180 (U2) ve TVS (D14) sigortanin (F1) hemen yaninda.
# Paketleyici bunlari on-sol kontrol seridine atiyordu; 6,4 A yolu karti iki kez boydan boya geciyordu.
# Sont dik, D13 ile F1 arasinda (x 172): VDRAIN ucu (pad 4) ustte, sola dogru D13'un iki bacagi arasindaki
# koridordan (y 66-71) EC3/L1'e cikar; VBAT ucu (pad 1) altta, F1.2'ye 6 mm yatay. Kelvin pedleri cikis
# yonunu kapatmaz (ISNS_N pad 4'un sagi, ISNS_P pad 1'in solu). (Eski yerlesimde pad 4'un solunda F1.1 ve
# ISNS_N, altinda U2/D14 vardi; 3 mm yol ancak kartin altindan ~80 mm dolasabiliyordu.)
place("R45", 172, 69.5, 90, bottom=True)
# ekolayzer Rb cifti (RE4 ‖ RE4B) LE1'in 1. bacagina (152,7; 30) bitisik, yan yana
place("RE4", 157.5, 27.9, 90, bottom=True)
place("RE4B", 161.7, 27.9, 90, bottom=True)
place("U2", 172.5, 77.5, 0, bottom=True)      # INA180 sontun altinda (ISNS_P yakin)
place("D14", 183.5, 69.5, 90, bottom=True)    # TVS: F1.2 (VBAT) ile kart kenari arasinda, H4'ten uzak
# alt yuz: govdesi kartin altinda kalan guc parcalari
# TabUp footprint (sirt tabana): 180 derece, bacaklar T2 tarafinda (y ~35), govde T1'in altina dogru.
place("Q4", 137 + DX, 26, 180, bottom=True)
place("Q9", 126 + DX, 26, 180, bottom=True)
place("Q6", 115 + DX, 26, 180, bottom=True)
# L7805 ters besleme diyodu (HATA_DEFTERI C1) IC2 bacaklarinin hemen altinda
place("D20", 101.5, 103.9 + SY, 180, bottom=True)   # IC2 govdesinin altinda: K (VBAT) IC2.1'e, A (+5V) IC2.3'e
place("R63", 96.0, 103.9 + SY, 180, bottom=True)    # RF_PRESENT_n cekme direnci, +5V ucu IC2.3 yaninda   # IC2 180 derecede: giris (VBAT) bacagi sagda (x 103) -> K sagda   # K (VBAT) IC2 giris bacagina, A (+5V) cikisa yakin; H6'dan uzak
# Gate stoper direncleri (2R2) MOSFET gate bacaklarinin dibinde (HATA_DEFTERI B5); bacaklar y 35,2, T2 pedleri y 43
# Gate agi (HATA_DEFTERI B5, 1 Ara.): UST yuzde T1 ile gate bacaklari arasinda. T1 GA/GB (127,5; 15,8/8,2) ->
# R6/R6B (GA-GB) -> C3/C11 (DC blok) -> R19/R21 (2R2) -> gate (139,5 / 117,5; 35,2). T1 -> gate ~15 mm.
place("R6", 123.0, 12.3, 90)
place("R6B", 118.2, 12.3, 90)
place("C3", 138.5, 22.5, 0)
place("C11", 116.5, 22.5, 0)
place("R19", 139.5, 28.5, -90)
place("R21", 117.5, 28.5, -90)
# Geri besleme (DA/DB -> R4/R5 -> C4/C5 -> GA/GB): ALT yuzde drain bacaklarinin hemen altinda.
place("R4", 142.5, 38.8, 0, bottom=True)
place("C4", 136.0, 39.0, 0, bottom=True)
place("R5", 120.5, 38.8, 0, bottom=True)
place("C5", 114.0, 39.0, 0, bottom=True)

ZONE_A = {"RE1", "RE1B", "RE1C", "RE1D", "RE2", "RE3", "RE3B", "RE4", "RE4B", "CE1", "CC1", "R13", "R13B", "R14",
          "R14B", "R15", "C8", "C9", "C34", "D9", "D18", "D19", "R23", "R76", "R77", "Q11", "D15", "D16", "R64",
          "R65", "U13", "C39"}
ZONE_B = {"R3", "R25", "R30", "R32", "C3", "C11", "C4", "C5", "R4", "R5", "R6", "R6B", "R19", "R21", "C6", "C14",
          "R7", "R27", "R28", "R29", "R34", "R35", "R36", "R37", "R38", "Q1", "R1", "R2", "C1", "C7", "C2", "EC4",
          "EC1", "EC2", "R80", "R81", "U5"}
ZONE_D = {"R39", "R40", "R41", "R42", "R43", "R44", "C20", "C21", "R73", "R74", "R75"}
# A: arka konnektorlerin alti da (alt yuz bos) giris SMD'lerine acik
rects = {"A": [(151, 2, W - 2, 58)], "B": [(103, 47, 151, 72), (103, 2, 151, 22), (103, 22, 151, 47)],
         "D": [(123, 73, 173, H - 1)], "E": [(2, 86, 123, H - 1), (81, 67, 123, H - 1)]}

# --- engeller: yerlesmis parcalarin delikli pedleri (iki yuzu de deler) ve alt yuz govdeleri
# H7 (A6, 1 Ara.): LPF sag ust kosesinin yani; LPF icinde M3'e yer yok (toroid araligi 3 mm, koseler dolu).
MH = ((4.5, 89), (4.5, 101.5 + SY), (116 + DX, 4.5), (W - 4.5, 60), (122, 101.5 + SY), (110, 101 + SY), (85.25, 4.5))
obst = []
for ref in placed:
    f = fps[ref]
    for p in f.Pads():
        if p.GetDrillSize().x > 0:
            b = p.GetBoundingBox()
            obst.append((pcbnew.ToMM(b.GetX()) - 0.7, pcbnew.ToMM(b.GetY()) - 0.7,
                         pcbnew.ToMM(b.GetRight()) + 0.7, pcbnew.ToMM(b.GetBottom()) + 0.7))
    if f.GetLayer() == pcbnew.B_Cu:
        obst.append(crt_bbox(f))
for x, y in MH:
    obst.append((x - 3.6, y - 3.6, x + 3.6, y + 3.6))


def hits(r):
    return any(not (r[2] <= o[0] or r[0] >= o[2] or r[3] <= o[1] or r[1] >= o[3]) for o in obst)
for r, yc in rows.items():
    rects["LPF" + r] = [(2, yc - 8.5, 81, yc + 8.5)]
groups = defaultdict(list)
for ref in fps:
    if ref in placed:
        continue
    m = re.match(r"C([1-6])\d\d$", ref)
    if m:
        groups["LPF" + m.group(1)].append(ref)
    elif ref in ZONE_A:
        groups["A"].append(ref)
    elif ref in ZONE_B:
        groups["B"].append(ref)
    elif ref in ZONE_D:
        groups["D"].append(ref)
    else:
        groups["E"].append(ref)

overflow = []
# ust yuz engelleri: yerlesmis ust parcalarin courtyard'lari + tum delikli pedler
obst_top = [o for o in obst]
for ref in placed:
    if fps[ref].GetLayer() == pcbnew.F_Cu:
        obst_top.append(crt_bbox(fps[ref]))
TALL = {"EC1", "EC2", "EC4", "EC5"}          # SMD elektrolitikler alt bosluga sigmaz -> ust yuz
# tasma sirasi: once arka/orta (giris ve guc katina yakin), en son on taraftaki LPF alti
spill = [(151, 2, W - 2, 58), (103, 2, 151, 72), (123, 73, W - 2, H - 1), (2, 86, 123, H - 1), (2, 2, 103, 85)]


def pack(refs, areas, obl, bottom):
    for ref in sorted(refs, key=lambda r: -(lambda b: (b[2] - b[0]) * (b[3] - b[1]))(crt_bbox(fps[r]))):
        f = fps[ref]
        f.SetPosition(V(0, 0))
        f.SetOrientationDegrees(0)
        if bottom and f.GetLayer() == pcbnew.F_Cu:
            f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        spot, rot_ok, bb_ok = None, 0, None
        for (x0, y0, x1, y1) in areas:
            for rot in (0, 90):            # her alanda once yatay, sigmazsa dik dene
                f.SetOrientationDegrees(rot)
                bx0, by0, bx1, by1 = crt_bbox(f)
                w, h = bx1 - bx0, by1 - by0
                y = y0
                while spot is None and y + h <= y1:
                    x = x0
                    while x + w <= x1:
                        r = (x, y, x + w, y + h)
                        if not any(not (r[2] + GAP <= o[0] or r[0] >= o[2] + GAP or r[3] + GAP <= o[1]
                                        or r[1] >= o[3] + GAP) for o in obl):
                            spot = r
                            break
                        x += 0.5
                    y += 0.5
                if spot:
                    rot_ok, bb_ok = rot, (bx0, by0)
                    break
            if spot:
                break
        if spot is None:
            overflow.append(ref)
            continue
        f.SetOrientationDegrees(rot_ok)
        f.SetPosition(V(spot[0] - bb_ok[0], spot[1] - bb_ok[1]))
        obl.append(spot)
        placed.add(ref)


import math
from collections import Counter

_cnt = Counter(pinnet.values())
COMMON = {n for n, c in _cnt.items() if c > 10} | {"GND"}   # GND, besleme vb. her yerde: maliyete girmez
RG = 0.5
GX, GY = int(W / RG) + 2, int(H / RG) + 2


def pack_net(refs, areas, obl, gap):
    """Baglantiya gore yerlestirme (kontrol seridi, taslak 5 sonrasi 'Seridi gevset').
    Eski pack() her parcayi alanin sol ustundeki ilk bosluga 0,6 mm aralikla koyuyordu: seritte alanin %31'i
    doluyken yollar sikisti (12 baglanti cizilemedi). Burada her parca, sinyal aglarinin zaten yerlesmis pedlerine
    en yakin bos yere, 'gap' mm kanal payiyla konur. Sigmayanlar donus listesinde (eski pack'e gider)."""
    occ = [bytearray(GX) for _ in range(GY)]

    def mark(r, g):
        i0, j0 = max(0, int((r[0] - g) / RG)), max(0, int((r[1] - g) / RG))
        i1, j1 = min(GX - 1, int(math.ceil((r[2] + g) / RG))), min(GY - 1, int(math.ceil((r[3] + g) / RG)))
        for j in range(j0, j1 + 1):
            occ[j][i0:i1 + 1] = b"\x01" * (i1 - i0 + 1)

    for o in obl:                 # sabit engeller (THT pedler, yerlesmis parcalar): eski GAP
        mark(o, GAP)

    def prefix():
        P = [[0] * (GX + 1) for _ in range(GY + 1)]
        for j in range(GY):
            s, row, prow = 0, P[j + 1], P[j]
            oc = occ[j]
            for i in range(GX):
                s += oc[i]
                row[i + 1] = prow[i + 1] + s
        return P

    def busy(P, r):
        i0, j0 = int(r[0] / RG), int(r[1] / RG)
        i1, j1 = min(GX - 1, int(math.ceil(r[2] / RG))), min(GY - 1, int(math.ceil(r[3] / RG)))
        return P[j1 + 1][i1 + 1] - P[j0][i1 + 1] - P[j1 + 1][i0] + P[j0][i0]

    netpads = defaultdict(list)
    for ref in placed:
        for p in fps[ref].Pads():
            n = p.GetNetname().lstrip("/")
            if n and n not in COMMON:
                netpads[n].append((pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)))
    P = prefix()
    rest = []
    for ref in sorted(refs, key=lambda r: -(lambda b: (b[2] - b[0]) * (b[3] - b[1]))(crt_bbox(fps[r]))):
        f = fps[ref]
        f.SetPosition(V(0, 0))
        f.SetOrientationDegrees(0)
        if f.GetLayer() == pcbnew.F_Cu:
            f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        best = None
        for rot in (0, 90, 180, 270):
            f.SetOrientationDegrees(rot)
            bx0, by0, bx1, by1 = crt_bbox(f)
            w, h = bx1 - bx0, by1 - by0
            pads = [(p.GetNetname().lstrip("/"), pcbnew.ToMM(p.GetPosition().x) - bx0,
                     pcbnew.ToMM(p.GetPosition().y) - by0) for p in f.Pads()]
            pads = [(n, dx, dy) for n, dx, dy in pads if n and n not in COMMON]
            for (x0, y0, x1, y1) in areas:
                y = y0
                while y + h <= y1:
                    x = x0
                    while x + w <= x1:
                        r = (x, y, x + w, y + h)
                        if not busy(P, r):
                            c = 0.0
                            for n, dx, dy in pads:
                                if netpads[n]:
                                    c += min(math.hypot(x + dx - px, y + dy - py) for px, py in netpads[n])
                            c += 0.001 * (x + y)          # esitlikte eski davranis (sol ust)
                            if best is None or c < best[0]:
                                best = (c, rot, r, (bx0, by0))
                        x += 1.0
                    y += 1.0
        if best is None:
            rest.append(ref)
            continue
        _, rot, r, (bx0, by0) = best
        f.SetOrientationDegrees(rot)
        f.SetPosition(V(r[0] - bx0, r[1] - by0))
        obl.append(r)
        mark(r, gap)
        P = prefix()
        placed.add(ref)
        for p in f.Pads():
            n = p.GetNetname().lstrip("/")
            if n and n not in COMMON:
                netpads[n].append((pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)))
    return rest


GAP_E = 1.0          # kontrol seridinde yeni yerlesen parcalar arasi kanal payi (mm); 1,5'te 30 parca sigmadi
rects["E"] = rects["E"] + [(114, 57, 123, 67)]   # U8/U9 tarafindaki bos alt yuz (serit_analiz)
# Giris (A) grubu once: tasma alani ortak oldugu icin diger gruplar giris bolgesini dolduruyor,
# ekolayzer direncleri (RE3B, RE4, RE4B) guc katinin altina tasiyordu.
for zn in sorted(groups, key=lambda g: (g != "A", g)):
    refs = [r for r in groups[zn] if r not in TALL]
    if zn == "E":
        refs = pack_net(refs, rects["E"], obst, GAP_E)
        if refs:
            print("E: bagli yerlestirmeye sigmayan:", refs)
    pack(refs, rects[zn] + spill, obst, bottom=True)
pack([r for refs in groups.values() for r in refs if r in TALL],
     [(116, 2, 125, 26), (114, 19, 151, 39), (2, 86, 123, H - 1)], obst_top, bottom=False)

edge = pcbnew.PCB_SHAPE(board)
edge.SetShape(pcbnew.SHAPE_T_RECT)
edge.SetStart(V(0, 0))
edge.SetEnd(V(W, H))
edge.SetLayer(pcbnew.Edge_Cuts)
edge.SetWidth(mm(0.1))
board.Add(edge)
mh_lib = str(KDIR / "MountingHole.pretty")
for i, (x, y) in enumerate(MH):
    mh = pcbnew.FootprintLoad(mh_lib, "MountingHole_3.2mm_M3_Pad_Via")
    mh.SetReference(f"H{i + 1}")
    mh.SetPosition(V(x, y))
    for pad in mh.Pads():
        pad.SetNet(net("GND"))
    board.Add(mh)

board.SetFileName(OUT)
pcbnew.SaveBoard(OUT, board)
print(f"kart {W} x {H} mm, parca {len(fps)}, yerlesen {len(placed)}, ag {len(nets)}")
print("bolge tasmasi:", overflow if overflow else "yok")
