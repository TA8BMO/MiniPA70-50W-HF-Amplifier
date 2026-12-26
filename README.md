<div align="center">

# MiniPA70 Rev2

### A compact 50 W HF linear amplifier for 5 W QRP rigs · 80–10 m

**Designed by TA8BMO**

![Status](https://img.shields.io/badge/status-draft%2011%20%C2%B7%20not%20built-orange)
![Bands](https://img.shields.io/badge/bands-80%E2%80%9310%20m-blue)
![Power](https://img.shields.io/badge/output-~50%20W-red)
![KiCad](https://img.shields.io/badge/KiCad-10-314CB0)
![License](https://img.shields.io/badge/license-CC%20BY--NC--SA%204.0-lightgrey)

<a href="https://buymeacoffee.com/ta8bmo"><img src="https://img.shields.io/badge/Buy%20me%20a%20coffee-ta8bmo-FFDD00?logo=buymeacoffee&logoColor=black" alt="Buy me a coffee"></a>

*[Türkçe açıklama aşağıda ↓](#-türkçe)*

![MiniPA70 Rev2, 3D view](docs/images/3d_iso.png)

</div>

> [!WARNING]
> **This is a draft. It has not been built or tested yet.**
> Every value in this design is calculated, not measured. The Gerber files are published
> so people can review the design and build on it. If you build one, you do so at your own
> risk, and you must measure the output harmonics before you put it on the air.

---

## Contents

- [What it is](#what-it-is)
- [Highlights](#highlights)
- [Specifications](#specifications)
- [Block diagram](#block-diagram)
- [How it works](#how-it-works)
- [Gallery](#gallery)
- [Building one](#building-one)
- [Ordering the PCB](#ordering-the-pcb)
- [First power-up checklist](#first-power-up-checklist)
- [Repository layout](#repository-layout)
- [Roadmap](#roadmap)
- [Credits](#credits) · [License](#license) · [Support](#support)

---

## What it is

MiniPA70 Rev2 is a push-pull MOSFET linear amplifier that turns the ~5 W from a QRP
transceiver into ~50 W on all HF bands from 80 m to 10 m. It was designed around the
**QRP Labs QMX+**, for the station chain *QMX+ → MiniPA70 → ATU-100 → antenna*.

The circuit starts from the topology of the widely sold "MiniPA-70" kit, but everything
else is a new design: schematic, 4-layer PCB, band filters, input matching, protection,
TX/RX switching and the control board. The kit's known weak points were fixed. It had no
real low-pass filtering, a poor input match, bias that stayed on all the time, and no protection.
All parts were chosen so the amplifier can be built from parts sold in **Turkey**; the few
that are not sold there come with the PCB assembly.

## Highlights

- 🔀 **Automatic TX/RX:** RF sensing switches the amplifier in when your rig transmits.
  A PTT input is there too and switches before the RF arrives.
- 🧹 **Clean output:** 5 relay-switched elliptic low-pass filters, plus a **fixed 36 MHz
  low-pass after the relay bank** that catches harmonics leaking through relay contacts.
- 🎯 **Good input match on every band:** a fixed bridged-T equalizer keeps drive flat
  within ±1 dB and the SWR your rig sees at ≤ 1.7 (calculated).
- 🌡️ **Thermally tracked bias:** a BD139 V<sub>BE</sub> multiplier sits on the heatsink
  between the MOSFETs and lowers the bias as they warm up.
- 🛡️ **Layered protection:** a hardware interlock, proportional SWR fold-back, detection of
  a broken NTC, and bias that is switched on only during TX.
- 📟 **Monitoring:** forward/reflected power, SWR, supply voltage, current and temperature
  on an OLED (Arduino Nano).
- 🇹🇷 **Buildable in Turkey:** cores, relays and connectors come from local suppliers.
- ✍️ **Marked:** TA8BMO signatures in silkscreen and in copper.

## Specifications

| | |
|---|---|
| Bands | 80, 40, 30, 20, 17, 15, 12, 10 m |
| Output power | ~45–50 W (calculated) |
| Drive | ~5 W (QMX+ class) |
| Supply | 13.8 V DC, ~6.4 A at full output |
| Power stage | 2 × IRF540N push-pull, class AB |
| Output transformer | 1 : 3 turns (center-tapped), 2 × 2 FT82-43 binocular |
| Low-pass filters | 80 · 40 · 30+20 · 17+15 · 12+10 m, switched by 4 relays, plus a fixed 36 MHz LPF |
| Harmonic suppression | 2nd harmonic ≥ 59 dB nominal (calculated) |
| TX/RX switching | RF sense or PTT (3.5 mm jack); Omron G5V-2 relays |
| Connectors | 2 × BNC (RF in/out), XT60 (power), 3.5 mm jack (PTT) |
| Control | Arduino Nano + OLED, 74HC595 + ULN2803 relay drivers |
| PCB | 189 × 114 mm, 4 layers, 1.6 mm, JLC04161H-7628 stackup |

## Block diagram

```mermaid
flowchart TB
    RIG["QMX+ · ~5 W"] -->|BNC| K1{{"K1 bypass relay"}}
    K1 -->|RX: straight through| K2
    K1 -->|TX| EQ["Bridged-T equalizer + 3 dB pad (K3)"]
    EQ --> T1["T1 input transformer · BN43-202"]
    T1 --> PA["2 × IRF540N push-pull · class AB"]
    BIAS["BD139 thermal bias"] -.-> PA
    PA --> T2["T2 output transformer · 1 : 3"]
    T2 --> LPF["LPF bank · 5 elliptic filters · K5–K8"]
    LPF --> FIX["Fixed 36 MHz low-pass"]
    FIX --> CPL["SWR coupler · T3 / T4"]
    CPL --> K2{{"K2 bypass relay"}}
    K2 -->|BNC| ATU["ATU-100 / antenna"]
    CPL -.->|FWD / REF| MCU["Arduino Nano + OLED"]
    SENSE["RF sense / PTT"] -.-> MCU
    MCU -.->|band relays · bias enable · protection| LPF
```

## How it works

**Input.** In RX the two bypass relays K1 and K2 connect the rig straight to the
antenna, and the amplifier is idle with its bias switched off. In TX the signal goes through
a bridged-T equalizer. MOSFET gate impedance changes a lot from 80 m to 10 m; the
equalizer flattens the gain and gives the rig a steady load. A 3 dB pad (switched by K3)
sets the drive level.

**Power stage.** Two IRF540N MOSFETs run push-pull in class AB. T1 (BN43-202, 2 : 1 CT)
splits the drive into antiphase. T2 is a binocular transformer on 2 × 2 FT82-43 cores; it
steps the drain impedance up to 50 Ω. The MOSFETs and the BD139 bias transistor are bolted
to the case floor, which is the heatsink, under the board. The BD139 tracks their
temperature, so the bias drops as they heat up. Each MOSFET has its own bias trimmer
(VR1, VR3).

**Filters.** Four G5V-2 relays pick one of five elliptic low-pass filters. After the bank,
a fixed 5-element 36 MHz low-pass adds about 20 / 26 / 40 dB at 56 / 63 / 84 MHz
(calculated). It catches the harmonics that leak across relay contacts, which matters
most on 15–10 m. Its in-band loss is ~0.15 dB. The capacitor values were corrected for the
trace capacitance of the real layout.

**Coupler and protection.** A current/voltage transformer coupler (T3/T4, 48 turns on FT82-43)
measures forward and reflected power. LM339 comparators trip in hardware, without
waiting for the microcontroller. The Nano also folds the drive back as SWR rises, watches an
NTC on the heatsink (a broken sensor counts as a fault), measures current with an
INA180 and a 5 mΩ shunt, and reads the supply voltage.

**TX/RX switching.** RF sensing pulls the relays in when the rig starts to transmit, and a hang
time keeps them from chattering between CW elements or SSB pauses. With the PTT input connected,
the amplifier switches before the RF arrives.

The full design report (in Turkish) is in [`docs/TASARIM_RAPORU.md`](docs/TASARIM_RAPORU.md).

## Gallery

| Top (3D) | Bottom (3D) |
|---|---|
| ![Top](docs/images/3d_ust.png) | ![Bottom](docs/images/3d_alt.png) |
| **Top (layout)** | **Bottom (layout)** |
| ![Top layout](docs/images/taslak11_ust.png) | ![Bottom layout](docs/images/taslak11_alt.png) |

The toroids, transformers and BNC connectors have no 3D models, so they show only as outlines.
The schematic is in [`docs/minipa70_rev2_sema.pdf`](docs/minipa70_rev2_sema.pdf).

## Building one

**Assembled by the PCB house.** The SMD parts (about 210, nearly all on the bottom side) and the
through-hole relays and connectors. See [`production/BOM_taslak11.csv`](production/BOM_taslak11.csv)
and [`production/OKU_BENI.md`](production/OKU_BENI.md).

**You do:**
- **Wind the cores:** 20 × T50-2, 14 × T50-6, 6 × FT82-43, 1 × BN43-202. All turn counts are in
  [`production/SARIM_TABLOSU.md`](production/SARIM_TABLOSU.md).
- **Mount the power devices:** bolt the 2 × IRF540N and the BD139 to the case floor, with mica or
  ceramic insulators (the MOSFET tab is at drain voltage), then solder them.
- **Stand the board off:** use **10 mm M3 standoffs**, so there is ~5 mm of air between the
  MOSFET bodies and the PCB.
- **Fit the off-board parts:** Arduino Nano, OLED, fan, NTC, and 2 × BNC (direnc.net DSTK22917;
  buy the M12×0.75 nut and washer separately).

**Critical part rules:**
- LPF capacitors must be **C0G / NP0, ≥ 500 V, 1210 size**. Never use 50 V parts.
- The board needs a **female** XT60PW-F. A male connector reverses the polarity.
- The power cable needs a male XT60 and an **inline fuse near the power supply** (15–20 A).

## Ordering the PCB

| Setting | Value |
|---|---|
| Layers | 4 |
| Size | 189 × 114 mm |
| Thickness | 1.6 mm |
| Copper | outer 1 oz, inner 0.5 oz |
| Stackup | **JLC04161H-7628** (the LPF values depend on it) |
| Material | FR-4, **TG155 or higher** |
| Surface | HASL or ENIG |

The Gerbers are in [`production/minipa70_TA8BMO_gerber_taslak11.zip`](production/minipa70_TA8BMO_gerber_taslak11.zip).

## First power-up checklist

1. Check the XT60 polarity with a multimeter before you connect the supply.
2. Power up current-limited, without drive. Check the 5 V and 8 V (bias) rails.
3. Pick the R80/R81 limit resistors from each MOSFET's measured V<sub>GS</sub>, then set
   the bias with VR1/VR3 into a dummy load.
4. Drive with low power into a 50 Ω dummy load. Check the input SWR at the rig.
5. Measure the harmonics on every band (spectrum analyzer, or a NanoVNA plus an attenuator).
6. Run a thermal test: heatsink, the LPF cores (LF1/LF2 on 10 m), and the board under the MOSFETs.
7. Check that SWR protection trips into an open and into a shorted load.

## Repository layout

| Folder | Contents |
|---|---|
| [`hardware/`](hardware/) | KiCad 10 project: schematic, PCB, custom footprints |
| [`production/`](production/) | Gerbers, BOM, pick-and-place, assembly notes, winding table |
| [`docs/`](docs/) | Schematic PDF, images, design report |
| [`tools/`](tools/) | Python scripts for the filter, compensation and layout calculations |
| [`firmware/`](firmware/) | Arduino Nano firmware (planned) |

## Roadmap

- [x] Schematic, ERC clean
- [x] 4-layer PCB, DRC clean
- [x] LPF values corrected for the real trace capacitance
- [x] Fixed LPF against relay leakage
- [ ] PCB assembly order
- [ ] Prototype: bias, power, harmonics and thermal measurements
- [ ] Firmware: display, band control, protection, fan
- [ ] Rev 3 with the lessons from the prototype

## Credits

Topology references: the MiniPA-70/100 kit and the build write-ups by
[PD7MAA](http://pa-11019.blogspot.com/2016/11/diy-kits-70w-ssb-linear-hf-power.html),
[EA8ARX](https://ea8arx.blogspot.com/2018/06/minipa-70-step-by-step.html) and
[WA5BDU](http://wa5bdu.blogspot.com/2019/03/70-w-ebay-mosfet-hf-amplifier.html).
Thank you for sharing your measurements.

## License

Copyright © 2026 TA8BMO. Licensed under **[CC BY-NC-SA 4.0](LICENSE)**.

- ✅ Share it, build it for yourself, modify it.
- ✍️ Credit TA8BMO, and keep the TA8BMO marks on the board.
- 🔁 Publish your changes under the same license.
- 🚫 No commercial use: no selling boards, kits or amplifiers.

See [NOTICE.md](NOTICE.md) for how to give credit.

## Support

If this project helped you or you enjoyed it, you can buy me a coffee ☕

<a href="https://buymeacoffee.com/ta8bmo"><img src="https://img.shields.io/badge/Buy%20me%20a%20coffee-ta8bmo-FFDD00?style=for-the-badge&logo=buymeacoffee&logoColor=black" alt="Buy me a coffee"></a>

73 de **TA8BMO**

---

## 🇹🇷 Türkçe

> [!WARNING]
> **Bu bir taslak: henüz üretilmedi ve test edilmedi.** Tüm değerler hesaba dayanıyor,
> hiçbiri ölçülmedi. Kartı yapan kendi sorumluluğunda yapar ve yayına çıkmadan önce
> harmonikleri ölçmek zorundadır.

**MiniPA70 Rev2**, QMX+ gibi ~5 W çıkışlı QRP telsizleri 80–10 m arasında ~50 W'a çıkaran,
push-pull MOSFET'li bir lineer amplifikatör. Yaygın "MiniPA-70" kitinin devre yapısından
yola çıktım. Şemayı, 4 katmanlı kartı, bant filtrelerini, giriş uyumunu, korumaları,
TX/RX geçişini ve kontrol kısmını baştan tasarladım. Parçaları Türkiye'de bulunabilecek şekilde seçtim.

**Öne çıkanlar:**
- **Otomatik TX/RX:** RF ile tetikleme, PTT kablosu takmak şart değil.
- **Temiz çıkış:** 5 röleli eliptik alçak geçiren filtre, artı rölelerden sızan harmoniği
  bastıran sabit 36 MHz filtre.
- **Isıya göre ayarlanan bias:** bias yalnız TX'te açık.
- **Korumalar:** SWR, sıcaklık, akım ve donanım kilidi.
- **Gösterge:** Arduino Nano ve OLED ekranda güç, SWR, gerilim, akım ve sıcaklık.

**Dosyalar:**
- [`hardware/`](hardware/): KiCad 10 projesi.
- [`production/`](production/): Gerber, BOM, CPL, dizgi notları ve [sarım tablosu](production/SARIM_TABLOSU.md).
- [`docs/`](docs/): şema PDF'i, görseller ve [tasarım raporu](docs/TASARIM_RAPORU.md).

**Sipariş verirken:**
- 4 katman, 1,6 mm, katman yapısı **JLC04161H-7628**, malzeme **TG155**.
- LPF kondansatörleri **C0G, en az 500 V** olmalı.
- Kartta **dişi XT60** kullanılmalı.

**Lisans: CC BY-NC-SA 4.0.** Ticari kullanım yok. TA8BMO'ya atıf zorunlu ve kart
üzerindeki imzalar kaldırılamaz. Değiştiren, değişikliğini aynı lisansla açık paylaşır.
Ayrıntılar [NOTICE.md](NOTICE.md) dosyasında.

Proje işine yaradıysa bir kahve ısmarlayabilirsin: **[buymeacoffee.com/ta8bmo](https://buymeacoffee.com/ta8bmo)** ☕

73 de **TA8BMO**
