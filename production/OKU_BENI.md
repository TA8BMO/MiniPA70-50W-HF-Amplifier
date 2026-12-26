# Üretim dosyaları: TASLAK 11 (25 Aralık 2026, röle yalıtımı için sabit LPF eklendi)

> **Henüz sipariş vermeyin.** BNC footprint'i (A9) 25 Ara.'da direnc.net DSTK22917 çizimine göre çizildi. Kalan: dizgi firmasının stok/stackup onayı. Röle yalıtımı riski için kartta sabit 36 MHz alçak geçiren var (HATA_DEFTERI G/A5). BNC'ler (J1/J2) ve somun/pulları kullanıcı temin eder.

| Dosya | İçerik | Nasıl üretildi |
|---|---|---|
| `gerber/` | 4 katman Gerber (F, In1, In2, B), maske, pasta, serigrafi, kenar, ayrı PTH/NPTH Excellon delik dosyaları ve delik haritaları | `kicad-cli pcb export gerbers` / `export drill`, ASCII bir klasörde |
| `BOM_taslak11.csv` | 164 satır, 262 parça (C49 DNP hariç). Sütunlar: Adet; Değer; Özellik; Kılıf; Montaj; Referanslar | `hesap/bom_uret.py <kart> <csv> <netlist>` |
| `CPL_taslak11.csv` | Dizgi firmasının dizeceği 233 parçanın konumu (Designator, Mid X/Y, Layer, Rotation) | `kicad-cli pcb export pos`, ardından `hesap/cpl_uret.py` |

## Montaj sınıfları (BOM "Montaj" sütunu)

| Sınıf | Adet | Kim takar |
|---|---|---|
| SMD dizgi | 208 | Dizgi firması |
| THT dizgi | 25 | Dizgi firması ya da sen (röleler, PTT jakı CUI SJ1-3523N, **dişi** XT60PW-F (erkek -M takılırsa kutup ters olur), JST'ler, sigorta tutucu, TO-220 regülatörler, 1N5711, trimmerler, Nano soketi) |
| Elle (sarım) | 24 | Sen sararsın: LPF toroidleri, sabit LPF bobinleri LF1/LF2 (tek T50-6, 9 tur), L1, LE1/LC1, T1–T4 |
| Elle (kutu) | 3 | Q4, Q6 (IRF540N), Q9 (BD139). **Firma takmaz.** Önce kutu tabanına mika ve macunla vidalanır, sonra kart oturtulup lehimlenir. |
| Elle (yerel parça) | 2 | J1/J2 BNC direnc.net DSTK22917: sen alırsın ve lehimlersin (M12×0,75 somun + pul ayrıca) |

## Firmaya söylenmesi gerekenler

1. **4 katman, 1,6 mm, dış 1 oz, iç 0,5 oz, malzeme FR4 TG155** (JLC'de 4 katmanda zorunlu ve en yüksek seçenek; MOSFET'ler kartın hemen altında). Stackup kartta tanımlı (JLC04161H-7628 varsayımı [V]). Firmanın kendi stackup'ı farklıysa bize sorulmalı: LPF düzeltmesi (D19) yol kapasitesine göre yapıldı.
2. **1210 LPF kondansatörleri C0G/NP0 ve en az 500 V (tercihen 630 V) olmalı.** 50 V parça kesinlikle kullanılmamalı. 1 Ara. kısa web taraması: LCSC'de 630 V C0G yaygın olarak **1206** kılıfta listeleniyor (ör. Walsin 1206N101J631CT, TDK C3216C0G2J101JT000N). 1210'da 630 V C0G'yi DigiKey Knowles/KEMET gösteriyor, LCSC'de net bir karşılık bulunamadı. Stok ve fiyat doğrulanmadı. Firma 1210 bulamazsa 1206 parçalar 1210 pedine oturabilir, ama bu sorulmadan yapılmamalı.
3. **Röleler G5V-2-DC12.** Muadil gelirse pin düzeni karşılaştırılıp bize sorulmalı.
4. **R45 şönt:** 4 uçlu (Kelvin) 5 mΩ 2512.
5. **Alt yüzde de SMD var.** CPL'de "Bottom" satırları. Açı ve ayna dönüşü firmanın önizlemesinde kontrol edilmeli.

## Bilinen DRC notları (kabul edildi)

- 17 serigrafi kart kenarına yakın: J1–J4 gövde çizgileri kenardan taşıyor (konnektörler kenardan dışarı çıkıyor).
- 2 NPTH courtyard içinde.
- 1 T1 çerçevesi Q4 vida deliği üstünde.
- Bakırda ihlal ve bağlantısız ped yok.

## RF incelemesi sonrası eklenenler (25 Ara. 2026)

- **Röle yalıtımı (G/A5):** NanoVNA olmadığı için ölçülemedi. Önlem olarak LPF bankasının çıkışına sabit 36 MHz alçak geçiren eklendi (CF1–CF4 1210 C0G 500 V, LF1/LF2 T50-6). Rölelerden kaçan harmonik 56/63/84 MHz'de ek ~20/26/40 dB bastırılır [H]. NanoVNA bulunursa röle ölçümü yine de faydalı [Ö].
- **MOSFET montajı:** 10 mm ara parçayla TO-220 bacak boyu sınırda. Sırtların altına **3–4 mm alüminyum ara plaka** (üstünde mika) koyulursa bacaklar rahat yetişir. Bükmeden önce gerçek parçayla dene.
- **LPF yüksek gerilim:** SWR 3'te LPF düğümleri ~220 V tepe görebilir. Aralıklar IPC-2221 maske altı sınıfını karşılıyor; kart temiz tutulmalı, istenirse LPF bölgesine konformal kaplama.
- **Sigorta 15 A** (önce 20 A). Güç kaynağının kısa devre akımı sigortayı attıracak kadar yüksek olmalı; akım sınırlı kaynakta ters kutup diyodu (D13) ısınır.
- **Fiducial:** her yüzde 3 adet (FID1–FID6).
