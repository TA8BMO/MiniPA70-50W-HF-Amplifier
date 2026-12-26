"""MiniPA70 Rev2: yol cizimi icin net siniflarini .kicad_pro dosyasina yazar.

Kullanim: python -I net_siniflari.py <proje.kicad_pro>

Siniflar (2 katman, 1,6 mm FR4, 35 um bakir varsayimi [V]):
- RF_GUC   2,5 mm, aralik 0,5 mm: drain, T2 sekonderi, LPF zinciri, kuplor, cikis. 50 W'ta tepe ~70 V,
           SWR 3'te ~140 V; 50 ohm mikroserit ~2,9 mm, alt yuz toprak dokumu ile ~2,5 mm yeterli [V].
- GUC      2,5 mm, aralik 0,4 mm: J3 -> sigorta -> sont -> L1 -> T2 orta ucu (6,4 A).
- VBAT     1,2 mm: sigorta sonrasi dagitim (roleler, regulatorler, fan).
- RF_GIRIS 1,2 mm, aralik 0,3 mm: QMX+ girisi, ped, ekolayzer, T1, gate ve geri besleme.
- BESLEME  0,6 mm: +5V, bias beslemeleri.
- Default  0,3 mm, aralik 0,25 mm: kontrol sinyalleri.
GND yonlendirilmez; iki yuzde toprak dokumu ve dikis vialari ile baglanir.
"""
import json
import sys

PRO = sys.argv[1]
d = json.load(open(PRO, encoding="utf-8"))
ns = d["net_settings"]
base = dict(ns["classes"][0])          # Default sablonu


def cls(name, w, clr, via_d, via_dr, prio):
    c = dict(base)
    c.update(name=name, track_width=w, clearance=clr, via_diameter=via_d, via_drill=via_dr, priority=prio)
    return c


default = dict(base)
# aralik 0,2 mm: TO-92 / SOT-23-5 bacaklari arasi 0,25'e uymuyor; uretici siniri ~0,13 mm
default.update(track_width=0.3, clearance=0.2, via_diameter=0.8, via_drill=0.4)
ns["classes"] = [
    default,
    # 4 katman (In1 = GND, ust yuze ~0,2 mm [V]): 2,5 mm RF yolu ~0,5 pF/mm yapar, LPF'i saptirir.
    # RF/LPF yollari 1,0 mm (50 W'ta ~1 A, SWR 3'te ~1,8 A); yalniz drainler (9 A tepe) 2,5 mm.
    cls("DRAIN", 2.5, 0.5, 1.2, 0.6, 0),
    cls("RF_GUC", 1.0, 0.5, 1.0, 0.5, 1),
    cls("GUC", 2.5, 0.4, 1.2, 0.6, 1),
    # VBAT dagitimi (roleler, regulatorler, ULN) 0,8 mm; 6,4 A'lik F1 -> R45 parcasi betikle 3 mm cizilir
    cls("VBAT", 0.8, 0.3, 1.0, 0.5, 2),
    cls("RF_GIRIS", 0.8, 0.3, 0.8, 0.4, 3),
    cls("BESLEME", 0.6, 0.25, 0.8, 0.4, 4),
]
PAT = {
    # LPF agi adlari acikca (F?_A deseni FB_A/FB_B geri besleme aglarini da yakaliyordu)
    # FC_A frekans sayici girisidir (LPF degil), Default sinifta kalir
    "DRAIN": ["/DA", "/DB"],
    "RF_GUC": ["/AMP_OUT", "/LAD_*", "/LPF_OUT", "/LPF2_M", "/LPF2_OUT", "/CPL_OUT", "/RF_OUT"]
              + [f"/F{i}_{s}" for i in (1, 2, 3, 4, 6) for s in ("IN", "OUT", "A", "B")],
    # PA_VCC (Q1 TX anahtari -> EC2, IC1 L7808 girisi) yalniz bias regulatorunu besler: R7 910R uzerinden
    # 8 V / 910 = ~9 mA + 7808 bosta ~5 mA = ~15 mA [H]. 2,5 mm GUC gereksizdi -> BESLEME (0,6 mm).
    "GUC": ["/VIN_RAW", "/VDRAIN", "/T2_CT"],
    "VBAT": ["/VBAT"],
    "RF_GIRIS": ["/RF_IN", "/BYP_IN", "/P1_IN", "/P1_OUT", "/PAD_OUT", "/PAD_BYP", "/EQ_L", "/EQ_M", "/EQ_OUT", "/AMP_IN", "/T1_IN",
                 "/GA", "/GB", "/GX_A1", "/GX_B1", "/GS_A1", "/GS_B1", "/FB_A", "/FB_B"],
    "BESLEME": ["/+5V_AON", "/+8V_BIAS", "/BIAS_TOP", "/NANO_5V", "/PA_VCC"],
}
# Kart (build_pcb.py) ag adlarini basindaki "/" olmadan yazar; desenler de "/" olmadan.
ns["netclass_patterns"] = [{"netclass": k, "pattern": p.lstrip("/")} for k, ps in PAT.items() for p in ps]
json.dump(d, open(PRO, "w", encoding="utf-8"), indent=2)
print("siniflar:", [c["name"] for c in ns["classes"]], "desen:", len(ns["netclass_patterns"]))
