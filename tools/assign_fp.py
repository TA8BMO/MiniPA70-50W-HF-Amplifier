"""Rev2 semasinda her sembolun Footprint (ve gerekirse Value) alanini kurala gore yazar.

Kullanim: python -I assign_fp.py <sch>
Kurallar asagida; atanmayan referanslar listelenir.
"""
import re
import sys

SCH = sys.argv[1]
txt = open(SCH, encoding="utf-8").read()

R0805 = "Resistor_SMD:R_0805_2012Metric"
R1206 = "Resistor_SMD:R_1206_3216Metric"
R2512 = "Resistor_SMD:R_2512_6332Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
C1206 = "Capacitor_SMD:C_1206_3216Metric"
C1210 = "Capacitor_SMD:C_1210_3225Metric"
TOR = "minipa70:Toroid_T80_2xT50_Dikey"

EXACT = {
    "A1": "Module:Arduino_Nano",
    "J1": "minipa70:BNC_DSTK22917_Dik",
    "J2": "minipa70:BNC_DSTK22917_Dik",
    "J3": "minipa70:XT60PW-F_Giris",            # arka panel, karta lehimli
    "J4": "minipa70:Jack_3.5mm_PTT_TRS",        # arka panel PTT, karta lehimli (CUI SJ1-3523N; 1 Ara. kullanici karari)
    "J6": "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical",
    "J7": "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical",
    "J8": "Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical",
    "J9": "Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical",
    "F1": "Fuse:Fuseholder_Blade_ATO_Littelfuse_Pudenz_2_Pin",
    # Kartin ALTINA, metal sirt kutu tabanina: PCB'ye gore "TabUp" (sirt karttan uzak).
    # TabDown'da alt yuze cevrilince sirt karta, plastik yuz tabana bakiyordu (HATA_DEFTERI A1).
    "Q4": "Package_TO_SOT_THT:TO-220-3_Horizontal_TabUp",
    "Q6": "Package_TO_SOT_THT:TO-220-3_Horizontal_TabUp",
    "Q9": "Package_TO_SOT_THT:TO-126-3_Horizontal_TabUp",
    "D20": "Diode_SMD:D_SOD-123",
    "Q8": "Package_TO_SOT_THT:TO-92_Inline",
    "Q10": "Package_TO_SOT_THT:TO-92_Inline",
    "Q1": "Package_TO_SOT_SMD:SOT-23",
    "Q11": "Package_TO_SOT_SMD:SOT-23",
    # Regulatorler dik (30 Kas., LPF yasakli taslak): yatik govde kontrol seridinin tum yuksekligini (21 mm)
    # kapatiyordu; dik 10,6 x 5 mm. Kutuda kart ustu bosluk ~44 mm [V], 7805 ~1 W serbest havada yeterli [H].
    "IC1": "Package_TO_SOT_THT:TO-220-3_Vertical",
    "IC2": "Package_TO_SOT_THT:TO-220-3_Vertical",
    "U1": "Package_DIP:SMDIP-4_W7.62mm",
    "U3": "Package_DIP:SMDIP-4_W7.62mm",
    "U2": "Package_TO_SOT_SMD:SOT-23-5",
    "U5": "Package_TO_SOT_SMD:SOT-23-5",
    "U13": "Package_TO_SOT_SMD:SOT-23-5",
    "U15": "Package_TO_SOT_SMD:SOT-23-5",
    "U6": "Package_SO:SOIC-18W_7.5x11.6mm_P1.27mm",
    "U8": "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm",
    "U9": "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm",
    "U11": "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm",
    "U12": "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm",
    "U10": "Package_TO_SOT_SMD:SOT-23",
    "VR1": "Potentiometer_THT:Potentiometer_Bourns_3296W_Vertical",
    "VR3": "Potentiometer_THT:Potentiometer_Bourns_3296W_Vertical",
    "SW1": "Button_Switch_THT:SW_PUSH_6mm",
    "SW2": "Button_Switch_THT:SW_PUSH_6mm",
    "SW3": "Button_Switch_THT:SW_PUSH_6mm",
    "T1": "minipa70:BN43-202_T1_2T_1TCT_Yatik",
    "T2": "minipa70:T2_Binokuler_2x2_FT82_Yatik",
    "T3": "minipa70:FT82_Dikey_Kuplor_4Pin",
    "T4": "minipa70:FT82_Dikey_Kuplor_4Pin",
    "L1": "minipa70:Toroid_T80_2xT50_Dikey",
    "LE1": "minipa70:HavaBobini_P12.7_2Pin",
    "LC1": "minipa70:HavaBobini_P12.7_2Pin",
    "R45": "Resistor_SMD:R_Shunt_Vishay_WSK2512_6332Metric_T1.19mm",
    "D13": "Diode_THT:D_P600_R-6_P12.70mm_Horizontal",
    "D14": "Diode_SMD:D_SMC",
    "D11": "Diode_THT:D_DO-35_SOD27_P7.62mm_Horizontal",
    "D12": "Diode_THT:D_DO-35_SOD27_P7.62mm_Horizontal",
    "D5": "Diode_SMD:D_SOD-123", "D9": "Diode_SMD:D_SOD-123", "D18": "Diode_SMD:D_SOD-123",
    "D19": "Diode_SMD:D_SOD-123",
    "D15": "Diode_SMD:D_SOD-323", "D16": "Diode_SMD:D_SOD-323", "D17": "Diode_SMD:D_SOD-323",
    "EC1": "Capacitor_SMD:CP_Elec_5x5.4",
    "EC2": "Capacitor_SMD:CP_Elec_8x10",
    "EC3": "Capacitor_THT:CP_Radial_D10.0mm_P5.00mm",
    "EC4": "Capacitor_SMD:CP_Elec_6.3x7.7",
    "EC5": "Capacitor_SMD:CP_Elec_6.3x7.7",
    "CE1": C1210, "CC1": C1210,
    "C1": C1206, "C7": C1206, "C3": C1206, "C11": C1206, "C4": C1206, "C5": C1206,
    "R4": R2512, "R5": R2512, "R6": R2512, "R6B": R2512, "R19": R2512, "R21": R2512,
    "R13": R2512, "R13B": R2512, "R14": R2512, "R14B": R2512, "R15": R2512,
    "RE1": R2512, "RE1B": R2512, "RE1C": R2512, "RE1D": R2512, "RE2": R2512,
    "RE3": R2512, "RE3B": R2512, "RE4": R2512, "RE4B": R2512,
    "R34": R1206, "R39": R1206, "R40": R1206,
}
VALUE = {
    "Q1": "BC807 PNP bias besleme (SOT-23)",
    "D5": "1N4148W ters koruma", "D9": "1N4148W RF det", "D18": "1N4148W RF det katlayici",
    "D19": "MMSZ5231B 5V1 RF_DET kirpma",
    "D15": "BAT54WS", "D16": "BAT54WS", "D17": "BAT54WS FAULT kilidi",
    "D13": "6A10 ters kutup (sigorta attirir)",
    "RE1": "200R 2512 1W (RE1/B/C/D paralel = 50R)", "RE2": "51R 2512 1W",
    "RE3": "300R 2512 1W (RE3/B paralel = 150R Ra)", "RE4": "33R 2512 1W (RE4/B paralel = 16.5R Rb)",
    "R13": "620R 2512 1W (R13/B paralel)", "R14": "36R 2512 1W (R14/B paralel)", "R15": "300R 2512 1W",
    "R6": "30R 2512 1W (R6/B paralel = 15R)", "R4": "150R 2512 1W", "R5": "150R 2512 1W",
    "R19": "2R2 2512 1W", "R21": "2R2 2512 1W",
    "EC3": "1000u 25V low-ESR (>=2A dalgalanma)",
    "L1": "besleme soku ~0.5-1uH: 2xT50-2 veya T80-2, ~10T 1.0mm tel (DC 6.4A)",
    "J1": "RF IN (QMX+) BNC disi dik aci PCB panel (direnc.net DSTK22917)",
    "J2": "RF OUT (ATU-100) BNC disi dik aci PCB panel (direnc.net DSTK22917)",
    "J3": "13.8V IN XT60PW-F (PCB 90 derece, disi)",
    # I2C cekme direncleri takili (modulde de varsa paralel ~3k2, sorun degil; HATA_DEFTERI C2)
    "R67": "4k7 I2C SCL cekme", "R68": "4k7 I2C SDA cekme",
    "D20": "1N4148W L7805 ters besleme korumasi (cikis->giris)",
    "J4": "PTT 3.5mm disi jak (uc=PTT_T, halka=PTT_R, govde=GND)",
}

assigned, unassigned = 0, []
blk_re = re.compile(r'\n\t\(symbol\n\t\t\(lib_id "[^"]+"\).*?\n\t\)', re.S)


def fp_for(ref):
    if ref in EXACT:
        return EXACT[ref]
    m = re.match(r"([A-Z]+)(\d+)", ref)
    pre, num = (m.group(1), int(m.group(2))) if m else (ref, 0)
    if pre == "L" and 100 <= num < 700:
        return TOR
    if pre == "K":
        return "Relay_THT:Relay_DPDT_Omron_G5V-2"
    if pre == "C" and 100 <= num < 700:
        return C1210
    if pre == "C":
        return C0805
    if pre == "R":
        return R0805
    return None


def fix(m):
    global assigned
    b = m.group(0)
    ref = re.search(r'\(property "Reference" "([^"]+)"', b)
    if not ref or ref.group(1).startswith("#"):
        return b
    ref = ref.group(1)
    fp = fp_for(ref)
    if fp is None:
        unassigned.append(ref)
        return b
    b = re.sub(r'\(property "Footprint" "[^"]*"', f'(property "Footprint" "{fp}"', b, count=1)
    if ref in VALUE:
        b = re.sub(r'\(property "Value" "[^"]*"', f'(property "Value" "{VALUE[ref]}"', b, count=1)
    if ref in ("SW1", "SW2", "SW3"):            # panel butonlari: kartta degil, J9 ile kablolu
        b = b.replace("(on_board yes)", "(on_board no)", 1)
        b = re.sub(r'\(property "Value" "([^"(]*)', r'(property "Value" "\1(panel, J9)', b, count=1) \
            if "(panel, J9)" not in b else b
    assigned += 1
    return b


txt = blk_re.sub(fix, txt)
open(SCH, "w", encoding="utf-8").write(txt)
print("atanan:", assigned)
print("atanmayan:", unassigned if unassigned else "yok")
