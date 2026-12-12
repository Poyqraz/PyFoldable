# Gözlem ve ölçüm formu: `SB-h231-p8-t20-c18-fwd55-r73-rf2-s13-q36` kısa mafsal numunesi

Bu form yalnız bu numuneye aittir (mafsal kimliği `cbc37af2a650`, numune kimliği `6fad3dcae61f`). Bu görev altındaki ilk
fiziksel deney **yüksüz montaj ve ölçümdür**: boyut, yuva düzlüğü, pul oturması, donanımın ölçülen boyutları, eksenel
boşluk, stop teması ve elle serbest katlanma. **Yük deneyi, dönme deneyi ve motor çalıştırma yoktur.**

- Başka bir numunenin (CT1, CT4) yük adımları, sınır değerleri ve önceki kayıtlardaki devir sayıları bu tasarıma
  **taşınmaz** ve bu formda kullanılmaz.
- Hiçbir satır önceden doldurulmamıştır. "Beklenen (CAD)" sütunu tasarımın anma değeridir; gözlem değildir.
- Basılı mastar pimler (Ø7,70 / 7,80 / 7,90) **yalnız geçme gözlemi** içindir: deliğin hangi aralıkta olduğunu
  gösterirler. Yük taşımazlar, kovanın yerine ölçü olarak yazılmazlar.
- Fiziksel nitelik: yok. Bu ölçümler numunenin tasarlandığı gibi basılıp monte edilebildiğini sınar; dayanım, izinli
  devir ya da rotor uygunluğu göstermez.

## 0. Kayıt

| Alan | Yazılacak |
|---|---|
| Tarih, ölçen kişi | |
| Yazıcı, nozül, tabla tipi | |
| Filament (üretici, tür, renk, parti), kurutma | |
| Dilimleyici ve sürümü; kullanılan proje dosyasının adı ve SHA-256'sı | |
| Referans projeden değiştirilen ayarlar (hepsi) | |
| Parçaların baskı yönü (referanstaki gibi mi) | |
| Destek: nerede vardı, nasıl söküldü, hangi yüzeyde iz kaldı | |
| Ölçü aletleri (kumpas, mikrometre, sentil takımı, komparatör) ve çözünürlükleri | |
| Ortam sıcaklığı; baskıdan ölçüme geçen süre | |

Her ölçüm **üç kez** alınır (parça her seferinde aletten çıkarılıp yeniden yerleştirilir); üç değer de yazılır.
Ortalama ve en büyük fark sonradan hesaplanır. Üç değerin farkı aletin çözünürlüğünün üç katını geçerse ölçüm
yinelenir ve nedeni not edilir. Hiçbir değer düzeltilmez ya da yuvarlanarak "beklenen"e çekilmez.

## 1. Tanımlar (oynama ölçümlerinde hangi sayının yazıldığı)

Oynama ölçümlerinde iki farklı büyüklük vardır ve hangisinin ölçüldüğü her satırda yazılır:

- **Tek yönlü yer değiştirme:** parça, kendiliğinden durduğu (ortalanmış sayılan) konumdan **bir yöne** hafifçe
  itildiğinde dayanana kadar aldığı yol. Başlangıç konumu belirsiz olduğu için tekrarlanabilirliği düşüktür.
- **Toplam geri dönüş oynaması:** parça bir yöne **sonuna kadar** itilmiş konumdan, karşı yöne **sonuna kadar**
  itilmiş konuma götürüldüğünde aldığı toplam yol. İki tek yönlü yer değiştirmenin toplamıdır. Bu formda
  **öncelikle bu** ölçülür; tek yönlü değer ancak ayrıca istenirse ve "tek yönlü" diye işaretlenerek yazılır.

Düzlem içi (u, v) oynamada sonucu **kovanın durumu** belirler; her ölçümde yazılır:

- **Kovan tutulu:** kovan, ölçüm sırasında parmakla çatal deliklerinin bir yanına dayalı tutulur ve çatala göre
  kıpırdamaz. (Somunu sıkmak kovanı tutmaz: kovan mafsaldan uzun olduğu için pullar yanaklara değil kovanın
  uçlarına dayanır.) Ölçülen yalnız **dil–kovan** boşluğudur.
  Beklenen toplam geri dönüş oynaması: 8,20 − 8,00 = **0,20 mm**.
- **Kovan serbest:** kovan çatal deliklerinde de oynayabilir (anma montajı budur: pullar yanakları değil kovanın
  uçlarını sıkar). Ölçülen **çatal–kovan** ve **dil–kovan** boşluklarının toplamıdır. Beklenen toplam geri dönüş
  oynaması: 0,20 + 0,20 = **0,40 mm**.

Beklenen değerler anma çaplarından hesaplanmıştır; basılı deliğin ve satın alınan kovanın gerçek çapı B1–B5'te
ölçülür ve beklenen değer onlarla **ayrıca** yeniden hesaplanıp yanına yazılır.

Yönler: **u** veter boyunca, **v** açıklık boyunca, **w** pim ekseni. "LE tarafı" hücum kenarı, "TE tarafı" firar
kenarı tarafıdır. "−w yüzü" vida başının, "+w yüzü" somunun bulunduğu yüzdür.

## 2. Boyutlar (montajdan önce)

| No | Ölçülen | Nerede, nasıl | Beklenen (CAD) | 1 | 2 | 3 |
|---|---|---|---|---|---|---|
| B1 | Çatal −w yanağı pim deliği çapı | u yönünde ve v yönünde, ayrı ayrı | 8,20 | | | |
| B2 | Çatal +w yanağı pim deliği çapı | u ve v yönünde | 8,20 | | | |
| B3 | Dil pim deliği çapı | u ve v yönünde | 8,20 | | | |
| B4 | Mastar pimler (yalnız geçme gözlemi) | Ø7,70 / 7,80 / 7,90 basılı pimlerden hangisi üç delikten elle geçiyor | not edilir | | | |
| B5 | Mafsal kalınlığı T | yuva halkası üzerinde dört noktada: LE, TE, iç, dış | 6,10 | | | |
| B6 | Yanak kalınlığı | her iki yanakta, halka üzerinde LE ve TE noktasında | 1,80 | | | |
| B7 | Yanaklar arası yarık genişliği | sentil ile, delik yanında ve stop tarafında | 2,50 | | | |
| B8 | Dil kalınlığı | delik çevresinde üç noktada | 2,00 | | | |
| B9 | Yuva halkası çapı | −w ve +w yüzde, cep kenarından kenara | 13,0 | | | |
| B10 | Kuyruk kökü yarıçapı | yarıçap mastarı ile, iki kökte | 2,0 | | | |

**B1–B3 için gözlem notu:** deliğin baskıdaki konumu (yatay ya da düşey eksen) Kayıt bölümünde yazılıdır. Yatay
eksenli delikte tavan sarkmış olabilir; u ve v çapları arasındaki fark ayrıca yazılır. Delik raybalanır ya da
matkapla temizlenirse bu açıkça not edilir ve ölçüm temizlikten **önce ve sonra** alınır.

## 3. Donanımın ölçülen boyutları (eldeki parçalar)

Donanım geçicidir ve satın alınmamıştır (S5: Ø8 kovan, M5 bombe başlı vida, iki pul, ince somun). Anma değerleri
tasarım varsayımıdır; **eldeki parça ölçülür**, katalog değeri yazılmaz.

| No | Ölçülen | Nasıl | Anma (varsayım) | 1 | 2 | 3 |
|---|---|---|---|---|---|---|
| D1 | Kovan dış çapı | mikrometre, iki dik yönde, iki uçta | 8,00 | | | |
| D2 | Kovan iç çapı | mastar ya da kumpas iç çene | 5,1 | | | |
| D3 | Kovan boyu | mikrometre; uç yüzleri çapaksız ve dik mi | T (B5'te ölçülen) + 0,15…0,35 | | | |
| D4 | Pul dış çapı (iki pul) | kumpas | 12,0 | | | |
| D5 | Pul delik çapı (iki pul) | kumpas iç çene | 5,3 | | | |
| D6 | Pul kalınlığı (iki pul) | mikrometre, üç noktada | 1,0 | | | |
| D7 | Pul düzlüğü | pul düz bir yüzeye konur, 0,05 mm sentil altına girmeye çalışılır | girmez | | | |
| D8 | Vida: baş çapı, baş yüksekliği, baş altından boy | kumpas | 9,5 / 2,75 / 12 | | | |
| D9 | Somun: anahtar ağzı, yükseklik | kumpas | 8,0 / 2,7 | | | |
| D10 | Kullanılan pulun türü | adı ve kaynağı yazılır (örn. 5,3 × 12 × 1,0; 5,3 × 10 × 1,0; 6,4 × 12 × 1,6) | — | | | |

**D10 için not:** 6,4 × 12 × 1,6 pul (DIN 125 A, M6 için) M5 vidada 0,70 mm kaçık durabilir. Kullanılırsa pulun
yuva halkasına göre ortalanması (kenarından cep kenarına kalan pay, dört noktada) M3'te ayrıca yazılır.

## 4. Yuva düzlüğü ve pul oturması

| No | Gözlenen | Nasıl | Beklenen | 1 | 2 | 3 |
|---|---|---|---|---|---|---|
| Y1 | −w yuva halkası düz mü | halkaya çelik cetvel kenarı ya da pulun kendisi konur; ışık boşluğu ve 0,05 mm sentil, LE–TE ve iç–dış doğrultusunda | sentil girmez | | | |
| Y2 | +w yuva halkası düz mü | aynı | sentil girmez | | | |
| Y3 | İki halka arası kalınlık farkı | B5'in dört noktası arasındaki en büyük fark | ≤ 0,10 | | | |
| Y4 | Halkanın içinde düzlemin üstünde kalan malzeme (çapak, dikiş, destek izi) | gözle ve tırnakla; yeri ve yaklaşık yüksekliği | yok | | | |
| Y5 | Pul, montajdan önce halkaya serbestçe oturuyor mu | pul halkaya konur; kenarı cebin eğimli kenarına biniyor mu | binmez (her yanda 0,5 mm pay) | | | |

## 5. Montaj, pul oturması ve eksenel boşluk

Kovan boyu **ölçülen T + 0,15…0,35 mm** olacak biçimde seçilir. Somun, pullar kovanın iki ucuna dayanana kadar
sıkılır; yanaklar sıkıştırılmaz. Sıkma torku ölçülebiliyorsa yazılır; ölçülemiyorsa "elle" yazılır.

| No | Ölçülen | Nasıl | Beklenen | 1 | 2 | 3 |
|---|---|---|---|---|---|---|
| M1 | Eksenel boşluk (donanım yığını) — **toplam geri dönüş** | pim baş tarafına sonuna kadar itilir, sonra somun tarafına sonuna kadar itilir; aradaki yol komparatörle ya da boştaki pulun altına sentille | D3 − B5 (anma 0,15…0,35) | | | |
| M2 | Baş pulu yuvasına oturuyor mu | pim baş tarafına itilmişken 0,05 mm sentil pulun altına dört noktada (LE, TE, iç, dış) girmeye çalışılır | hiçbirinde girmez | | | |
| M3 | Somun tarafı pulu yuvasına oturuyor mu; pul halkada ortalı mı | pim öbür yana itilmişken aynı deneme; pul kenarından cep kenarına kalan pay dört noktada | girmez; pay her yanda > 0 | | | |
| M4 | Dilin yanaklar arasındaki eksenel oynaması — **toplam geri dönüş** | dil −w yanağına, sonra +w yanağına dayatılır; delik yanında sentil ya da komparatör | 0,50 (2 × 0,25) | | | |
| M5 | Dilin düzlem içi oynaması, **kovan tutulu** — toplam geri dönüş | açık konumda, u ve v yönünde ayrı ayrı | 0,20 | | | |
| M6 | Dilin düzlem içi oynaması, **kovan serbest** — toplam geri dönüş | açık konumda, u ve v yönünde ayrı ayrı | 0,40 | | | |
| M7 | Kovan çatal deliklerinde elle dönüyor ve kayıyor mu | elle; sıkışma varsa hangi yanakta | döner, kayar | | | |

Montaj **üç kez** sökülüp yeniden yapılır; M1–M7 her montajda yinelenir. Üç montaj arasındaki en büyük fark yazılır.

## 6. Stop teması (açık konum)

| No | Gözlenen | Nasıl | 1 | 2 | 3 |
|---|---|---|---|---|---|
| S1 | Kuyruk, duvarına tüm yüz boyunca mı dayanıyor | kuyruk yanağına ince kalem ya da boya sürülür, dil stopa elle bastırılır, izin duvardaki yeri ve boyu yazılır (kalınlık boyunca ve yarıçap boyunca) | | | |
| S2 | Stop yüzünün baskı durumu | destek izi, sarkma, dikiş; S1'den önce fotoğraflanır | | | |
| S3 | Açık konumda dil ile çatal omzu arasındaki aralık | sentil ile, LE ve TE ucunda | | | |
| S4 | Stopa dayalıyken dil w yönünde itilince stop teması değişiyor mu | iki yöne itilerek S1 yinelenir | | | |

## 7. Elle serbest katlanma (yüksüz)

| No | Gözlenen | Nasıl | Beklenen | 1 | 2 | 3 |
|---|---|---|---|---|---|---|
| K1 | Ulaşılan serbest katlanma açısı | çatal mengenede; dilin açık ve katlı konumu aynı yerden fotoğraflanır, açı fotoğraftan ölçülür | basılan numunenin CAD taraması: 97,7° (ilk temas 99°). Tam rotorun mafsalı 1°'lik CAD taramasında 87°'ye kadar serbesttir ve 88°'de omuzdan yanak kenarına dayanır; numunede bu kenar baskı düzlüğüyle kesilmiştir. İkisi de **ölçülmüş değer değildir** | | | |
| K2 | Hareketi durduran ilk temas | adı aşağıdaki listeden; emin olunamıyorsa "belirsiz" yazılır | | | | |
| K3 | Yol boyunca sürtünen ya da takılan yer | açı ve yüzey adı | yok | | | |
| K4 | Dil +w, −w, +u, −u yönüne **sonuna kadar** itilmişken K1–K3 | dört ayrı deneme; kovanın tutulu mu serbest mi olduğu yazılır | | | | |
| K5 | Katlı konumda vida başına ve somuna anahtarla erişim | var / yok, neyin engellediği | | | | |

Temas yüzeylerinin adları: **(a)** pim deliği duvarı (çatal −w, çatal +w, dil), **(b)** baş pulu yuvası, **(c)** somun
pulu yuvası, **(d)** yanak iç yüzleri ve dil yüzleri, **(e)** stop kuyruğu yanağı ve duvarı, **(f)** kuyruk kökü
yarıçapı, **(g)** dil sekmesinin dış çevresi ile çatal kökü, **(h)** kanat kenarları (katlanmayı kapatan kenar).

## 8. Yüzey gözlemi

Her adlı yüzey ve kanat kabuğu için: destek izi, ip, sarkma, fil ayağı, katman ayrılması, eksik dolgu var mı; varsa
yeri ve boyu. Mafsal bölgesindeki kalınlaşmanın kanat yüzeyine geçişi (iç ve dış uç) elle ve yan ışıkta bakılarak
not edilir: basamak, çizgi ya da kırıklık görülüyor mu. Bu gözlem montajdan **önce** yapılır ve fotoğraflanır. Yüzey
zımparalanır ya da kesilirse ne yapıldığı yazılır.

## 9. Bu ölçümlerin sınadığı varsayımlar ve onları çürütecek gözlem

| Varsayım (CAD ve dilimleme kaydından) | Çürüten gözlem |
|---|---|
| Yuva halkaları düzdür ve iki yüzde T aralıklıdır | Y1 ya da Y2'de sentil girer; ya da Y3 0,10 mm'den büyüktür |
| Pullar yuva halkasına tam çevre oturur | M2 ya da M3'te sentil herhangi bir noktada girer; ya da Y5'te pul cep kenarına biner |
| Yanak, halka altında anma kalınlığının (1,80 mm) 0,20 mm'den fazla altına inmez | B6'da 1,60 mm'den küçük değer |
| Ø8 kovan üç delikten elle geçer | D1'de ölçülen kovan üç delikten elle geçmez (M7) |
| Düzlem içi oynama iki boşluğun toplamı kadardır | M6, B1–B3 ve D1'den hesaplanan toplamdan 0,10 mm'den çok farklıdır |
| Eksenel boşluk kovan boyuyla 0,15…0,35 arasına ayarlanabilir | M1 üç montajda bu aralıkta tutulamaz |
| Stop, kuyruk yanağının tüm yüzüyle taşır | S1'de iz yüzün yarısından azını kaplar ya da yalnız bir kenardadır |
| Basılan numune takılmadan katlanır | K3'te takılma; ya da K1, 97,7°'den 5°'den çok kısa kalır ve K2 beklenmeyen bir yüzeydir. Numune 87° dolayında omuzdan duruyorsa baskı düzlüğü o kenarı modeldeki gibi kaldırmamıştır: bu ayrıca yazılır |
| Donanım katlı konumda da sökülebilir | K5'te erişim yok |

Bir varsayım çürürse numune "tasarımdaki gibi değil" olarak kaydedilir; ölçümler yine de tamamlanır.

## 10. Bu formda olmayanlar

- **Statik yük deneyi yok.** Bu numune için yük adımları, okuma noktaları ve ret ölçütü tanımlanmamıştır. Bu
  tasarımın kendi temas çözümü yapılamamıştır (çözücü lisans sunucusu çalışmıyordu); aynı mafsalın önceki
  revizyonundaki çekme değerlendirmesi ise çözülmemiş bir temas tepesidir. CT4'ün yük adımları buraya taşınmaz.
- Dönme deneyi, motor çalıştırma, yorulma, sürünme, sıcaklık.
- Basılı mastar pimlerle yük taşıma.
