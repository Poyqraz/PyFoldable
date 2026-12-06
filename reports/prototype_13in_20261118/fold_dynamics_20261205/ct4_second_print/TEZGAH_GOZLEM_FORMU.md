# Tezgâh gözlem formu: ikinci CT4 baskısı (mevcut numune)

Bu form **eldeki CT4 numunesi** içindir (mafsal kimliği `3294b58688e6`). Amaç: elle açma-kapamadaki direncin **nerede**
ve **neden** oluştuğunu bulmak. Bu, hafif bir sürtünme ve geçme incelemesidir; **dayanım ya da motor deneyi değildir.**
Yük uygulanmaz, motor çalıştırılmaz, yanak esnetilerek hiçbir şey zorla takılmaz.

- Hiçbir satır önceden doldurulmamıştır. Ölçü aleti yoksa ilgili satır boş bırakılır ve gözlem sözle yazılır;
  **ölçülmemiş değer uydurulmaz**.
- Bu numune A1 tasarımının ya da 660 mm rotorun deneyi değildir. Buradan sürtünme katsayısı, rotor için tork ya da
  kendiliğinden açılma/kapanma sonucu çıkarılmaz.
- Önce **basıldığı gibi** durum kaydedilir. Sonra **tek bir** müdahale yapılır ve değişim ölçülür. Raybalama,
  zımpara, yağlama ve boşluk değişikliği aynı karşılaştırmada birleştirilmez.

Yönler: **u** veter, **v** açıklık, **w** pim ekseni. "Katlanma tarafı" dilin kapanırken gittiği kenardır.

## 0. Kayıt

| Alan | Yazılacak |
|---|---|
| Tarih, ölçen kişi | |
| Hangi paket / dilimleyici projesi basıldı (ad, varsa SHA-256) | |
| Yazıcı, nozül, tabla; filament (tür, renk, parti) | |
| Parçaların baskı yönü; destek nerede vardı, nasıl söküldü | |
| Baskıdan sonra yapılan her işlem (kesme, zımpara, rayba, yağ): **yoksa "yok"** | |
| Takılı pim (çentik sayısı: 0 / 1 / 2) ve klips takılı mı | |
| Ölçü aletleri ve çözünürlükleri (kumpas, mikrometre, sentil, el kantarı/dinamometre) | |
| Fotoğraf/video dosya adları | |

## 1. Parçalar ayrıyken: ölçüler (her biri üç kez)

| No | Ölçülen | Nerede, nasıl | Anma (CAD) | 1 | 2 | 3 |
|---|---|---|---|---|---|---|
| G1 | Pim deliği çapı, çatal −w yanağı | u yönünde ve v yönünde ayrı ayrı | 5,20 | | | |
| G2 | Pim deliği çapı, çatal +w yanağı | u ve v yönünde | 5,20 | | | |
| G3 | Pim deliği çapı, dil | u ve v yönünde | 5,20 | | | |
| G4 | Takılı pimin çapı | iki dik yönde, taşıma bölgesinin iki ucunda | 4,70 / 4,80 / 4,90 | | | |
| Y1 | Yarık genişliği, delik yanında | sentil; pimin iki yanında | 2,90 | | | |
| Y2 | Yarık genişliği, **katlanma tarafındaki ağızda** | sentil; ağzın iç ve dış ucunda | 2,90 | | | |
| Y3 | Yarık genişliği, stop tarafında (kök cebi) | sentil | 2,90 | | | |
| D1 | Dil kalınlığı, delik çevresi | üç noktada | 2,40 | | | |
| D2 | Dil kalınlığı, katlanma tarafı kenarında | iki noktada | 2,40 | | | |
| D3 | Dil kalınlığı, stop kuyruğunda | iki noktada | 2,40 | | | |

Yuvarlak olmayan delik: u ve v çapı arasındaki fark ayrıca yazılır. Delik içinde sırt, dikiş ya da sarkma
görülüyorsa yeri (tavan / taban / yan) yazılır.

## 2. Pim tek başına: her delikte ayrı ayrı

| No | Deneme | Nasıl | Gözlem (döner / sıkı / takılır; hangi açıda) |
|---|---|---|---|
| P1 | Pim, çatalın iki deliğinde (dil yok) | pim elle sokulur ve döndürülür | |
| P2 | Pim, yalnız dil deliğinde | dil pimin üzerinde elle döndürülür | |
| P3 | Montaj, **klips takılı değil**, çatal destekli | dil elle açılıp kapanır | |
| P4 | Montaj, **klips takılı**, çatal destekli | aynı hareket; P3'e göre fark | |
| P5 | Eksenel oynama (klipsli) — toplam geri dönüş | dil −w'ye sonra +w'ye sonuna kadar itilir; sentil | |
| P6 | Düzlem içi oynama (klipsli) — toplam geri dönüş | u ve v yönünde ayrı ayrı | |

Bir deneme parçayı zorlamayı gerektiriyorsa yapılmaz; "zorlamadan olmadı" yazılır.

## 3. Direnç nerede başlıyor, hangi yüzey sürtünüyor

Çatal mengenede ya da düz bir yüzeye bastırılmış; dil elle, **yavaş** hareket ettirilir.

| No | Gözlenen | Nasıl | Açarken | Kaparken |
|---|---|---|---|---|
| R1 | Hareketin ilk zorlaştığı açı | açık konum 0° sayılır; açı fotoğraftan ya da iletkiyle | | |
| R2 | Aynı yer her seferinde yineleniyor mu (üç deneme) | evet / hayır; açılar | | |
| R3 | Dil +w yanağına, sonra −w yanağına bastırılarak hareket | direnç hangi yanda artıyor | | |
| R4 | Sürtünen yüzeyler | dilin iki yüzüne ve kuyruk yanağına ince kalem/boya sürülür, beş kez açılıp kapanır; izin çıktığı yüzeyler ve yerleri | | |
| R5 | Yan ışıkta bakış | parlak sürtünme izi geniş bir alan mı, tek bir çizgi/nokta mı | | |
| R6 | Sert bir durma var mı | "yumuşak artan direnç" mi, "bir noktada duruyor" mu | | |

Yüzey adları: **(a)** delik duvarları (çatal −w, çatal +w, dil), **(b)** dilin −w ve +w yüzleri ile yanak iç
yüzleri, **(c)** pim başı ve klipsin oturduğu dış yüzler, **(d)** stop kuyruğu yanağı ve duvarı, **(e)** kuyruk
cebi, **(f)** dış kanat omzu ile yanak kenarları, **(g)** katlanma tarafındaki yarık ağzı, **(h)** kanat kenarları.

## 4. Tork (alet varsa)

Tork = **kuvvet × dik kol boyu**. Kuvvet, kolun ucuna **kola dik** uygulanır. Elin hissinden ya da fotoğraftan tork
yazılmaz. El kantarı/dinamometre ve bilinen bir kol yoksa bu bölüm boş bırakılır.

| Alan | Yazılacak |
|---|---|
| Kuvvet aleti, çözünürlüğü | |
| Kol boyu (pim ekseninden kuvvetin uygulandığı noktaya, dik uzaklık) ve nasıl ölçüldüğü | |
| Kuvvetin yönü (kola dik mi; değilse açısı) | |
| Pim ekseninin yönü (düşey / yatay) ve dilin ağırlığının etkisi: dil serbest bırakıldığında kendiliğinden dönüyor mu | |
| Dara: alet tek başına aynı konumda ne gösteriyor | |

| Açı | Yön | Kopma kuvveti 1 / 2 / 3 | Yavaş hareket kuvveti 1 / 2 / 3 | Not |
|---|---|---|---|---|
| 0° (açık, stopta) | kapamaya doğru | | | |
| 5° | açmaya / kapamaya | | | |
| 30° | açmaya / kapamaya | | | |
| 60° | açmaya / kapamaya | | | |
| katlı uçtan 5° önce | açmaya / kapamaya | | | |
| katlı uç | açmaya doğru | | | |

"Kopma": duran dilin harekete geçtiği andaki en büyük okuma. "Yavaş hareket": dil yavaş ve düzgün dönerken okuma.
Her satır üç kez; her okumadan önce dil geri getirilir. Okumalar arasındaki fark alet çözünürlüğünün üç katını
geçerse not edilir. Belirsizlik: alet çözünürlüğü, kol boyu ölçüm hatası ve kuvvet yönü sapması ayrı ayrı yazılır.

## 5. Tek müdahale ve sonrası

| Alan | Yazılacak |
|---|---|
| Müdahaleden önceki durumun fotoğrafları (yüzeyler, delikler, yarık ağzı) | |
| Yapılan **tek** müdahale (örn. yalnız yarık ağzındaki çapağın alınması; ya da yalnız klipsin çıkarılması) | |
| Hangi yüzeyde, hangi aletle, ne kadar | |
| Müdahaleden sonra 1.–4. bölümlerden yinelenen satırlar ve yeni değerler | |

İkinci bir müdahale yapılacaksa bu bölüm yeni bir sayfada yinelenir; önceki sonuçlar silinmez.

## 6. Bu formun ayırt etmeye çalıştığı olasılıklar

| Olasılık (varsayım) | Destekleyen gözlem | Çürüten gözlem |
|---|---|---|
| Katlanma tarafındaki yarık ağzı dar ya da çapaklı | Y2 < Y1; direnç katlı uca doğru artıyor; iz (g)'de | Y2 = Y1; direnç baştan sona aynı |
| Stoptan kopma | zorluk yalnız 0–5° arasında, kapamaya doğru | zorluk her açıda |
| Dilin bir yüzü pürüzlü | R3'te bir yanda artış; R4'te iz tek yanakta | iz iki yanakta eşit |
| Klips yığını sıkıştırıyor | P4, P3'ten belirgin zor | P3 = P4 |
| Delik/pim | P1 ya da P2'de düzensiz dönme; G1–G3'te u ≠ v | pim her delikte serbest |
| Elin tutuşu ve yerçekimi | aynı kol ve aynı yönle fark kayboluyor | fark sürüyor |

Bir olasılık desteklenirse bile neden olarak **yazılmaz**; "şu gözlemle uyumlu" diye yazılır.
