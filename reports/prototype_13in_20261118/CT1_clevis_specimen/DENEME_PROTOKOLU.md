# 13in-ref-CT1 çatal–dil numunesi — deneme protokolü

Deneme dört soruya yanıt arar. El uyumu, statik yük ve yorulma ayrı sorulardır; bu protokol ilk ikisini kapsar.
Hiçbir sonuç çalışma onayı değildir.

Açı işareti: **+ ileri**, **− geri**; θ = 0 açık konum. Kuvvetler N, uzunluklar mm.

## Güvenlik

- Yük denemelerinde **koruyucu gözlük** takın. Basılı parça ve basılı pim uyarı vermeden kırılabilir; parça fırlayabilir.
- Kendinize doğru değil, yüzünüzden uzağa çekin. Çatalı mengeneye sıkıca bağlayın; elle tutmayın.
- Numuneyi motora bağlamayın, döndürmeyin.

## Gerekli aletler

- Kumpas (0,01 veya 0,02 mm), sentil takımı, açıölçer.
- El kantarı veya yay kantarı (çözünürlüğünü yazın) ve Ø3 mm kanca veya tel.
- Mengene (çatal parçasının kıskaç bloğu için).
- İsteğe bağlı: Ø4 mm metal pim (ör. Ø4 silindirik pim veya matkap sapı). Yalnız 3a'nın son iki adımı için gerekir.

## Soru 1: Takılıyor, dönüyor, stopa oturuyor ve katlanıyor mu?

1. `MONTAJ.md` ile takın. Pimin hangi çeşit olduğunu ve geçmesini yazın.
2. Dili geri yönde çevirin: kuyruk duvara oturmalı (`open_stop_seats`). Kuyruk duvara sıfır boşlukla tasarlanmıştır;
   açık konuma gelirken hafif bir direnç olabilir. Zorlamayın, gördüğünüzü yazın.
3. Dili ileri yönde, zorlamadan çevirin. Durduğu açıyı açıölçerle ölçün (`fold_reached_deg`) ve neyin durdurduğunu
   yazın (`fold_limit_contact`).

Model (katı tarama): açık konumda örtüşme 0,000 mm³; ileri yönde
106,0° serbest (yasa 100°), ilk temas 108°
civarında. Modelde katlanmayı dış gövdenin kenarı ile çatal kökü sınırlar; gerçekte neyin sınırladığını siz yazın.

## Soru 2: Uyum ve boşluk ne, çevrimlerle değişiyor mu?

1. Yanak dışından dışına kalınlığı, yuva genişliğini ve dil kalınlığını ölçün.
2. Toplam eksenel boşluğu sentille ölçün (`end_play_total_mm`).
3. Çatalı mengeneye bağlayın. Yük tırnağı deliğinde, pim eksenine paralel serbest oynamayı iki yöne ölçün
   (`rocking_at_tab_mm`). Tırnak deliği pimden 40,3 mm uzaktadır.
4. 50 kez açıp katlayın (`cycle_count`). 2 ve 3'ü tekrar ölçün (`end_play_after_mm`, `rocking_after_mm`).

Model (yalnız yuva boşluğundan): eksenel boşluk 0,50 mm, tırnakta oynama
1,09 mm. Pimin deliklerdeki boşluğu ve yanakların esnemesi bu sayıya dahil değildir;
ölçülen oynama daha büyük çıkabilir.

## Soru 3: Yük altında nasıl davranıyor, hasar nerede başlıyor?

Her yük adımında 10 s bekleyin, yükü kaldırın, bakın. Ses, beyazlama veya çatlak görürseniz durun ve yazın.
Adımlar seçilmiş sabit değerlerdir; model yalnız her denemenin en büyük adımını denetler (aşağıdaki gerilmeler elle
hesaptır, gerçek parçanın dayanımı değildir). Yük denemesinde kullandığınız pimi yazın (`load_test_pin`).

**3a. Açıklık boyunca çekme** (merkezkaç yükünün yönü).

- Bağlamadan önce kıskaç deliği ile tırnak deliği arasını kumpasla ölçün.
- Çatalı kıskaç bloğundan mengeneye bağlayın (yanaklar ve kök bloğu mengenenin dışında kalmalı). Kancayı yük tırnağı
  deliğine takıp açıklık boyunca çekin.
- **Basılı pimle:** 20,0 → 40,0 N. Burada zayıf parça pimin kendisidir: en büyük adımda en ince
  basılı pimde eğilme 6,6 MPa (emniyet katsayılı izin verilen değere oranı: %66). Pim kırılırsa bu
  mafsalın değil **pimin** sonucudur; öyle yazın ve durun.
- **Yalnız Ø4 metal pimle:** 60,0 → 80,0 N. Metal pim yoksa bu adımları atlayın. En
  büyük adımda dilde yatak basıncı 8,3 MPa (emniyet katsayılı izin verilen değere oranı: %42),
  dil tablasının net kesitinde 1,9 MPa (emniyet katsayılı izin verilen değere oranı: %9).
- Adımlar arasında, mengenedeyken, kök bloğunun görünen yüzü ile tırnak deliği arasını ölçebilirsiniz. En sonda
  parçayı mengeneden çıkarıp kıskaç deliği ile tırnak deliği arasını yeniden ölçün: ilk ölçümle farkı kalıcı uzamadır
  (`tension_residual_mm`).
- Model (temas çözümü, sıfır boşluklu pim, ANSYS MAPDL, clevis_development_20261126/fe): 80 N'de iki delik arası esneme yaklaşık 0,06 mm'dir. Bu, kumpasla güvenilir ölçülemeyecek kadar küçüktür; bu yüzden ölçülen büyüklük esneme değil **kalıcı uzamadır**.
- Karşılaştırma: tam dış kanadın (4,04 g) 6000 dev/dk referans durumundaki
  merkezkaç kuvveti modelde 188 N'dir. En büyük çekme adımının buna oranı
  %43: **bu deneme referans yüke ulaşmaz** ve bir devir için kanıt değildir.

**3b. Stopa doğru yük.** Açık konumda, tırnak deliğinden geri (−) yönde, açıklığa dik çekin:
1,0 → 2,0 → 4,0 → 6,0 N. En büyük adım pim çevresinde 242 N·mm moment verir;
modelde 6000 dev/dk referans durumunda merkezkaç kuvveti kanadı stopa 94
N·mm ile bastırır. Zayıf yer stop kuyruğunun dil tablasından çıktığı köktür: en büyük adımda kök eğilmesi
13,0 MPa (emniyet katsayılı izin verilen değere oranı: %65). Daha büyük kuvvet uygulamayın.
Her adımda dilin stoptan ayrılıp ayrılmadığını ve yük kalkınca geri gelip gelmediğini yazın (`stop_max_n`).

**3c. Pim eksenine paralel yük** (itki yönü). Açık konumda, tırnak deliğinden pim eksenine paralel bastırın:
0,5 → 1,0 → 2,0 N (en büyük adım 81 N·mm). Her adımda tırnağın sehimini
ölçün (`flap_deflection_note`). Önce serbest oynama alınır; sonra dil bir yanağa dayanır ve sehim kuvvetle artar. Bu
yönde mafsal bilerek yumuşaktır; modelin bu yük için temas çözümü yoktur, ölçüm bu yüzden istenir. En büyük adımda
yanak kökünde elle hesap 6,1 MPa (emniyet katsayılı izin verilen değere oranı: %31).

## Soru 4: Hangi sonuç tasarımı reddeder?

| Ölçüt | Eşik | Eşiğin kaynağı |
|---|---|---|
| Hiçbir pim üç deliğe elle girmiyor | ret (delik yönü ve boyutu yeniden ele alınır) | — |
| Açık stop oturmuyor veya geri yönde dönüyor | ret | — |
| İleri katlanma | < 101° ise ret | katı tarama eksi 5° pay |
| Toplam eksenel boşluk | > 0,90 mm ise yeniden tasarım | yuva boşluğu artı 0,4 mm pay |
| Çevrimlerden sonra boşluk artışı | > 0,20 mm ise yeniden tasarım | seçilmiş değer |
| Çekmede kalıcı uzama | > 0,10 mm ise ret | seçilmiş değer |
| Herhangi bir adımda çatlak, katman ayrılması, yanak açılması | ret; yeri ve yükü yazın | — |

Katlanma ve eksenel boşluk eşikleri modelden ve seçilmiş bir paydan gelir; diğer eşikler seçilmiş değerlerdir
(kumpas çözünürlüğünün birkaç katı). Hiçbiri bir standart değildir.

## Fotoğraflar

Açık konum (üstten ve alttan), en büyük katlanma, stop kuyruğu ve duvarı, pim ve klips, her yük denemesinden sonra
delik çevreleri.

## Bu deneme neyi göstermez

- Bu bir **elle denenen, basılı pimli kısa numunedir**. Gözlemleri yalnız bu kite aittir; bir tasarıma uygulanmaz.
- Metal pimli montajın boşluğu, sürtünmesi, dayanımı veya izin verilen devri için kanıt **değildir**.
- Onaylı motorlu çalışma zarfı **yoktur**. Motorla döndürmeyin.
- Buradaki kuvvetler deneme adımlarıdır; çalışma onayı değildir. Yorulma denemesi bu paketin dışındadır.
- Önceki F1S ve F1S-R1 kitlerinin gözlemleri bu kite aktarılmaz; bu kit daha önce basılmadı.
- Fiziksel yeterlilik: yok.
