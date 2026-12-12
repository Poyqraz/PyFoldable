# Baskı ve deneme kaydı — 13in-ref-CT4 çatal–dil numunesi (paket 61a0ec8c12e5, protokol sürümü 2)

Aynı bilgiler `deneme_kaydi.json` dosyasına da yazılır. Ölçülmeyen alan boş bırakılır.

## Baskı (operatör)

| Alan | Önerilen | Gerçekten kullanılan |
|---|---|---|
| Yazıcı | ? | |
| Nozul [mm] | 0,4 | |
| Tabla | PEI | |
| Filament ürünü, üretici, lot | ? | |
| Dilimleyici ve sürüm | | |
| Katman [mm] | 0,20 | |
| Duvar döngüsü | 3 | |
| Doluluk | %100 | |
| Çatalın ve dilin baskı yönü | kenarı üzerinde, hücum kenarı yüzü tablada | |
| Destek / brim | yok / 01B'de 3 mm | |
| Önerilenden farklar | | |
| Önizleme ekran görüntüsü | | |

## Ölçümler ve gözlemler (proje sahibi)

| Alan | Değer |
|---|---|
| Kullanılan pim (CAD çapı) ve ölçülen çapı (iki yön) | |
| Diğer pimlerin ölçüsü ve geçmesi | |
| Mafsal kalınlığı / yuva genişliği / dil kalınlığı | |
| Pimin üç deliğe geçmesi | |
| Klips takıldı mı, yerinde kaldı mı | |
| Elle serbest dönüyor mu | |
| Açık stop oturuyor mu | |
| Ulaşılan ileri katlanma [°] ve sınırlayan temas | |
| Toplam eksenel boşluk (önce / sonra) | |
| Tırnakta serbest oynama (önce / sonra) | |
| Çevrim sayısı | |
| Hasar, aşınma, ses (yük denemeleri dışında) | |
| Ölçü aleti, terazi ve kuvvet ölçer çözünürlüğü | |
| Kanca ve ipin kütlesi [g] | |
| Fotoğraflar (her yük denemesinden önce ve sonra) | |

## Yük denemeleri (her deneme bir satır; `load_trials`)

Tür: çekme / stop / pim ekseni. Pim: basılı / metal. Pimi değiştirdiğinizde ve her tekrarda yeni satır açın. Kol:
pim ekseninden kuvvetin uygulandığı noktaya, kuvvete dik uzaklık (çekmede boş).

| # | Tür | Pim türü | Pim Ø nominal [mm] | Pim Ø ölçülen [mm] | En büyük kuvvet [N] | Kol [mm] | Yön sapması [°] | Bağlama (yukarı bakan yüz, pim başı) | Sehim veya kalıcı uzama [mm] | Stop tuttu mu | Klips yerinde mi | Hasar (parça ve gözlem) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 |  |  |  |  |  |  |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |  |  |  |  |  |  |
| 3 |  |  |  |  |  |  |  |  |  |  |  |  |
| 4 |  |  |  |  |  |  |  |  |  |  |  |  |
| 5 |  |  |  |  |  |  |  |  |  |  |  |  |
| 6 |  |  |  |  |  |  |  |  |  |  |  |  |
| 7 |  |  |  |  |  |  |  |  |  |  |  |  |
| 8 |  |  |  |  |  |  |  |  |  |  |  |  |
| 9 |  |  |  |  |  |  |  |  |  |  |  |  |
| 10 |  |  |  |  |  |  |  |  |  |  |  |  |
| 11 |  |  |  |  |  |  |  |  |  |  |  |  |
| 12 |  |  |  |  |  |  |  |  |  |  |  |  |

## Okuma sayfası: 3c, pim eksenine paralel yük (`readings`)

Okuma: tırnak ile referans blok arası [mm]. Yüksüz üst sınır okuması (Rüst): ______ mm.

| Nokta | Kuvvet [N] (kanca ve ip dahil) | Yön | Tekrar 1 | Tekrar 2 | Tekrar 3 |
|---|---|---|---|---|---|
| 1 | 0 | yükleme | | | |
| 2 | 0,1 | yükleme | | | |
| 3 | 0,25 | yükleme | | | |
| 4 | 0,5 | yükleme | | | |
| 5 | 0,75 | yükleme | | | |
| 6 | 1 | yükleme | | | |
| 7 | 0,75 | boşaltma | | | |
| 8 | 0,5 | boşaltma | | | |
| 9 | 0,25 | boşaltma | | | |
| 10 | 0,1 | boşaltma | | | |
| 11 | 0 | boşaltma | | | |

## Okuma sayfası: 3b, stopa doğru yük (`readings`)

| Nokta | Kuvvet [N] (kanca ve ip dahil) | Yön | Tekrar 1 | Tekrar 2 | Tekrar 3 |
|---|---|---|---|---|---|
| 1 | 0 | yükleme | | | |
| 2 | 0,25 | yükleme | | | |
| 3 | 0,5 | yükleme | | | |
| 4 | 1 | yükleme | | | |
| 5 | 2 | yükleme | | | |
| 6 | 4 | yükleme | | | |
| 7 | 6 | yükleme | | | |
| 8 | 4 | boşaltma | | | |
| 9 | 2 | boşaltma | | | |
| 10 | 1 | boşaltma | | | |
| 11 | 0,5 | boşaltma | | | |
| 12 | 0,25 | boşaltma | | | |
| 13 | 0 | boşaltma | | | |

## Okuma sayfası: 3a, çekme

| Pim (tür ve Ø) | Delikler arası, önce [mm] | Uygulanan adımlar [N] | Delikler arası, sonra [mm] | Kalıcı uzama [mm] | Gözlem |
|---|---|---|---|---|---|
| | | | | | |
| | | | | | |
| | | | | | |
