# Sarım tablosu / Winding table (taslak 11)

Tasarım değerleri `BOM_taslak11.csv` dosyasından alındı; hiçbiri prototipte ölçülmedi.
İşaretler: [H] hesap, [V] varsayım, [Ö] prototipte ölçülecek.
Design values from the BOM, not measured on a prototype yet.

## LPF bobinleri

| Filtre | Bobin | Değer | 2 × T50 (yerel) | T80 (alternatif) |
|---|---|---|---|---|
| 80 m | L101, L103 | 1,995 µH | 2 × T50-2, 14T | T80-2, 19T |
| 80 m | L102 | 1,838 µH | 2 × T50-2, 14T | T80-2, 18T |
| 40 m | L201, L203 | 1,557 µH | 2 × T50-2, 13T | T80-2, 17T |
| 40 m | L202 | 1,532 µH | 2 × T50-2, 13T | T80-2, 17T |
| 30/20 m | L301, L303 | 0,546 µH | 2 × T50-2, 7T | T80-2, 10T |
| 30/20 m | L302 | 0,386 µH | 2 × T50-2, 6T | T80-2, 8T |
| 17/15 m | L401, L403 | 0,331 µH | 2 × T50-6, 6T | T80-6, 9T |
| 17/15 m | L402 | 0,302 µH | 2 × T50-6, 6T | T80-6, 8T |
| 12/10 m | L601, L603 | 0,204 µH | 2 × T50-6, 5T | T80-6, 7T |
| 12/10 m | L602 | 0,145 µH | 2 × T50-6, 4T | T80-6, 6T |

2 × T50: iki nüve üst üste yapıştırılır. Footprint T80'i de alır; T80 daha az ısınır.

## Diğer sargılar

| Parça | Değer / sargı |
|---|---|
| LF1, LF2 (sabit 36 MHz LPF) | 324 nH: tek T50-6, 9T, 0,8 mm emaye tel |
| L1 (besleme şoku) | ~0,5–1 µH: 2 × T50-2 veya T80-2, ~10T, 1,0 mm tel (6,4 A DC) |
| T1 (giriş) | BN43-202, 2T : 1T orta uçlu |
| T2 (çıkış) | 2 × 2 FT82-43 binoküler, 1T orta uçlu : 3T (N = 3) |
| T3 (kuplör, akım) | FT82-43, 1T (hat) : 48T |
| T4 (kuplör, gerilim) | FT82-43, 48T : 1T |
| LE1 | 0,38 µH hava bobini, NanoVNA ile ayarlanır [Ö] |
| LC1 | 0 Ω köprü (gerekirse 150–180 nH), NanoVNA ile [Ö] |

## Nüve listesi

| Nüve | Adet |
|---|---|
| T50-2 | 20 |
| T50-6 | 14 |
| FT82-43 | 6 |
| BN43-202 | 1 |

Tel önerisi [V]: LPF ve L1 için 0,8–1,0 mm emaye bakır; T3/T4'ün 48 sarımlık tarafı için
0,25–0,3 mm; T1/T2 için teflon izoleli tel daha güvenli.
