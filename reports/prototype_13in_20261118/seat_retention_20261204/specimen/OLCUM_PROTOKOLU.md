# Ölçüm protokolü: `SB-h231-p8-t20-c18-fwd55-r73-rf2-s13` kısa mafsal numunesi

Bu protokol yalnız bu numuneye aittir. Başka bir numunenin (CT1, CT4) yük adımları, sınır değerleri ve sonuçları buraya
taşınmaz. Burada **yük deneyi yoktur**: ölçülen şeyler boyut, boşluk, oturma, stop ve katlanmadır. Hiçbir satır önceden
doldurulmamıştır; "beklenen" sütunu CAD anma değeridir, gözlem değildir.

Fiziksel nitelik: yok. Bu ölçümler numunenin tasarlandığı gibi basılıp monte edilebildiğini sınar; dayanım, izinli
devir ya da rotor uygunluğu göstermez.

## 0. Kayıt

| Alan | Yazılacak |
|---|---|
| Tarih, ölçen kişi | |
| Yazıcı, nozül, tabla tipi | |
| Filament (üretici, tür, renk, parti), kurutma | |
| Dilimleyici ve sürümü; kullanılan proje dosyasının adı ve SHA-256'sı | |
| Referans projeden değiştirilen ayarlar (hepsi) | |
| Destek: nerede vardı, nasıl söküldü, hangi yüzeyde iz kaldı | |
| Ölçü aletleri (kumpas, mikrometre, sentil takımı, mastar pim) ve çözünürlükleri | |
| Ortam sıcaklığı; baskıdan ölçüme geçen süre | |

Her ölçüm **üç kez** alınır (parça her seferinde aletten çıkarılıp yeniden yerleştirilir); üç değer de yazılır. Ortalama
ve en büyük fark sonradan hesaplanır. Üç değerin farkı aletin çözünürlüğünün üç katını geçerse ölçüm tekrarlanır ve
nedeni not edilir.

## 1. Boyutlar (montajdan önce)

Yönler: **u** veter boyunca (baskıda yukarı), **v** açıklık boyunca, **w** pim ekseni. "LE tarafı" hücum kenarı
tarafıdır (baskıda tablaya yakın), "TE tarafı" firar kenarı tarafıdır.

| No | Ölçülen | Nerede, nasıl | Beklenen (CAD) | 1 | 2 | 3 |
|---|---|---|---|---|---|---|
| B1 | Çatal −w yanağı pim deliği çapı | u yönünde ve v yönünde, ayrı ayrı | 8,20 | | | |
| B2 | Çatal +w yanağı pim deliği çapı | u ve v yönünde | 8,20 | | | |
| B3 | Dil pim deliği çapı | u ve v yönünde | 8,20 | | | |
| B4 | Mastar pimler | Ø7,70 / 7,80 / 7,90 basılı pimlerden hangisi üç delikten elle geçiyor | not edilir | | | |
| B5 | Kovan (ya da pim) dış çapı | mikrometre, iki dik yönde | 8,00 | | | |
| B6 | Mafsal kalınlığı T | yuva halkası üzerinde dört noktada: LE, TE, iç, dış | 6,10 | | | |
| B7 | Yanak kalınlığı | her iki yanakta, halka üzerinde LE ve TE noktasında | 1,80 | | | |
| B8 | Yanaklar arası yarık genişliği | sentil ile, delik yanında ve stop tarafında | 2,50 | | | |
| B9 | Dil kalınlığı | delik çevresinde üç noktada | 2,00 | | | |
| B10 | Yuva halkası çapı | −w ve +w yüzde, cep kenarından kenara | 13,0 | | | |
| B11 | LE tarafı cep derinliği | −w ve +w yüzde, derinlik çubuğu ile | not edilir (dilimleme incelemesinde cep kenarı yüksekliği 0,68 ve 0,75) | | | |
| B12 | Kuyruk kökü yarıçapı | yarıçap mastarı ile, iki kökte | 2,0 | | | |
| B13 | Pul dış çapı ve kalınlığı | iki pul | 12,0 × 1,0 | | | |

**B1–B3 için gözlem notu:** delik baskıda yatay eksenlidir; tavanı (u yönünde üst nokta) sarkmış olabilir. u ve v
çapları arasındaki fark ayrıca yazılır; delik raybalanırsa ya da matkapla temizlenirse bu açıkça not edilir ve ölçüm
temizlikten önce ve sonra alınır.

## 2. Montaj ve eksenel boşluk

Donanım geçicidir (S5: Ø8 kovan, M5 vida, iki adet Ø12 × 1 pul, somun). Kovan boyu **ölçülen T + 0,15…0,35 mm**
olacak biçimde seçilir; seçilen boy yazılır. Somun, pullar kovanın iki ucuna dayanana kadar sıkılır; yanaklar
sıkıştırılmaz.

| No | Ölçülen | Nasıl | Beklenen | 1 | 2 | 3 |
|---|---|---|---|---|---|---|
| M1 | Seçilen kovan boyu | mikrometre | T + 0,15…0,35 | | | |
| M2 | Eksenel boşluk | pim baş tarafına itilmişken somun tarafındaki pulun altına sentil; dört noktada | 0,15…0,35 | | | |
| M3 | Baş pulu yuvasına oturuyor mu | pim baş tarafına itilmişken 0,05 mm sentil pulun altına dört noktada (LE, TE, iç, dış) girmeye çalışılır | hiçbirinde girmez | | | |
| M4 | Somun tarafı pulu yuvasına oturuyor mu | pim öbür yana itilmişken aynı deneme | hiçbirinde girmez | | | |
| M5 | Pul cebin kenarına biniyor mu | LE tarafında gözle ve tırnakla: pulun kenarı cep duvarına dayanıyor mu | dayanmaz (0,5 mm pay) | | | |
| M6 | Dilin yanaklar arasındaki toplam eksenel oynaması | sentil ile, delik yanında | 0,50 (2 × 0,25) | | | |
| M7 | Dilin düzlem içi oynaması | açık konumda, u ve v yönünde elle itilerek, komparatör ya da sentil ile | ≈ 0,20 | | | |

Montaj **üç kez** sökülüp yeniden yapılır; M2–M7 her montajda yinelenir. Üç montaj arasındaki en büyük fark yazılır.

## 3. Stop oturması (açık konum)

| No | Gözlenen | Nasıl | 1 | 2 | 3 |
|---|---|---|---|---|---|
| S1 | Kuyruk, duvarına tüm yüz boyunca mı dayanıyor | kuyruk yanağına ince kalem ya da boya sürülür, dil stopa bastırılır, izin duvardaki yeri ve boyu yazılır (kalınlık boyunca ve yarıçap boyunca) | | | |
| S2 | Açık konumda dil ile çatal omzu arasındaki aralık | sentil ile, LE ve TE ucunda | | | |
| S3 | Stopa dayalıyken dil w yönünde itilince stop teması değişiyor mu | iki yöne itilerek S1 yinelenir | | | |

## 4. Katlanma (elle, yüksüz)

| No | Gözlenen | Nasıl | Beklenen | 1 | 2 | 3 |
|---|---|---|---|---|---|---|
| K1 | Ulaşılan katlanma açısı | çatal mengenede; dilin açık ve katlı konumu aynı yerden fotoğraflanır, açı fotoğraftan ölçülür | basılan numunenin CAD taraması: 97,7°. Tam rotorun mafsalı 87,25°'de omuzdan yanak kenarına dayanır; numunede bu kenar baskı düzlüğüyle kesilmiştir. İkisi de **rotorun açısı değildir** | | | |
| K2 | Hareketi durduran ilk temas | adı aşağıdaki listeden; emin olunamıyorsa "belirsiz" yazılır | | | | |
| K3 | Yol boyunca sürtünen ya da takılan yer | açı ve yüzey adı | yok | | | |
| K4 | Dil +w, −w, +u, −u yönüne itilmişken K1–K3 | dört ayrı deneme | | | | |
| K5 | Katlı konumda vida başına ve somuna anahtarla erişim | var / yok, neyin engellediği | | | | |

Temas yüzeylerinin adları: **(a)** pim deliği duvarı (çatal −w, çatal +w, dil), **(b)** baş pulu yuvası, **(c)** somun
pulu yuvası, **(d)** yanak iç yüzleri ve dil yüzleri, **(e)** stop kuyruğu yanağı ve duvarı, **(f)** kuyruk kökü
yarıçapı, **(g)** dil sekmesinin dış çevresi ile çatal kökü, **(h)** kanat kenarları (katlanmayı kapatan kenar).

## 5. Yüzey gözlemi

Her adlı yüzey için: destek izi, ip, sarkma, fil ayağı, katman ayrılması, eksik dolgu var mı; varsa yeri ve boyu. Bu
gözlem montajdan **önce** yapılır ve fotoğraflanır. Yüzey zımparalanır ya da kesilirse ne yapıldığı yazılır.

## 6. Bu ölçümlerin sınadığı varsayımlar ve onları çürütecek gözlem

| Varsayım (CAD ve dilimleme kaydından) | Çürüten gözlem |
|---|---|
| Pullar yuva halkasına tam çevre oturur | M3 ya da M4'te sentil herhangi bir noktada girer; ya da M5'te pul cep kenarına biner |
| Yuva halkası düzdür ve iki yüzde T aralıklıdır | B6'da dört nokta arasında 0,10 mm'den büyük fark |
| Yanak, halka altında hiçbir yerde anma kalınlığından ince değildir | B7'de 1,60 mm'den küçük değer |
| Ø8 kovan üç delikten elle geçer, boşluk 0,2 mm dolayındadır | kovanın kendisi (B5'te ölçülen) üç delikten elle geçmez; ya da M7 0,4 mm'den büyüktür. B4'teki mastar pimler yalnız deliğin hangi aralıkta olduğunu gösterir |
| Eksenel boşluk kovan boyuyla 0,15…0,35 arasına ayarlanabilir | M2 üç montajda bu aralıkta tutulamaz |
| Stop, kuyruk yanağının tüm yüzüyle taşır | S1'de iz yüzün yarısından azını kaplar ya da yalnız bir kenardadır |
| Basılan numune takılmadan katlanır ve 87° dolayında durmaz | K3'te takılma; ya da K1, 97,7°'den 5°'den çok kısa kalır ve K2 beklenmeyen bir yüzeydir. Numune 87° dolayında omuzdan duruyorsa baskı düzlüğü o kenarı modeldeki gibi kaldırmamıştır: bu ayrıca yazılır |
| Donanım katlı konumda da sökülebilir | K5'te erişim yok |

Bir varsayım çürürse numune "tasarımdaki gibi değil" olarak kaydedilir; ölçümler yine de tamamlanır ve hiçbir değer
düzeltilmez.

## 7. Bu protokolde olmayanlar

- **Statik yük deneyi yok.** Bu numunenin fikstür durumu için en çok tek bir temas çözümü vardır (sekme deliğinden
  tek kuvvet, referans yük noktasının tamamı; sayılıp sayılmadığı kaydın README dosyasındadır). Yük adımları, okuma noktaları ve ret ölçütü tanımlanmamıştır; alt
  yüklere doğrusal ölçekleme temas problemi için geçerli sayılmaz. Statik protokol, kullanılacak gerçek donanım ve
  kendi adımlarındaki çözümlerle ayrıca hazırlanmalıdır.
- Dönme deneyi, motor çalıştırma, yorulma, sürünme, sıcaklık.
- Basılı mastar pimlerle yük taşıma: yalnız geçme ve katlanma denemesi içindir.
