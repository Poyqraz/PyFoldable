# Ölçüm ve gözlem formu: 13 inç (330,2 mm) R13 tam rotor, yüksüz montaj (boş form)

Bu form **R13** rotoruna aittir (tasarım `SA-h99-p45-t16-c12-fwd55-r73-r13sel-s3c-tip4-fs95-rt8-cf8-tf8-fl`, mafsal kimliği
`01350ebbaf24fc546b8dd64cf43d7672193d7324246eaa9dfc78e7cde5f78f26`). **Her malzeme takımı için ayrı bir form** doldurulur:
PLA takımı ve ASA takımı birbirine karıştırılmaz; ölçümleri aynı satıra yazılmaz. Formun başına takımın malzemesi elle yazılır.

Bu görev altındaki tek fiziksel iş **yüksüz montaj ve elle gözlemdir**. Yük deneyi, dönme deneyi, motor çalıştırma **yoktur**.
Hiçbir satır önceden doldurulmamıştır. "Beklenen (CAD)" sütunu tasarımın anma değeridir, gözlem değildir.

- **Önce ölç, sonra düzelt.** Bütün ölçümler basılmış hâliyle, zımparalama, delme ya da başka bir alıştırmadan **önce** alınır.
  Bir alıştırma gerekirse yalnız **bir** müdahale yapılır, ne yapıldığı (alet, yer, ne kadar) Bölüm 7'ye yazılır ve ilgili ölçüm
  müdahaleden sonra yeniden alınır; iki değer de kalır.
- Her ölçüm **üç kez** alınır; üç değer de yazılır. Hiçbir değer düzeltilmez ya da "beklenen"e yuvarlanmaz.
- Üç ayrı "katlanma sonu açısı" vardır ve birbirinin yerine yazılmaz: (1) **anma** (CAD, oynaksız: 95,00°), (2) **tolerans
  durumlarında en erken temas** (CAD, oynaklı: 94,25° bir durumda, 94,5°'de 18 durumda), (3) **fiziksel olarak ölçülen** (bu form).
  Yalnız (3) bir gözlemdir. CAD'e göre oynaklıkla ilk temas **ped değil**, mafsal içi bir kayma temasıdır (dış kanadın omzu bir
  yanak kenarına ya da dilin bir yüzü yanağa / cep tavanına); bunun gerçekte olup olmadığı K3'te sorulur.
- Fiziksel nitelik: yok. Bu form rotorun tasarlandığı gibi basılıp monte edilebildiğini, çapını ve elle katlanmasını sınar;
  dayanım, izinli devir ya da uçuşa uygunluk göstermez. PLA'nın sonuçları ASA için, ASA'nınkiler PLA için kullanılmaz.

## 0. Kayıt

| Alan | Yazılacak |
|---|---|
| Malzeme takımı (PLA / ASA) | |
| Tarih, gözleyen kişi | |
| Basılan dosyaların adı ve SHA-256'sı (iç kanat+kök, dış kanat, göbek alt, göbek üst; `manifest.json`) | |
| Kullanılan Bambu Studio proje dosyası (`R13_<PLA|ASA>_P1S04_plate<N>.3mf`) ve sürüm | |
| Yazıcı, nozül, **tabla tipi** (projede Textured PEI varsayıldı; gerçek tabla) | |
| Filament: üretici, tür, renk, parti/lot no, kurutma (süre, sıcaklık) | |
| Projeden değiştirilen ayarlar (hepsi; sıcaklıklar dahil) | |
| Baskı yönü projedeki gibi mi | |
| Destek: nerede vardı, hangi sırayla söküldü, hangi yüzeyde iz kaldı | |
| Kapalı kabin / kapak (ASA için), ortam sıcaklığı | |
| Pivot donanımı: kovan, vida, pullar, somun (ölçülen boyutlar Bölüm 2'de) | |
| Ölçü aletleri ve çözünürlükleri (kumpas, sentil, terazi, açıölçer, cetvel/şerit) | |
| Baskıdan ölçüme geçen süre | |

## 1. Parçalar (montajdan önce)

Parça kimliği: iki iç kanat **İ1, İ2**; iki dış kanat **D1, D2** olarak kalemle işaretlenir (aero yüzeye değil, kök / tablaya basan yüze).

| No | Bakılan | Nasıl | Beklenen (CAD) | 1 | 2 | 3 |
|---|---|---|---|---|---|---|
| P1 | Kütle İ1, İ2 (iç kanat + kök) | terazi, destekler sökülmüş | PLA modeli 10,03 g (ASA: yoğunluğa göre, bilinmiyor) | | | |
| P2 | Kütle D1, D2 (dış kanat) | terazi | PLA modeli 3,13 g | | | |
| P3 | Kütle göbek alt / üst | terazi | PLA modeli 5,12 / 5,15 g | | | |
| P4 | Eşleşen kanatların kütle farkı (İ1+D1) − (İ2+D2) | P1 ve P2'den | 0 (aynı parça iki kez) | | | |
| P5 | Pim deliği çapı: çatal iki yanak ve dil (her kanatta) | u ve v yönünde ayrı | 4,70 | | | |
| P6 | Mafsal kalınlığı (yuva halkası üzerinde, dört nokta) | kumpas | 4,50 | | | |
| P7 | Dil kalınlığı (delik çevresinde üç nokta) | kumpas | 1,60 | | | |
| P8 | Yarık genişliği (kılavuz yüzler arası) | sentil: delik yanında (yuva halkası seviyesi) iki nokta, ana yüzlerde iki nokta | delik yanında 2,10; ana yüzlerde 2,40 | | | |
| P9 | Kök mili çapı ve yaka çapı (iç kanat kökü) | kumpas | 8,00 / 11,00 | | | |
| P10 | Göbek yuvası çapı (iki yarı birlikte, mil yuvası) | kumpas iç çene | 8,30 (yarıçapta 0,15 boşluk) | | | |
| P11 | Göbek kelepçe delikleri (4 adet) ve delikle göbek dış kenarı arasındaki duvar | kumpas; lup ile çatlak / eksik katman | delik 3,40; duvar 1,3 (ince, işaretli) | | | |
| P12 | Dış kanat ucu: kancalanma, dudak, sarkma, eksik katman | lup | düzgün uç, kanca ve dudak yok | | | |
| P13 | Yanak dolgusu ve dil dolgusu kolları: dile / yanağa bağlı mı, çatlak, ayrılma | lup | tek parça | | | |
| P14 | Isırık kökündeki yuvarlatma (dil parçası) | lup | yuvarlak, çatlaksız | | | |
| P15 | Katlanma pedi ve karşı yüzeyi (facet) | lup: düz mü, destek izi, katman basamağı | destek izi yok | | | |
| P16 | Yarık içindeki destek tümüyle çıktı mı; kılavuz yüzlerde iz | lup | kalıntı yok | | | |
| P17 | Uzunlamasına çarpılma (her kanat düz bir yüzeyde) | sentil ile en büyük aralık | çarpılma yok | | | |

## 2. Donanım (S3C yığını; hiçbiri ölçülmedi, satın alınmadı)

| No | Parça | Beklenen (katalog / standart tablo) | Ölçülen |
|---|---|---|---|
| H1 | Kovan (pim): dış çap / iç çap / boy | 4,5 / 3,2; boy = ölçülen mafsal kalınlığı + 0,15 (en çok + 0,35) | |
| H2 | Pullar ISO 7089 M3 (2 adet / kanat): dış çap / iç çap / kalınlık | 7,0 / 3,2 / 0,5 | |
| H3 | Vida NBK SSH-M3 ultra alçak başlı (emme yüzü): baş çapı / baş yüksekliği / boy | 6,0 / 1,3 / bkz. operatör notu | |
| H4 | İnce somun ISO 4035 M3 (basınç yüzü): anahtar ağzı / yükseklik | 5,5 / 1,8 | |

## 3. Montaj

Sıra operatör notundadır. Her kanat için ayrı yazılır.

| No | Bakılan | Beklenen (CAD) | Kanat 1 | Kanat 2 |
|---|---|---|---|---|
| M1 | Dil yarığa elle girdi mi; nerede sürttü | sürtmeden girer | | |
| M2 | Kovan üç delikten elle geçti mi; hangi delikte sıkı | elle geçer | | |
| M3 | Somun sıkıldıktan sonra dış kanat elle dönüyor mu | döner | | |
| M4 | Dış kanadın yarıktaki eksenel boşluğu (dil, pim ekseni boyunca toplam gidiş-dönüş) | yaklaşık 0,50 (yarık 2,10 − dil 1,60) | | |
| M4b | Pullar ile mafsal yüzleri arasındaki toplam boşluk (kovanın mafsaldan uzunluğu) | 0,15 ile 0,35 arası | | |
| M5 | Düzlem içi boşluk (toplam gidiş-dönüş, kovan serbest) | 0,40 (anma çaplarıyla: iki delikte 0,2'şer) | | |
| M6 | Kök mili göbek yuvasına elle oturdu mu; yaka omzu yuvaya dayanıyor mu | oturur; dayanır | | |
| M7 | Göbek iki yarısı kapatılıp 4 cıvata sıkılınca kök milinde boşluk (eksenel / dönme) | elle hissedilir boşluk yok | | |
| M8 | Kelepçe cıvataları sıkılınca göbekte çatlak, ezilme (özellikle ince duvar) | yok | | |

## 4. Açık rotor: çap ve yüzey

| No | Bakılan | Nasıl | Beklenen (CAD) | 1 | 2 | 3 |
|---|---|---|---|---|---|---|
| R1 | **Uçtan uca çap** (iki dış kanat ucu, açık konum, stoplara oturmuş) | düz bir zeminde, şerit / uzun kumpas; uçların en dış noktası | **330,2** | | | |
| R2 | Her kanadın göbek ekseninden uca uzaklığı | göbek merkezi işaretlenir | 165,1 / 165,1 | | | |
| R3 | İki kanadın aynı düzlemde mi (uç yükseklik farkı) | düz zeminden yükseklik | 0 | | | |
| R4 | Açık stop teması (her kanat) | kuyruk cebin uç duvarına dayanıyor mu; ışık sızıyor mu | dayanır | | | |
| R5 | Mafsalda basamak: emme yüzü (vida başı tarafı) | tırnak ve sentil; yeri krokiye | | | | |
| R6 | Mafsalda basamak: basınç yüzü (somun tarafı) | tırnak ve sentil; yeri krokiye | | | | |
| R7 | Uçtan uca görülen açıklık (ışık geçiyor mu) | ışığa tutulur; yerleri krokiye | dar çentik ve ısırık dışında yok | | | |
| R8 | Dil ile yanaklar arasındaki dikiş (hücum ve firar kenarı); hangi seviyede ölçüldüğü yazılır | sentil | yuva halkası seviyesinde 0,25, ana yüzlerde yaklaşık 0,40 (yan başına) | | | |
| R9 | Donanımın yüzeyden taşması: vida başı (emme), somun (basınç) | kumpas derinlik çubuğu | taşar (CAD'de yığın ters çizildi; ters takılış için değer hesaplanmadı) | | | |

## 5. Elle katlama (her kanat ayrı)

Katlama **elle, yavaş** yapılır; parça zorlanmaz. Açı ölçme yöntemi yazılır (açıölçer ya da üstten fotoğraf).

| No | Bakılan | Beklenen (CAD) | Kanat 1 | Kanat 2 |
|---|---|---|---|---|
| K1 | Açıktan katlıya serbest yol: takılma, sürtme, ses; hangi açıda | serbest | | |
| K2 | 0–15° arası (kuyruk cebinden çıkarken) takılma | yok | | |
| K3 | Katlanma nerede bitti: **ped karşı yüzeye mi oturdu**, yoksa önce başka bir yer mi değdi (omuz–yanak kenarı, dil–yanak, dil–cep tavanı; neresi) | anma: ped; oynaklıkla mafsal içi kayma 94,25–94,5°'den itibaren olabilir | | |
| K4 | Katlanma sonu açısı (ölçülen, üç kez) | anma 95,00° | | |
| K5 | Katlıyken dile eksenel ve düzlem içi hafif bastırınca açı değişimi | küçük (oynaklık kadar) | | |
| K6 | Katlı dış kanat göbeğe, karşı kanada ya da karşı donanıma değiyor mu | değmez | | |
| K7 | On kez açıp kapadıktan sonra ped, karşı yüzey, yanak kenarında iz (parlama, ezilme) | iz yok ya da hafif parlama | | |
| K8 | Katlıdan açığa dönüş: takılma; açık stop yine oturuyor mu | serbest; oturur | | |

## 6. Fotoğraflar (hepsi ölçek çubuğu ile, her malzeme takımı ayrı)

1. Dört kanat parçası ayrı ayrı, uç ve mafsal yakın plan; destek izleri.
2. Açık rotor üstten, şerit metre uçtan uca görünür.
3. Mafsal açık konum: emme yüzü ve basınç yüzü dik bakış; ayrıca ışığa karşı.
4. Katlı konum: üstten ve ilk temasın olduğu yer yakın plan.
5. On açma-kapamadan sonra ped, karşı yüzey ve yanak kenarları.
6. Göbek: kök milleri oturmuş, cıvatalar sıkılı; ince duvar yakın plan.

## 7. Müdahale ve beklenmeyenler

| Ne yapıldı (tek müdahale) | Nerede | Alet / ne kadar | Tekrarlanan ölçüm no ve yeni değer |
|---|---|---|---|
| | | | |

(serbest metin; her beklenmeyen gözlem fotoğraf numarasıyla)

## 8. Yapılmayanlar

Yük uygulanmaz. Rotor döndürülmez, motora takılmaz (motor bağlantısı tasarlanmadı). Stoplara vurdurularak deneme yapılmaz.
Bu formdaki hiçbir gözlem dayanım, izinli devir ya da malzeme niteliği olarak okunmaz.
