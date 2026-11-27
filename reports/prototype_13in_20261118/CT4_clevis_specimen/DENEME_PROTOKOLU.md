# 13in-ref-CT4 çatal–dil numunesi — deneme protokolü

Deneme dört soruya yanıt arar. El uyumu, statik yük ve yorulma ayrı sorulardır; bu protokol ilk ikisini kapsar.
Hiçbir sonuç çalışma onayı değildir. Yük adımları keşif adımlarıdır: varsayılan malzeme değerleriyle seçilmiştir,
güvenli olduğu **garanti edilmez**.

Açı işareti: **+ ileri**, **− geri**; θ = 0 açık konum. Kuvvetler N, uzunluklar mm.

## Güvenlik

- Yük denemelerinde **koruyucu gözlük** takın. Basılı parça ve basılı pim uyarı vermeden kırılabilir; parça fırlayabilir.
- Kendinize doğru değil, yüzünüzden uzağa çekin. Çatalı mengeneye sıkıca bağlayın; elle tutmayın.
- Ses, beyazlama, çatlak veya kalıcı şekil görürseniz **o denemeyi durdurun**, yükü kaldırın ve yazın. Daha büyük adıma geçmeyin.
- Numuneyi motora bağlamayın, döndürmeyin.

## Gerekli aletler

- Kumpas (0,01 veya 0,02 mm; derinlik çubuğu olan), sentil takımı, açıölçer.
- **Bilinen ağırlıklar** (ör. tartılmış su şişeleri) ve ip: küçük kuvvetler asılarak uygulanır. 1 N ≈ 102 g.
- El kantarı veya yay kantarı (çözünürlüğünü yazın) ve Ø3 mm kanca veya tel: yalnız çekme denemesi için.
- Mengene ve mengene üstüne konabilen düz bir referans blok (sehim ölçümü için).
- İsteğe bağlı: Ø5 mm metal pim (silindirik pim veya matkap sapı). Yalnız 3a'nın son iki adımı için gerekir.

## Kayıt: her yük denemesi ayrı bir satırdır

`deneme_kaydi.json` içindeki `load_trials` listesine **her deneme için bir nesne** yazın (form sayfasında aynı tablo
vardır). Bir numune birden çok pimle denenebilir; pimi değiştirdiğinizde yeni satır açın.

| Alan | Ne yazılır |
|---|---|
| `test` | `çekme` (3a), `stop` (3b) veya `pim ekseni` (3c) |
| `pin_type` | `basılı` veya `metal`. Boş bırakılırsa donanım bilinmiyor sayılır ve basılı pim sınırı uygulanır |
| `pin_nominal_mm`, `pin_measured_mm` | pimin CAD çapı ve taşıma bölgesinde ölçülen çapı |
| `force_n`, `lever_mm`, `repeats` | uygulanan en büyük kuvvet, pimden kuvvetin uygulandığı yere uzaklık (boşsa 40,3 mm), tekrar sayısı |
| `residual_mm` | çekmeden sonra iki delik arası kalıcı uzama |
| `deflection_mm` | `pim ekseni` denemesinde, o kuvvette tırnağın yüksüz konuma göre sehimi |
| `stop_held` | `stop` denemesinde stop yük altında tuttu mu |
| `damaged_part`, `damage` | hasar varsa hangi parça (`pim`, `dil`, `çatal`, `klips`) ve ne görüldü |

Sınırın üstünde yapılmış bir deneme silinmez: kayıtta uyarısıyla kalır. Basılı pimle yapılan deneme metal pimle
yapılmış gibi yazılmaz.

## Soru 1: Takılıyor, dönüyor, stopa oturuyor ve katlanıyor mu?

1. `MONTAJ.md` ile takın. Pimin hangi çeşit olduğunu ve geçmesini yazın.
2. Dili geri yönde çevirin: kuyruk duvara oturmalı (`open_stop_seats`). Kuyruk duvara sıfır boşlukla tasarlanmıştır;
   açık konuma gelirken hafif bir direnç olabilir. Zorlamayın, gördüğünüzü yazın.
3. Dili ileri yönde, zorlamadan çevirin. Durduğu açıyı açıölçerle ölçün (`fold_reached_deg`) ve neyin durdurduğunu
   yazın (`fold_limit_contact`).

Model (bu **kısa numunenin** katı taraması): açık konumda örtüşme 0,000 mm³; ileri yönde
99,8° serbest (yasa 87°), ilk temas 100°
civarında. Bu sayı numuneye aittir: tam rotorun katlanma sınırı ayrı hesaplanır ve numunenin katlanması rotoru
doğrulamaz. Gerçekte neyin sınırladığını siz yazın.

## Soru 2: Uyum ve boşluk ne, çevrimlerle değişiyor mu?

1. Yanak dışından dışına kalınlığı (pim hizasında), yuva genişliğini ve dil kalınlığını ölçün.
2. Toplam eksenel boşluğu sentille ölçün (`end_play_total_mm`).
3. Çatalı mengeneye bağlayın. Yük tırnağı deliğinde, pim eksenine paralel serbest oynamayı iki yöne ölçün
   (`rocking_at_tab_mm`): referans bloğu tırnağın altına koyun, tırnağı parmakla hafifçe aşağı ve yukarı alın, iki
   konumda tırnak ile blok arasını kumpasın derinlik çubuğuyla ölçün. Tırnak deliği pimden 40,3 mm uzaktadır.
4. 50 kez açıp katlayın (`cycle_count`). 2 ve 3'ü tekrar ölçün (`end_play_after_mm`, `rocking_after_mm`).

Model (yalnız yuva boşluğundan): eksenel boşluk 0,50 mm, tırnakta oynama
1,09 mm. Pimin deliklerdeki boşluğu ve yanakların esnemesi bu sayıya dahil değildir;
ölçülen oynama daha büyük çıkabilir.

## Soru 3: Yük altında nasıl davranıyor, temas nerede başlıyor, hasar nerede başlıyor?

Her yük adımında 10 s bekleyin, yükü kaldırın, bakın. Adımlar seçilmiş sabit değerlerdir; model yalnız her denemenin
en büyük adımını denetler (aşağıdaki gerilmeler elle hesaptır, gerçek parçanın dayanımı değildir).

Bu mafsalın temas çözümü (ANSYS, keşif malzeme değerleri; ölçüm değildir) aynı adımların en büyüğünde şunu verir:

| Adım | En büyük çekme gerilmesi | Yeri | Emniyet katsayılı izin verilen değere oranı |
|---|---|---|---|
| çekme 80 N, metal pim | 13,6 MPa | çatal kökünde yuva ve stop cebi kenarı (kuyruğun girdiği cebin üstündeki ince kabuk) | %68 |
| çekme 40 N, basılı pim | 6,3 MPa | çatal kökünde yuva ve stop cebi kenarı (kuyruğun girdiği cebin üstündeki ince kabuk) | %31 |
| stop 6 N | 12,3 MPa | stop kuyruğu kökü | %61 |
| pim eksenine paralel 1 N | 11,2 MPa | çatal kökünde yuva ve stop cebi kenarı (kuyruğun girdiği cebin üstündeki ince kabuk) | %56 |

Bunlar düğüm tepe değerleridir; keskin iç köşelerde ağa bağlıdır ve gerçek parçanın dayanımı değildir. "Çözülmedi"
yazan adım için model bir şey söylemez: o adımı daha dikkatli uygulayın. **Her çekme adımından sonra bakılacak yerler:** yanak deliklerinin kenarları ve çatal kökünde yuva ve stop cebi kenarı (kuyruğun girdiği cebin üstündeki ince kabuk). İki yüze de bakın; beyazlama veya kılcal çatlak arayın.

**3c. Pim eksenine paralel yük (itki yönü) — rijitlik ve temas başlangıcı buradan ölçülür.** Çatal mengenede, kanat
düzlemi yatay. Tırnak deliğinden ağırlık asın: 0,25 → 0,5 → 1 N (25 g → 51 g → 102 g). Her
adımda tırnak ile referans blok arasını ölçün ve yüksüz ölçümle farkını `deflection_mm` olarak yazın. Önce serbest
oynama alınır (kuvvet neredeyse sıfırken sehim oynama kadar olur); sonra dil bir yanağa dayanır ve sehim kuvvetle
doğru orantılı artar: bu kırılma noktası **temas başlangıcıdır**. Üç adımı üç kez tekrarlayın (`repeats`).
Beklenen ölçek milimetre düzeyindedir ve kumpasla ölçülebilir. Model (temas çözümü): 1,0 N'de tırnak sehimi yaklaşık 2,53 mm (sıfırdan başlayan toplam sehim; pim ortalanmış, yuva boşluğu modelde). En büyük adımda (40
N·mm) yanak kökünde elle hesap 4,6 MPa (emniyet katsayılı izin verilen değere oranı: %23).

**3b. Stopa doğru yük.** Açık konumda, kanat düzlemi düşey ve stop yönü aşağı gelecek şekilde bağlayın; tırnak
deliğinden ağırlık asın: 1 → 2 → 4 → 6 N (102 g → 204 g → 408 g → 612 g). En büyük adım pim çevresinde
242 N·mm moment verir; modelde 6000 dev/dk referans durumunda
merkezkaç kuvveti kanadı stopa 333 N·mm ile bastırır. Zayıf yer stop kuyruğunun dil
tablasından çıktığı köktür: en büyük adımda kök eğilmesi 3,9 MPa (emniyet katsayılı izin verilen değere oranı: %19). Daha büyük
kuvvet uygulamayın. Her adımda dilin yerinde kalıp kalmadığını (`stop_held`) ve yük kalkınca geri gelip gelmediğini yazın.

**3a. Açıklık boyunca çekme** (merkezkaç yükünün yönü) — en son yapılır.

- Bağlamadan önce kıskaç deliği ile tırnak deliği arasını kumpasla ölçün.
- Çatalı kıskaç bloğundan mengeneye bağlayın (yanaklar ve kök mengenenin dışında kalmalı). Kancayı yük tırnağı
  deliğine takıp açıklık boyunca çekin.
- **Basılı pimle (`pin_type: basılı`):** 20 → 40 N, daha fazlası değil. Burada zayıf parça
  pimin kendisidir: en büyük adımda en ince basılı pimde eğilme
  3,4 MPa (emniyet katsayılı izin verilen değere oranı: %34). Pim kırılırsa bu mafsalın değil
  **pimin** sonucudur: `damaged_part: pim` yazın ve durun.
- **Yalnız Ø5 mm metal pimle (`pin_type: metal`):** 60 → 80 N. Metal pim
  yoksa bu adımları atlayın. En büyük adımda dilde yatak basıncı
  6,7 MPa (emniyet katsayılı izin verilen değere oranı: %33).
- Her pim için en sonda parçayı mengeneden çıkarıp kıskaç deliği ile tırnak deliği arasını yeniden ölçün: ilk ölçümle
  farkı kalıcı uzamadır (`residual_mm`). Model (temas çözümü, ANSYS MAPDL, clevis_surface_strength_20261127/fe_ct4/fe_cases.json): 80 N'de tırnak deliği yük yönünde yaklaşık 0,29 mm yer değiştirir; bunun çoğu pim boşluğunun alınmasıdır (modelde pim deliklerin ortasında başlar), esneme değildir ve pimin başlangıç konumuna bağlıdır. Bu denemede ölçülen büyüklük esneme değil **kalıcı uzamadır**.
- Karşılaştırma: tam dış kanadın (4,46 g) 6000 dev/dk referans durumundaki
  merkezkaç kuvveti modelde 206 N'dir. En büyük çekme adımının buna oranı
  %39: **bu deneme referans yüke ulaşmaz** ve bir devir için kanıt değildir.

## Soru 4: Hangi sonuç tasarımı reddeder?

| Ölçüt | Eşik | Eşiğin kaynağı |
|---|---|---|
| Hiçbir pim üç deliğe elle girmiyor | ret (delik yönü ve boyutu yeniden ele alınır) | — |
| Açık stop oturmuyor, geri yönde dönüyor veya 3b'de tutmuyor | ret | — |
| İleri katlanma | < 94° ise ret | numunenin katı taraması eksi 5° pay |
| Toplam eksenel boşluk | > 0,90 mm ise yeniden tasarım | yuva boşluğu artı 0,4 mm pay |
| Çevrimlerden sonra boşluk artışı | > 0,20 mm ise yeniden tasarım | seçilmiş değer |
| Çekmede kalıcı uzama | > 0,10 mm ise ret | seçilmiş değer |
| Çatalda veya dilde çatlak, katman ayrılması, yanak açılması | ret; yeri ve yükü yazın | — |
| Yalnız basılı pimin kırılması | mafsal reddedilmez; pim sonucu olarak kaydedilir | — |

Katlanma ve eksenel boşluk eşikleri modelden ve seçilmiş bir paydan gelir; diğer eşikler seçilmiş değerlerdir
(kumpas çözünürlüğünün birkaç katı). Hiçbiri bir standart değildir.

## Fotoğraflar

Açık konum (üstten ve alttan), en büyük katlanma, stop kuyruğu ve duvarı, pim ve klips, her yük denemesinden sonra
delik çevreleri ve yanak kökleri.

## Bu deneme neyi göstermez

- Bu bir **elle denenen, basılı pimli kısa numunedir**. Gözlemleri yalnız bu kite aittir; bir tasarıma uygulanmaz.
- Metal pimli montajın boşluğu, sürtünmesi, dayanımı veya izin verilen devri için kanıt **değildir**.
- Onaylı motorlu çalışma zarfı **yoktur**. Motorla döndürmeyin.
- Buradaki kuvvetler deneme adımlarıdır; çalışma onayı değildir. Yorulma denemesi bu paketin dışındadır.
- Önceki F1S ve F1S-R1 kitlerinin gözlemleri bu kite aktarılmaz; bu kit daha önce basılmadı.
- Fiziksel yeterlilik: yok.
