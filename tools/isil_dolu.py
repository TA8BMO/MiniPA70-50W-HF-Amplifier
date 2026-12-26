"""Zayif isil baglantili (starved_thermal) GND pedlerini duzeltir ve dokumu yeniden doldurur.

Kullanim: python -I isil_dolu.py <kart.kicad_pcb>
Akista dokum/ada_dikis adimindan SONRA, DRC'den once calistirilir (DEVIR_TESLIM 7).

Guc/RF pedleri dolu (termal kolsuz) baglanir: MOSFET kaynaklari, T2 toprak ucu, XT60 eksi,
EC3 eksi, BD139 emetoru. Bu pedlerde akim yuksek, kol sayisi yetmiyordu. Bedeli: elle
lehimlemede daha guclu havya gerekir.
A1 (Nano soketi) GND pedlerinde: pin 29 45 derece kol ile yetiyor; pin 4 F.Cu'da kol
oturmadigi icin dolu. Ikisi de In1 duzlemine zaten bagli.
"""
import sys
import pcbnew

DOLU = {("EC3", "2"), ("J3", "2"), ("Q4", "3"), ("Q6", "3"), ("T2", "5"), ("Q9", "1"), ("A1", "4"), ("LE1", "2"), ("IC1", "2"), ("IC2", "2"), ("J1", "2"), ("J2", "2"), ("Q8", "3")}  # LE1.2, IC1.2, IC2.2, BNC GND, Q8.3: 25 Ara.
ACI45 = {("A1", "29")}

b = pcbnew.LoadBoard(sys.argv[1])
for fp in b.Footprints():
    for p in fp.Pads():
        k = (fp.GetReference(), p.GetNumber())
        if k in DOLU:
            p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
            print("dolu", *k)
        elif k in ACI45:
            p.SetThermalSpokeAngleDegrees(45)
            print("45 derece", *k)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[1], b)
print("kaydedildi")
