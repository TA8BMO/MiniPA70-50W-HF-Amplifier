# MiniPA70 Rev2: kompakt tasarım, Türkiye tedariki ve mühendislik optimizasyonu

Tarih: 24 Kasım 2026.

| Dosya | İçerik |
|---|---|
| `minipa70_rev2.kicad_sch` | Şema (Rev1 dosyaları değiştirilmedi) |
| `minipa70_rev2_sema.pdf` | Şema PDF |
| `minipa70_rev2.net` | Netlist |
| `erc_rapor.json` | ERC sonucu |
| `hesap/rev2_hesap.py` → `hesap/REV2_HESAP_SONUC.txt` | Hesaplar |
| `BOM_REV2_TEDARIK.md` | Tedarik BOM'u |

**Durum: ÜRETİME HAZIR DEĞİL.** Hiçbir değer prototipte ölçülmedi. Footprint, PCB ve yazılım yok. Sipariş verilmedi.

**İşaretler:**
- **[H]** Hesapla doğrulandı (model + datasheet).
- **[V]** Varsayım.
- **[Ö]** Yalnız prototipte ölçülerek doğrulanabilir.

---

## Özet ve seçilen mimari

**Seçilen: Alternatif A (Ultra kompakt, ~45–50 W). B'ye yükseltme yolu açık.**

| Konu | Rev2 kararı | Gerekçe |
|---|---|---|
| Güç katı | 2 × IRF540N, T2 1T CT : **3T** (N = 3) | Doyma ~51 W konnektörde **[H]**. Tepe akım MOSFET başına 9,1 A (N = 4'te 15,4). Isı ~37 W (N = 4'te 60 W) |
| Giriş | Sabit **köprü-T ekolayzer** + tek 3 dB ped | Pedi banda göre değiştirmeye gerek kalmadı: sürüş tüm bantlarda ±1 dB içinde, QMX+ SWR ≤ 1,7 **[H]**. Bir röle ve bir ped kaldırıldı |
| LPF | **5 eliptik filtre / 4 G5V-2 röle** (80 \| 40 \| 30+20 \| 17+15 \| 12+10) | 2. harmonik ≥ 59 dB (nominal), toleransta en kötü %5 ≥ 45,6 dB **[H]**. 6 filtreye göre 3 toroid ve 1 röle az |
| LPF nüvesi | **T80-2 / T80-6** (yurt dışı, TME) | 50 W sürekli taşıyıcıda ΔT ≤ 40 K (bir pozisyonda 44 K) **[H, Q V]**. Yerel yedek 2 × T50 yalnız FT8/SSB'ye uygun |
| Röleler | Hepsi **G5V-2** (Türkiye'de stokta) | G2RL-2'den ~%60 küçük. 50 W'ta en kötü 1,5 A < 2 A **[V]** |
| Kontrol | Arduino Nano (klon, soketsiz) korundu | Gerekçe bölüm 5 |
| Güvenlik | Donanım kilidi + oransal SWR + **NTC kopma algılama (yeni, donanım)** + arızada QMX+'ın açık devre görmemesi (yeni) | Bölüm 7 |

### Alternatif A ile B karşılaştırması

| Kriter | Alternatif A (ultra kompakt) | Alternatif B (kompakt-güçlü) |
|---|---|---|
| Tahmini çıkış gücü | Doyma ~51 W **[H]**; SSB ~45 W PEP, FT8/CW 50 W **[Ö]** | Doyma ~82 W **[H]**; nominal 65 W, 10 m'de ~46 W (sürüş %71) **[H/Ö]** |
| PCB genişliği | ~125 mm | ~140 mm |
| PCB uzunluğu | ~130 mm | ~155 mm |
| En yüksek bileşen | 23 mm (T80 dik); düz yerleşimde 15 mm (T2) | 29 mm (T106 dik); düz yerleşimde 19 mm (T2 3 yığın) |
| Soğutucu | ≤ 0,88 K/W sürekli, ≤ 1,9 K/W FT8 | ≤ 0,56 K/W sürekli, ≤ 1,21 K/W FT8 |
| Fan | FT8/SSB'de fansız mümkün **[V]**; sürekli taşıyıcıda 40 mm | 60 mm fan şart |
| Tahmini verim | ~%58 (taşıyıcı) **[V]** | ~%55 **[V]** |
| FT8 güvenli güç | 50 W (MOSFET başına 18 W tepe, 8 W ortalama) | 65 W (fan ve 0,56 K/W ile) |
| Türkiye parça maliyeti | Doğrulanmış kısım ≈ 1.500–1.900 TL + LPF toroidleri + C0G + PCB/kutu (kesinleşmedi) | A + T106 nüveler (yurt dışı, daha pahalı) + büyük soğutucu + 60 mm fan; A'dan yüksek (kesinleşmedi) |
| Toplam bileşen | 239 (şemada) | ~239 (yalnız değerler ve nüveler değişir) + fan |
| Röle akım payı (G5V-2, 2 A **[V]**) | SWR 3'te 1,5 A | SWR 3'te 1,77 A (sınırda) |
| LPF nüvesi | T80 (ΔT ≤ 44 K @ 50 W) | T106 (ΔT ≤ 38 K @ 70 W) |

**Neden A:**
- Hedefin önceliklerine (boyut, güvenilirlik, temiz RF, parça bulunabilirliği) en iyi A uyuyor.
- Kart B ile aynı. B'ye geçmek için T2'yi 4T sarmak, ekolayzer değerlerini değiştirmek, soğutucuyu büyütüp fanı zorunlu yapmak ve LPF'i T106'ya çıkarmak gerekir.

---

## Aşama 1: Rev1'den kaldırılanlar ve küçültülenler

Toplam **59 parça kaldırıldı**:

| Grup | Kaldırılan | Not |
|---|---|---|
| 4 MOSFET yuvası | Q5, Q7, R20, R22, R24, R26, VR2, VR4, C10, C12, C13, C15, R31, R33 (14) | 2 MOSFET'e sabitlendi |
| 160 m | K10, C701–C713, L701–L703, U14, C40 (17) | İstenmedi |
| 6 → 5 filtre | K9, C501–C513, L501–L503 (15) | 30 m ve 20 m tek filtrede |
| Ped 2 | K4, R16, R17, R18 (4) | Ekolayzer ile gereksiz |
| Mantık | U7 (ikinci ULN2803), U4 (K1 arıza kapısı), R60/R61 | Tek ULN'e 8 kanal sığıyor. K1 artık arızada bırakılmıyor (bölüm 7) |
| G2RL-2 → G5V-2 | K2, K5–K8 | Yeniden eklendi (küçük röle) |

**Eklenenler:**
- Ekolayzer: 6 parça.
- NTC kopma ve RF algılama transistörü: 5 parça.
- LPF röle kilidi (U15): 2 parça.
- Bias sınır dirençleri: 2 parça.
- G5V-2 röleler: 5 adet.

Net azalma ~40 parça. Ayrıca 6 büyük toroid gitti, kalanlar T106/T130 yerine T80 oldu.

---

## Aşama 2: Türkiye tedariki (özet; ayrıntı `BOM_REV2_TEDARIK.md`)

**Türkiye stokunda bulunanlar:**

| Parça | Satıcı |
|---|---|
| IRF540N | direnc.net |
| G5V-2 | Özdisan, Çakır Elektronik |
| T50-2, T50-6, T130-2, FT82-43, BN43-202 | Telektronik |
| 5 mΩ şönt | direnc.net |
| LM339, 74HC595, ULN2803, TL431 | direnc.net |
| Nano klon | Robotistan |
| 40 mm fan | direnc.net |

**Türkiye stokunda bulunamayanlar** (yurt dışından, Türkiye'ye teslimli):
- T68, T80, T94, T106.
- BN-73-202.
- INA180.
- C0G ≥ 500 V kondansatörler.
- 1N5711.

**Bulunamadığı için değiştirilenler:**

| Eski | Yeni | Bedel |
|---|---|---|
| 2 mΩ şönt | 5 mΩ (yerel) + INA180A1 | Aynı 0,1 V/A ölçek. 12 A'de 0,72 W |
| BN-73-202 | BN43-202 (yerel) | 3,5 MHz'de primer reaktansı 194 Ω, sınırda ama 160 m yok |
| G2RL-2 | G5V-2 (yerel) | Daha küçük |

**Değiştirilmeyen:** C0G ≥ 500 V. Türkiye'de yalnız 50 V C0G bulundu. 50 W'ta tepe gerilim ~110 V, SWR 3'te ~220 V olduğundan 50 V parça kullanılamaz.

**Toroid eşdeğerliği:** Yalnız aynı Micrometals/Fair-Rite malzeme kodu kabul edildi. AL değeri farklı bildirilen pazar yeri setleri reddedildi.

---

## Aşama 3: Mühendislik hesapları (`REV2_HESAP_SONUC.txt`)

### 3.1 Güç katı

| | A: N = 3 | B: N = 4 |
|---|---|---|
| Rdd | 5,56 Ω | 3,13 Ω |
| Doyma (konnektör) **[H]** | ~51 W | ~82 W |
| Nominal | 45 W (0,5 dB geri), FT8/CW 50 W | 65 W (1 dB geri) |
| MOSFET tepe akımı | 9,1 A | 15,4 A |
| Idc (taşıyıcı) | 6,4 A | 9,8 A |
| Isı, sürekli taşıyıcı (η 0,58 / 0,55 **[V]**) | 37 W (MOSFET başına 18 W) | 60 W (30 W) |
| Isı, FT8 ortalaması (%45 görev) | 16 W | 27 W |
| Isı, SSB ortalaması | ~19 W | ~27 W |
| Tj − Tsoğutucu (seramik ped 0,4 K/W **[V]**) | 28 K | 46 K |
| Soğutucu sınırı (Tj ≤ 110 °C) | ≤ 82 °C | ≤ 64 °C |
| Gerekli Rsa (iç ortam 35 °C, soğutucu ≤ 70 °C), sürekli | 0,88 K/W | 0,56 K/W |
| Gerekli Rsa, FT8 | 1,9 K/W | 1,21 K/W |

**SSB ve FT8 ayrı ayrı:**
- **SSB:** A'da 45 W PEP doymanın 0,5 dB altında. Tepelerde hafif sıkışma beklenir **[Ö: iki ton IMD]**. Daha temiz SSB için 3 dB ped (~22 W) veya Iq artırımı.
- **FT8:** Sabit zarflı mod, doyma kabul edilebilir. Harmonikleri LPF bastırır. Verim ~%55–60. A'da MOSFET başına 18 W.

### 3.2 Giriş: ekolayzer, ped, gate dirençleri, geri besleme

**Köprü-T ekolayzer:**
- Sabit dirençli yapı: Ra ‖ C köprü kolu, Rb + L şönt kolu, 2 × 51 Ω.
- Alt bantlarda ~11 dB, 10 m'de ~0 dB zayıflatır.
- A için değerler: **Ra 150 Ω, C 150 pF, Rb 16 Ω, L 0,38 µH**.

Sonuç (A, 5 W QMX+ **[V]**):

| Bant | 80 | 40 | 30 | 20 | 17 | 15 | 12 | 10 |
|---|---|---|---|---|---|---|---|---|
| Gate'e ulaşan / gereken | 1,06 | 1,20 | 1,27 | 1,27 | 1,20 | 1,12 | 1,01 | 0,91 |
| QMX+ SWR | 1,0 | 1,1 | 1,1 | 1,2 | 1,3 | 1,4 | 1,5 | 1,7 |
| Ekolayzersiz oran / SWR | 12,9 / 1,5 | 9,9 / 1,8 | 7,5 / 2,1 | 5,1 / 2,3 | 3,6 / 2,5 | 2,8 / 2,6 | 2,2 / 2,7 | 1,7 / 2,7 |

- Ekolayzersiz durumda alt bantlarda 7–13 kat aşırı sürüş olurdu. Ekolayzerle tüm bantlar ±1 dB içinde.
- **Ekolayzer direnç güçleri** (7 W giriş, en kötü): giriş 51R 3,9 W, Ra 1,4 W, Rb 1,2 W, çıkış 51R 0,2 W. Dirençler buna göre seçildi.

**Diğer giriş elemanları:**
- **Tek ped (3 dB):** "Düşük güç" kademesi (~22 W). Ayar, uzun sürekli yayın ve sıcaklık sınırında yazılım kullanır.
- **Gate dirençleri:** 2,2 Ω korundu. 10 Ω'un sürüşü kestiği Rev1 raporunda gösterilmişti.
- **Geri besleme:** R4/R5 150 Ω korundu. N = 3'te taraf başına ~0,4 W.
- **R6:** 15 Ω, 3 W'a indirildi. Ekolayzerle aşırı sürüş kalmadığı için ≤ 1 W harcar.

**Salınım riskleri:** Paralel MOSFET kalmadığı için paralel salınım riski ortadan kalktı. Kalan riskler:
- Drain kaçak endüktansı ile Coss rezonansı.
- Giriş–çıkış kuplajı.

Önlemler: kısa drain yolları, karşılıklı uçlarda koaksiyel girişleri, test planı adım 4 **[Ö]**.

### 3.3 T1 / T2

| | Değer |
|---|---|
| T1 | BN43-202, 2T : 1T CT. 3,5 MHz'de primer reaktansı ~194 Ω **[V]**. Ekolayzer alt bantta zaten kayıplı, etkisi küçük |
| T2 (yerel yapım) | 2 yığın × 2 FT82-43 yan yana binoküler, 1 tur primer (bakır boru veya kalın tel, orta uçlu), 3 tur sekonder. Akı 3,5 MHz'de ~109 G **[H, Ae V]** |
| T2 (alternatif) | Eski kartın T2 tüpleri (yeniden kullanım) **[Ö]** |
| L1 | DC 6,4 A. Ferrit 43 DC ile doyabilir. Eski kartın L1'i veya T130-2 üzerinde ~10 tur 1,5 mm **[V/Ö]** |

### 3.4 LPF: gruplama ve nüve

| Seçenek | Filtre / röle | En kötü nominal H2 | Toleransta en kötü %5 H2 | Karar |
|---|---|---|---|---|
| G6 | 6 / 5 | ≥ 62,6 dB | ≥ 49,3 dB | Güvenli ama büyük |
| **G5** | **5 / 4** | **≥ 59,1 dB** | **≥ 45,6 dB** (yalnız 30+20; diğerleri ≥ 58) | **Seçildi** |
| G5b, G5c | 5 / 4 | 50–55,6 dB | 42–47 dB | Reddedildi |
| G4 | 4 / 3 | 50,0 dB | 42,0 dB | Reddedildi (harmonik payı) |

- Push-pull çift harmonikleri ayrıca ~15–25 dB bastırır **[V/Ö]**. Bu, filtre payının üstüne eklenir.
- Yasal sınır ≥ 50 dBc **[V: BTK]**.
- Notch'lar VNA ile ayarlanırsa nominal değerlere yaklaşılır.

**Nüve karşılaştırması** (50 W sürekli taşıyıcı, en kötü bobin; ΔT = (mW/cm²)^0,833, Q = 150 **[V]**):

| Nüve | Tedarik | ΔT aralığı | Akı / Amidon önerisi | Kart alanı (düz yatay) | Yükseklik |
|---|---|---|---|---|---|
| T50 | TR | 32–85 K | 1,6–2,9 | 14 mm çap | 6 mm |
| 2 × T50 | TR | 22–56 K | 1,2–2,1 | 14 mm | 11 mm |
| T68 | Yurt dışı (stok yok) | 23–57 K | 0,9–1,5 | 19 mm | 6 mm |
| **T80** | **Yurt dışı (TME)** | **17–44 K** | **0,9–1,5** | **22 mm** | **8 mm** |
| T106 | Yurt dışı | 9–23 K | 0,5–0,8 | 29 mm | 13 mm |
| T130-2 | TR | 7–18 K | 0,4–0,7 | 35 mm | 13 mm |
| Hava bobini (d 10 mm) | Tel her yerde | 10–70 K | (nüve yok) | ~10 × 30 mm | 12 mm |

- **T80 seçildi:** 15 bobinin 14'ünde ΔT ≤ 40 K. Yalnız 30+20 L2'de 44 K.
- FT8'de (%45 görev) bu değerler yarıya iner **[H]**.
- **Hava bobini:** Alt bantlarda en serin, 15–10 m'de küçük ve sıcak. Ayrıca bobinler arası kuplaj stop bandını bozabilir **[Ö]**, bu yüzden seçilmedi.

**Kondansatör zorlanması** (50 W): şönt ≤ 82 Vrms / 1,75 Arms, notch ≤ 1,1 Arms. 1210 C0G ≥ 500 V.

### 3.5 Röle akımı

| Güç | Hat akımı | SWR 3'te en kötü | G5V-2 taşıma **[V]** |
|---|---|---|---|
| 50 W | 1,00 A | 1,50 A | 2 A, yeterli |
| 70 W | 1,18 A | 1,77 A | Sınırda |

B'de K2 iki kutup paralel (zaten öyle), LPF rölelerinde pay az.

---

## Aşama 4: Rev2 şemasında yapılanlar

**Seçilen değerler:**

| Grup | Değerler |
|---|---|
| T2 | 1T CT : 3T, 2 × 2 FT82-43 veya eski T2 |
| T1 | BN43-202 |
| R6 | 15 Ω 3 W |
| Ekolayzer | RE1 51 Ω (≥ 4 W: 4 × 200 Ω 2512 paralel), RE2 51 Ω 1 W, RE3 Ra 150 Ω (2 × 300 Ω 2512), RE4 Rb 16 Ω (2 × 33 Ω 2512), CE1 150 pF C0G 500 V, LE1 0,38 µH (hava bobini) |
| Şönt | 5 mΩ + INA180A1 (U2 değeri) |
| LPF | 5 grup, `REV2_HESAP_SONUC.txt` bölüm 4. Nüveler T80-2 (80, 40, 30+20) ve T80-6 (17+15, 12+10). **1 Ara. (HATA_DEFTERI D19):** 30/20, 17/15 ve 12/10 m'de toprağa bağlı kondansatörler, karttaki yol kapasitesi kadar düşürüldü; yeni değerler `hesap/lpf_telafi.py` (YENI listesi) ve şemada. Bu üç grup için hesap sonuçları `REV2_HESAP_SONUC.txt`'teki eski değerlerle değil, bu dosyayla geçerli. |

**Bağlantı değişiklikleri:**
- U6 tek ULN2803: K1, K2, K3 (ped), fan, KB1–KB4.
- U8 595 çıkışları: BAND1–4, LVL1, FAN.
- LM339'un 4. karşılaştırıcısı: RF varlığı yerine **NTC kopma algılama**.
- RF varlığı: Q11 transistörü.
- 595 latch: U15 ile RF varken kilitli.
- Bias: VR1/VR3 üstüne seçmeli sınır dirençleri (R80/R81).

---

## Aşama 5: ERC ve netlist

**Sonuç:** ERC **0 hata, 0 uyarı** (tüm önem dereceleri açık). Netlistte **239 parça** (Rev1: 278), **153 net**, tek bağlantılı net yok. Röle sayısı 10 → 7, LPF toroidi 21 → 15.

**Temizlik:**
- 59 parça silindikten sonra ERC 90 artık buldu: bağlantısız etiketler, "bağlantı yok" işaretleri, 1 tel.
- Hepsi koordinata göre betikle silindi (`hesap/rev2_fix.py`).
- Bazı etiketler aynı noktada üst üste yığılmıştı, birkaç tur gerekti.

**Netlistte doğrulanan yollar:**

| Yol | Bağlantı |
|---|---|
| Giriş | J1 → K1 (COM) → NC: BYP_IN → K2 NC; NO: AMP_IN → ekolayzer (RE1–RE4, CE1, LE1) → EQ_OUT → K3 → ped (R13–R15) veya doğrudan → P1_OUT → LC1 → T1 |
| Güç katı | T1 → GA/GB → C3/C11 → R19/R21 (2R2) → Q4/Q6. Drain DA/DB → T2. T2 CT ← L1 |
| LPF merdiveni | AMP_OUT → K5 (80) → K6 (40) → K7 (30/20) → K8 (NO: 17/15, NC: 12/10) → LPF_OUT → T3 (kuplör) → CPL_OUT → K2 NO → RF_OUT → J2 |
| Röle sürücü | U6 tek ULN2803: 1 K1 (TX_IN_EN), 2 K2, 3 K3, 4/6/7/8 KB1–KB4, 5 fan |
| 595 | QA–QD BAND1–4, QF LVL1, QH FAN. RCLK = U15 (SR_LATCH VE RF_PRESENT_n) |
| Arıza | FAULT_n → yalnız U5 (bias). K1 artık doğrudan TX_IN_EN |
| LM339 4. karşılaştırıcı | IN− (pin 10) TEMP_H = 0,55 × TEMP, IN+ (pin 11) REF_2V5. Çıkış FAULT_n |
| RF varlığı | RF_DET → R76/R77 → Q11 → RF_PRESENT_n |

**Kendi hatam, düzeltildi:** 4. karşılaştırıcının girişlerini ilk bağladığımda TEMP_H IN+'ya, referans IN−'ye gitmişti. LM339 çıkışı IN+ < IN− iken düşer, yani normal sıcaklıkta hep arıza verirdi. ERC bunu yakalamadı; kutupları netlistten kontrol ederken fark ettim ve girişleri yer değiştirdim.

**ERC'nin göremediği ve hâlâ ölçümle doğrulanması gerekenler:** röle pin numaraları (G5V-2 datasheet), BC847 ve 74AHC1G08 sembol pinleri ile seçilecek footprint, toroid sarım yönleri.

---

## Footprint ataması ve mekanik düzen (PCB öncesi)

**Mekanik düzen (kullanıcı kararı):**
- Kutu soğutucu olarak kullanılıyor.
- IRF540N ×2 ve BD139 kartın altında, kutu tabanına yatık, seramik/mika yalıtkan + macun + yalıtkan burçla vidalı.
- Kart M3, 10 mm metal ara parçalar üzerinde (1 Ara.: 8 → 10 mm). Kart malzemesi TG170 FR4.
- İki yüzlü montaj: altta yalnız ≤ 2 mm SMD.

**Footprint durumu:**
- 247 parçanın hepsine footprint atandı (`hesap/assign_fp.py`).
- Netlistte kullanılan her pin numarasının footprint'te bir pedi olduğu betikle doğrulandı (`hesap/check_fp.py`): **sorun yok**. ERC 0.

| Grup | Footprint |
|---|---|
| Güç parçaları | IRF540N, L7805/L7808: TO-220 yatık. BD139: TO-126 yatık. MOSFET ve BD139 PCB'de alt yüze yerleştirilecek |
| LPF | Toroidler `minipa70:Toroid_T80_2xT50_Dikey`. Kondansatörler 1210 (C0G ≥ 500 V) |
| Röleler | G5V-2 (KiCad kütüphanesi) |
| Kart üzerinde sarılan parçalar (özel, `minipa70.pretty`) | T1 (BN43-202 yatık), T2 (2 × 2 FT82 binoküler; eski tüp trafosu da sığacak ped aralığı), T3/T4 (FT82 dik), L1 (T130 dik), LE1/LC1 (hava bobini 12,7 mm) |
| Güç dirençleri | 2512 1 W. 1 W'ı aşanlar paralel bölündü: RE1 ×4, RE3 ×2, RE4 ×2, R13 ×2, R14 ×2, R6 ×2 (8 yeni parça) |
| Şönt | Vishay WSK2512 Kelvin ped düzeni. Direnc.net'teki 2 uçlu 5 mΩ 2512 bu pede oturur, ölçüm uçları pedin iç tarafından alınır |
| Konnektörler | BNC dik açılı PCB tipi (J1/J2, kutu duvarına da vidalanır). Besleme 2,5 mm² lehim pedi. PTT, fan, NTC, OLED: JST-XH. Sigorta: ATO tutucu |
| Mantık | SOIC / SOT-23 / SOT-23-5. PC817: SMD-4 |

**Kılıf değişimi nedeniyle değişen parça değerleri:**
- Q1: BC327 → BC807 (SOT-23; pin sırası sembolle uyumlu).
- BAT54 → BAT54WS (SOD-323).
- 1N4148 → 1N4148W (SOD-123).
- BZX84C5V1 → MMSZ5231B (SOD-123).
- Bu dört değişikliğin Türkiye tedariki **doğrulanmadı**.

## Aşama 6: PCB yerleşim planı ve tahmini boyut

Hesaplar gerçek parça ölçülerine dayanır. Bu bir yerleşim planıdır, PCB çizilmedi.

**Parça ölçüleri [V: datasheet nominal]:**

| Parça | Ölçü |
|---|---|
| T80 | Ø20,2 × 6,35 mm; sargıyla Ø22 × 8,5 |
| G5V-2 | 20,5 × 10,1 × 11,5 mm |
| FT82-43 | Ø21 × 6,35 mm |
| BN43-202 | ~13,3 × 14 × 7,5 mm |
| TO-220 | Kart kenarında, soğutucuya yatık |
| Nano | 18 × 45 mm, soketsiz ~8 mm |
| 1210 / 2512 / SOIC | Standart |

**Bölgeler (Alternatif A):**

| Bölge | İçerik | Tahmini alan |
|---|---|---|
| 1. LPF bankası | 15 × T80 **dik** (8,5 mm kalınlık, 13 mm aralık) + 4 G5V-2 + ~60 adet 1210 C0G. 5 sıra × (3 toroid + kondansatör + röle) | 60 × 120 mm, yükseklik 23 mm |
| 2. Güç katı | 2 × TO-220 (kart kenarı), T2 (42 × 21 × 15 mm), T1, bias, R6, L1, EC3 | 60 × 50 mm |
| 3. Giriş + kuplör | K1, K3, ekolayzer, ped, LC1/CC1, T3/T4 (dik FT82), K2, dedektörler | 60 × 30 mm |
| 4. Kontrol | Nano, LM339, 595, ULN2803, 74AC74/74HC74, U5/U13/U15, TL431, INA180, PC817 × 2, konnektörler. İki yüzlü SMD | 60 × 45 mm |
| 5. Güç girişi | Sigorta, TVS, ters diyot, şönt, DPAK regülatörler (L7805/L7808) | Bölge 2–4 arasına dağıtılır |

**Tahmini kart:**

| | A | B | Rev1 (7 filtre, T106/T130, G2RL-2) |
|---|---|---|---|
| Kart | **~125 × 130 mm** | ~140 × 155 mm | ~170 × 200 mm **[V]** |
| Toroid düz yatırılırsa | ~150 × 135 mm, yükseklik 15 mm | — | — |

**LPF bobin yeri: iki nüveye ortak** (kullanıcı kararı, 24 Kasım 2026):
- Şimdilik 2 × T50 (Türkiye), ileride PCB değişmeden T80.
- Özel footprint `minipa70:Toroid_T80_2xT50_Dikey` (proje kütüphanesi `minipa70.pretty`):
  - Dik toroid için 24 × 12 mm courtyard.
  - İki delik 10,16 mm aralıklı, 1,3 mm delik, 2,5 mm ped.
  - Fab katmanında iki nüvenin dış hatları.
- 15 LPF bobinine atandı. KiCad footprint'i hatasız okudu.

| Bobin | µH | 2 × T50 | T80 |
|---|---|---|---|
| L101/L103 (80 m) | 1,995 | 14T (−2) | 19T (−2) |
| L102 | 1,838 | 14T | 18T |
| L201/L203 (40 m) | 1,557 | 13T | 17T |
| L202 | 1,532 | 13T | 17T |
| L301/L303 (30+20 m) | 0,546 | 7T | 10T |
| L302 | 0,386 | 6T | 8T |
| L401/L403 (17+15 m) | 0,331 | 6T (−6) | 9T (−6) |
| L402 | 0,302 | 6T | 8T |
| L601/L603 (12+10 m) | 0,204 | 5T | 7T |
| L602 | 0,145 | 4T | 6T |

- Tur sayıları başlangıç değeridir. Her bobin LCR ölçerle hedef µH'ye getirilir.
- Nüve değişiminden sonra filtreler NanoVNA ile yeniden ayarlanır (çentik ±%1).
- Malzeme kodu korunmalı: 80/40/30+20 m'de −2, 17+15 ve 12+10 m'de −6.
- 2 × T50 ile çalışırken yazılım kesintisiz taşıyıcıyı ~1 dakikada 3 dB pede düşürür. T80'de bu sınır kaldırılır.

**Diğer kararlar:**
- **Yükseklik (A):** En yüksek kart parçası dik T80 (23 mm). Düz yatırılırsa T2 (15 mm). Kutunun yüksekliğini zaten soğutucu ve fan (≥ 25–30 mm) belirlediği için dik yerleşim alan kazandırır.
- **Katman:** 2 katman, 2 oz bakır. Alt katman kesintisiz toprak, üst katman RF ve sinyal.
  - 4 katman RF toprağını iyileştirir ama maliyet ~2–3 kat **[V]**, boyut değişmez.
  - Öneri: 2 katman + bol via.
- **İzolasyon:**
  - J1 (giriş) ve J2 (çıkış) karşılıklı uçlarda.
  - Kontrol bölgesi T2'den en uzak köşede, tek noktadan toprağa bağlı.
  - LPF sıraları arasında toprak şeritleri.
- **Yüksek akım:**
  - 6,4 A (A) / 9,8 A (B) DC.
  - 2 oz bakırda 10 K artışla ~2,5 / 4 mm yol + iki katman döküm.
  - Güç girişi → şönt → L1 → T2 CT yolu kısa.
- **Soğutucu ve fan:**
  - A: FT8/SSB için ≤ 1,9 K/W (ör. ~100 × 50 × 25 mm profil, fansız **[V]**). Sürekli taşıyıcı için ≤ 0,9 K/W: aynı profil + 40 mm fan **[V]**.
  - B: ≤ 0,56 K/W, 100 × 60 × 30 mm + 60 mm fan.
- **Kutu tahmini:**
  - A: ~135 × 140 × 45 mm (soğutucu kutunun arka yüzü olarak).
  - B: ~150 × 165 × 55 mm.

---

## Bölüm 5: Mikrodenetleyici değerlendirmesi

| Seçenek | Alan | ADC | Frekans sayma | Türkiye | Sonuç |
|---|---|---|---|---|---|
| **Arduino Nano (klon)** | 18 × 45 mm | 8 | Timer1 + ÷8 | Robotistan ~180 TL | **Seçildi:** USB ile güncelleme ve harici kontrol, kanıtlanmış araçlar |
| ATmega328P-AU (karta gömülü) | ~15 × 20 mm | 8 | Aynı | direnc.net (fiyat doğrulanmadı) | Daha küçük, ama programlama ve USB için ayrı adaptör gerekir |
| RP2040-Zero | 18 × 23 mm | 4 (3 kullanılabilir **[V]**) | PIO ile ~60 MHz, bölücüsüz | Doğrulanamadı | ADC yetersiz (6 analog gerekli), 3,3 V seviye dönüşümü |
| ESP32-C3 SuperMini | 22 × 18 mm | 5 (doğrusal değil) | PCNT yok | Doğrulanamadı | Frekans sayımı zor |
| STM32 Black Pill | 21 × 53 mm | 10 | Timer ETR | Doğrulanamadı | Daha büyük |

**Pin haritası (Nano):**

| Pin | Görev |
|---|---|
| D2 | FAULT_n |
| D3 | PTT_n |
| D4 | RF_PRESENT_n |
| D5 | FREQ |
| D6 | TX_OUT_EN |
| D7 | TX_IN_EN |
| D8 | BIAS_EN |
| D9 | FAULT_CLR_n |
| D10 | SR_LATCH (U15 üzerinden) |
| D11 / D13 | 595 DATA / CLK |
| D12 | 595 OE |
| A0 / A1 / A2 / A3 | FWD / REV / akım / VBAT |
| A4 / A5 | I²C OLED |
| A6 | Sıcaklık |
| A7 | Butonlar |
| D0 / D1 | USB seri (harici kontrol) |

Pin çakışması yok **[H]**. Donanım SPI kullanılmamalı (D12 MISO).

---

## Bölüm 6: Bias ve ısıl kararlılık

- **Bağımsız ayar:** Her MOSFET'e bir trimmer (VR1, VR3). Q5/Q7 yuvaları kaldırıldı.
- **BD139 kompanzasyonu:** n = 6,6 (R28 5k6). Gate'te ~−7,5 mV/K **[H, Vbe katsayısı V]**. Soğutucuyu izler; hafif fazla kompanzasyon güvenli yöndür.
- **Donanımsal akım sınırlama:**
  - R80/R81 seçmeli dirençler BIAS_TOP ile trimmer arasında. MOSFET'in 100 mA'deki Vgs'i ölçüldükten sonra seçilir, gate'in çıkabileceği en yüksek gerilimi sınırlar.
  - Böylece trimmer en üste alınsa bile boşta akım yaklaşık Iq hedefinin ~3–5 katında kalır.
  - Seçim tablosu: hedef Vg,maks = Vgs(100 mA) + 0,25 V.
  - Varsayılan 0 Ω (sınır yok) **[Ö]**.
- **RX'te bias kapalı:** L7808 yalnız TX'te beslenir. Q10 RX'te ~5 ms'de boşaltır. Gate'lerde 100k pulldown.
- **Açılış ve MCU reset:** Pinler pulldown'da, bias kapalı, röleler bypass'ta, 595 OE pull-up'lı.
- **Isıl davranış (A):**
  - Sürekli taşıyıcıda MOSFET başına 18 W, Tj − Tsoğutucu 28 K.
  - 70 °C soğutucuda Tj ~98 °C.
  - Aşırı sıcaklık kilidi 79 °C soğutucuda keser.

---

## Bölüm 7: Koruma ve RF anahtarlama

**1. Arızada QMX+'ın açık devre görmesi çözüldü.**
- Rev1'de arıza K1'i bırakıyor, K2 çekili kalıyordu. QMX+ bypass yolunda açık K2 kontağını görüyordu.
- Rev2'de arıza **yalnız bias'ı keser** (U5), K1 ve K2 çekili kalır.
- QMX+ amplifikatörün sonlandırılmış girişini (ekolayzer + ped + R6) görmeye devam eder.
- Bias yokken gate salınımı ~±1,3 V'tur, MOSFET eşiğinin (2–4 V) altında kalır. Bu yüzden amplifikatör RF üretmez **[H, Vth V]**.
- K1 ve K2'yi yazılım RF bittikten sonra bırakır.

**2. RF varken röle anahtarlaması donanımla engellendi.**
- U15: 595 RCLK = SR_LATCH VE RF_PRESENT_n.
- QMX+ RF verirken bant ve ped röleleri değiştirilemez, yazılım hatasında bile.
- K1/K2 sırası yazılımda: TX başında K1 + K2 birlikte, 20 ms sonra bias. Sonda bias kapanır, 10 ms sonra K1 + K2 bırakılır.

**3. Korumalar** (LM339 eşikleri; INA180A1 + 5 mΩ ile ölçek aynı, 0,1 V/A):

| Koruma | Eşik | Durum |
|---|---|---|
| Aşırı akım | 20,1 A **[H]** | A'da normal Idc 6,4 A, pay çok büyük |
| Aşırı akım (yazılım) | 10 A | Ek önerilen eşik |
| Yüksek SWR | Oransal: REV > 0,455 FWD → SWR ~2,9–3,2 | Korundu |
| Aşırı sıcaklık | 79 °C | Korundu |
| **NTC kopması (yeni, donanım)** | 4. karşılaştırıcı: 0,55 × TEMP (IN−) > 2,5 V (IN+) | NTC açık devre (TEMP = 5 V → 2,73 V) kilidi tetikler. 0 °C'de 2,38 V, yanlış tetik yok **[H]**. −20 °C altında da tetikler (kabul) |
| NTC kısa devresi | Aşırı sıcaklık olarak görülür | Güvenli |
| FAULT kilidi | U12B + D17 | Korundu |

**4. Yanlış LPF ve röle arızası:**

| Arıza | Sonuç | Yakalanma |
|---|---|---|
| Filtre çok yüksek bant (ör. 40 m'de 12/10 filtresi; bir röle bobini kopuk) | Harmonik çıkar, donanım fark etmez | Yazılım: frekans/bant tutarlılığı. Test: periyodik spektrum |
| Filtre çok alçak bant | LPF girişinde yansıma, kuplör görmez | Yazılım: "Idc yüksek ama FWD düşük" oranı → keser |
| K2 çekmez | Kuplör açık devre görür | Oransal SWR donanımla keser |

---

## Aşama 7: Prototip test planı (Rev2)

Rev1 raporunun bölüm 9'u geçerli. Rev2'ye özel eklemeler:

1. **Ekolayzer:** VNA ile QMX+ tarafı SWR'si ve her bantta zayıflatma, amplifikatör girişi yerine 12,5 Ω eşdeğer yük takılarak. Hedef: tablo ±1 dB.
2. **LPF:** 5 filtre, röleler üzerinden VNA. Notch frekansları hedefe ±%1 ayarlanır. Geçme ölçütü: RL ≥ 20 dB, H2 ≥ 50 dB, H3 ≥ 55 dB.
3. **T80 sıcaklığı:** 50 W sürekli taşıyıcıda 10 dakika. Toroid ΔT ≤ 45 K. 2 × T50 yedeği kullanılırsa FT8 döngüsünde ölçülür.
4. **Arıza davranışı:** Arıza sırasında QMX+ SWR'si (K1/K2 çekili, bias kesik). QMX+ SWR ≤ 1,7 ve amplifikatör çıkışı < 1 W olmalı.
5. **NTC sökülü TX:** Kilit tetiklenmeli.
6. **595 kilidi:** RF varken yazılımdan bant değişikliği komutu verilir; röle değişmemeli.
7. **R80/R81 seçimi:** Her MOSFET'in 100 mA'deki Vgs'i ölçülür, sınır direnci seçilir. Trimmer en üstteyken boşta akım ölçülür.

---

## Hesap ile ölçüm ayrımı

**Hesaplanan [H]:**
- Doyma gücü ve akımlar.
- Ekolayzer yanıtı ve QMX+ SWR'si (model).
- LPF yanıtı, toleransı ve zorlanmaları.
- Nüve akısı ve ısınma tahmini (Q varsayımıyla).
- Röle akımları.
- Eşikler.
- Rsa gereksinimleri.

**Yalnız ölçülebilir [Ö]:**
- Gerçek kazanç, güç, verim ve IMD.
- Salınım yokluğu.
- Gerçek toroid ve transformatör ısınması.
- Röle ve PCB parazitiklerinin LPF'e etkisi.
- QMX+'ın gerçek çıkışı ve davranışı.
- Soğutucunun gerçek Rsa'sı.
