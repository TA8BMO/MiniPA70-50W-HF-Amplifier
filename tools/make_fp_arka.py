"""Arka panel konnektorleri icin proje footprint'leri (KiCad kutuphanesinden turetilir).

Kullanim: python -I make_fp_arka.py <kicad_footprints> <proje_pretty>

- Jack_3.5mm_PTT_TRS: CUI SJ1-3523N (THT, yatay, 3 kontak). Ped adlari semadaki J4 (Conn_01x03)
  pinlerine gore: T(uc) -> 1 = PTT_T, R(halka) -> 2 = PTT_R, S(govde) -> 3 = GND.
- XT60PW-M_Giris: AMASS XT60PW-M (yatay PCB, erkek). Kutuphanede ped 1 = '-', ped 2 = '+'.
  Semada J3 pin 1 = VIN_RAW (+), pin 2 = GND, bu yuzden ped numaralari takas edilir.
"""
import re
import sys
from pathlib import Path

K, P = Path(sys.argv[1]), Path(sys.argv[2])


def derive(lib, src, dst, pad_map):
    s = (K / f"{lib}.pretty" / f"{src}.kicad_mod").read_text(encoding="utf-8")
    s = s.replace(f'(footprint "{src}"', f'(footprint "{dst}"', 1)
    s = s.replace('(layer "Edge.Cuts")', '(layer "Dwgs.User")')   # kart kenari isareti: kesim degil, cizim
    # KiCad'in SJ1-3523N footprint'i BOM ve pos disi isaretli geliyor; dizgide jak unutulmasin (1 Ara.)
    s = s.replace(" exclude_from_pos_files exclude_from_bom)", ")")
    # B9 (25 Ara.): SJ1-3523N kaplamali yuvalari 0,4 mm genislikteydi (JLC en az ~0,5 mm). 0,6 x 1,5 mm; ped 1,2 x 2,2 kalir.
    s = s.replace("(drill oval 0.4 1.4)", "(drill oval 0.6 1.5)").replace("(drill oval 1.4 0.4)", "(drill oval 1.5 0.6)")
    tmp = {old: f"@@{i}@@" for i, old in enumerate(pad_map)}
    for old, t in tmp.items():
        s, n = re.subn(rf'\(pad "{re.escape(old)}"', f'(pad "{t}"', s)
        if n != 1:
            raise SystemExit(f"{src}: ped {old} bulunamadi ({n})")
    for old, t in tmp.items():
        s = s.replace(f'(pad "{t}"', f'(pad "{pad_map[old]}"')
    (P / f"{dst}.kicad_mod").write_text(s, encoding="utf-8")
    print("yazildi:", dst)


derive("Connector_Audio", "Jack_3.5mm_CUI_SJ1-3523N_Horizontal", "Jack_3.5mm_PTT_TRS", {"T": "1", "R": "2", "S": "3"})
derive("Connector_AMASS", "AMASS_XT60PW-M_1x02_P7.20mm_Horizontal", "XT60PW-M_Giris", {"1": "2", "2": "1"})
# 1 Ara. kullanici karari: kartta DISI XT60 (XT60PW-F). Kutuphanede ped 1 = '-' (x 0), ped 2 = '+' (x -7,2).
# Erkegin aynasi: ayni deliklere oturur ama + ve - yer degistirir. Semada J3 pin 1 = VIN_RAW (+) -> takas.
derive("Connector_AMASS", "AMASS_XT60PW-F_1x02_P7.20mm_Horizontal", "XT60PW-F_Giris", {"1": "2", "2": "1"})
# Disi footprint'te kare (roundrect) ped alt delige (GND) geliyor; kosesi altindaki AMP_IN yoluna 0,3 mm'den yakin.
# Iki ped de yuvarlak yapilir (erkekte de o delik yuvarlakti). '+' serigrafide yazili.
_f = P / "XT60PW-F_Giris.kicad_mod"
_s = _f.read_text(encoding="utf-8").replace('thru_hole roundrect', 'thru_hole circle')
_s = "\n".join(l for l in _s.split("\n") if "roundrect_rratio" not in l)
_f.write_text(_s, encoding="utf-8")
print("XT60PW-F_Giris: pedler yuvarlak")
