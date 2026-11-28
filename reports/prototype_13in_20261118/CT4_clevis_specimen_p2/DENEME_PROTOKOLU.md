# 13in-ref-CT4 çatal–dil numunesi — deneme protokolü (sürüm 2)

Paket kimliği `61a0ec8c12e5`. Parçalar `CT4_clevis_specimen` paketinin (kimlik `b18c479d89c6`) parçalarıdır; **geometri değişmedi**, yalnız protokol ve model değerleri güncellendi.

Deneme dört ayrı işi birbirinden ayırır. Her biri ayrı kaydedilir ve biri diğerinin yerine geçmez:

| İş | Bölüm | Ne öğrenilir |
|---|---|---|
| Uyum gözlemi | Soru 1 ve 2 | hangi pim giriyor, stop oturuyor mu, katlanma, boşluklar |
| Rijitlik ve temas karşılaştırması | 3c ve 3b, yükleme ve boşaltma okumaları | serbest oynama ile esneme ayrımı; modelin rijitliği |
| Kalıcı şekil değişimi | her yük denemesinin sonunda yüksüz okuma, 3a'da kalıcı uzama | yük kalkınca geri geliyor mu |
| Tahribatlı karakterizasyon | **bu protokolde yoktur** | kırılma yükü burada aranmaz; istenirse ayrı, tek kullanımlık bir deneme olarak planlanır |

Hiçbir sonuç çalışma onayı değildir. Yük adımları keşif adımlarıdır: varsayılan malzeme değerleriyle seçilmiştir,
güvenli olduğu **garanti edilmez**. Bir adımın modelde çözülmemiş olması o adımda hasar olacağını göstermez; yalnız
modelin o adım için bir şey söylemediğini gösterir.

Açı işareti: **+ ileri**, **− geri**; θ = 0 açık konum. Kuvvetler N, uzunluklar mm. Yönler menteşe çerçevesindedir:
**u** veter boyunca firar kenarına, **v** açıklık boyunca dışa (uca), **w** pim ekseni boyunca pim başından klipse.
Pim ekseni rotor miline göre 14,6° eğiktir; bu yüzden "kanat düzlemi" yerine aşağıda her
bağlama parçanın görünen yüzleriyle tarif edilir.

## Güvenlik ve durma koşulları

- Yük denemelerinde **koruyucu gözlük** takın. Basılı parça ve basılı pim uyarı vermeden kırılabilir; parça fırlayabilir.
- Kendinize doğru değil, yüzünüzden uzağa çekin. Çatalı mengeneye sıkıca bağlayın; elle tutmayın.
- **Durma koşulları:** ses, beyazlama, çatlak, katman ayrılması, klipsin yerinden oynaması, yükü kaldırınca geri
  gelmeyen şekil veya bir önceki adıma göre beklenmedik büyük sıçrama. Biri görülürse **o denemeyi durdurun**, yükü
  kaldırın, fotoğraf çekin ve yazın. Daha büyük adıma geçmeyin.
- Numuneyi motora bağlamayın, döndürmeyin.

## Gerekli aletler

- Kumpas (0,01 veya 0,02 mm; derinlik çubuğu olan), sentil takımı, açıölçer, gönye veya su terazisi.
- **Bilinen küçük ağırlıklar** ve ip: 3c ve 3b'de kuvvet asılarak uygulanır. 1 N ≈ 102 g; en küçük adım 0,1 N ≈ 10 g.
  1 g çözünürlüklü bir mutfak terazisiyle tartılmış ağırlıklar yeterlidir. **Kanca ve ipin kütlesini tartın**: adımın
  kütlesine dahildir (ör. kanca 3 g ise 10 g'lık adım için 7 g eklenir).
- El kantarı veya yay kantarı (çözünürlüğünü yazın) ve Ø3 mm kanca veya tel: yalnız çekme denemesi için.
- Mengene ve mengene üstüne konabilen düz bir referans blok (okuma için).
- İsteğe bağlı: Ø5 mm metal pim (silindirik pim veya matkap sapı). 3a'nın metal pimli adımları için gerekir;
  3b ve 3c istenirse metal pimle de tekrarlanabilir (ayrı yapılandırma, ayrı satır). Metal pim yoksa hiçbiri yapılmaz.

Tek okumanın belirsizliği ±0,05 mm **alınmıştır** (seçilmiş değer; ölçülmüş değildir). Kendi
tekrarlarınızın yayılımı bundan büyükse onu yazın: karşılaştırma ona göre yapılır.

## Kayıt: her yük denemesi ayrı bir satırdır

`deneme_kaydi.json` içindeki `load_trials` listesine **her deneme (her tekrar ve her pim) için bir nesne** yazın.

| Alan | Ne yazılır |
|---|---|
| `test` | `çekme` (3a), `stop` (3b) veya `pim ekseni` (3c) |
| `pin_type` | `basılı` veya `metal`. Boş bırakılırsa donanım bilinmiyor sayılır ve basılı pim sınırı uygulanır |
| `pin_nominal_mm`, `pin_measured_mm` | pimin CAD çapı ve taşıma bölgesinde ölçülen çapı |
| `force_n` | o denemede uygulanan **en büyük** kuvvet (kanca ve ip dahil) |
| `lever_mm` | pim ekseninden kuvvetin uygulandığı noktaya, **kuvvete dik** uzaklık. Tırnak deliğinden asıldıysa 40,3 mm. `stop` ve `pim ekseni` denemelerinde **yazılmalıdır**: değerlendirme kuvvete değil pim çevresindeki momente göre yapılır. `çekme` denemesinde yük hattı pimden geçer; kol yazılmaz |
| `off_axis_deg` | yük yönünün bu protokoldeki yönden sapması (derece; ölçülmediyse boş) |
| `fixture` | bağlama: hangi yüz yukarı bakıyordu, pim başı neredeydi, ağırlık mı kantar mı |
| `readings` | yükleme ve boşaltma noktaları: `[[kuvvet N, okuma mm], …]`, yapıldığı sırayla; ilk ve son satır yüksüz okuma |
| `deflection_mm` | `pim ekseni` denemesinde en büyük adımdaki okuma ile ilk yüksüz okumanın farkı |
| `residual_mm` | çekmeden sonra iki delik arası kalıcı uzama |
| `stop_held` | `stop` denemesinde stop yük altında tuttu mu |
| `damaged_part`, `damage` | hasar varsa hangi parça (`pim`, `dil`, `çatal`, `klips`) ve ne görüldü |

Protokolün dışında yapılmış bir deneme (daha büyük kuvvet, daha uzun kol, başka yön) **silinmez**: kayıtta uyarısıyla
kalır. Basılı pimle yapılan deneme metal pimle yapılmış gibi yazılmaz. Yalnız basılı pimin kırılması pimin sonucudur
(`damaged_part: pim`); dil veya yanak hasarı ayrı yazılır.

## Sıra

Soru 1 (montaj ve katlanma) → Soru 2 (boşluk) → 3c (pim eksenine paralel küçük yükler) → 3b (stopa doğru yük) → 3a
(çekme). Sıra küçük yükten büyüğe gider; çekme en sondadır çünkü pimi ve delikleri en çok o yükler. **Her yük
denemesinden önce ve sonra** aynı açılardan fotoğraf çekin (aşağıda "Fotoğraflar").

## Soru 1: Takılıyor, dönüyor, stopa oturuyor ve katlanıyor mu?

1. `MONTAJ.md` ile takın. Pimin hangi çeşit olduğunu ve geçmesini yazın.
2. Dili geri yönde çevirin: kuyruk duvara oturmalı (`open_stop_seats`). Kuyruk duvara sıfır boşlukla tasarlanmıştır;
   açık konuma gelirken hafif bir direnç olabilir. Zorlamayın, gördüğünüzü yazın.
3. Dili ileri yönde, zorlamadan çevirin. Durduğu açıyı açıölçerle ölçün (`fold_reached_deg`) ve neyin durdurduğunu
   yazın (`fold_limit_contact`).

Model (bu **kısa numunenin** katı taraması): açık konumda örtüşme 0,000 mm³; ileri yönde
99,8° serbest (yasa 87°), ilk temas 100°
civarında. Bu sayı numuneye aittir: tam rotorun katlanma sınırı ayrı hesaplanır, farklıdır ve numunenin katlanması
rotoru doğrulamaz. Gerçekte neyin sınırladığını siz yazın.

**Varsayım H1:** üç basılı pimden (Ø4,70 / Ø4,80 / Ø4,90 mm) en az biri üç deliğe elle girer, dil elle döner ve stop oturur.
**Reddeden sonuç:** hiçbir pimin girmemesi, dilin dönmemesi veya stopun oturmaması.

## Soru 2: Uyum ve boşluk ne, çevrimlerle değişiyor mu?

1. Yanak dışından dışına kalınlığı (pim hizasında), yuva genişliğini ve dil kalınlığını ölçün.
2. Toplam eksenel boşluğu sentille ölçün (`end_play_total_mm`).
3. Çatalı 3c'deki gibi bağlayın. Yük tırnağında, pim eksenine paralel serbest oynamayı ölçün (`rocking_at_tab_mm`):
   referans bloğu tırnağın altına koyun; tırnağı parmakla **yalnız dokunarak** önce aşağı, sonra yukarı sınırına alın
   ve iki konumda tırnak ile blok arasını ölçün. Fark toplam serbest oynamadır. Tırnak deliği pimden 40,3 mm uzaktadır.
4. 50 kez açıp katlayın (`cycle_count`). 2 ve 3'ü tekrar ölçün (`end_play_after_mm`, `rocking_after_mm`).

Model (yalnız yuva boşluğundan): eksenel boşluk 0,50 mm, tırnakta oynama
1,09 mm. Pimin deliklerdeki boşluğu (delik Ø5,20 mm; pime göre çapta
0,50 / 0,40 / 0,30 mm) ve yanakların esnemesi bu sayıya dahil değildir; ölçülen
oynama daha büyük çıkabilir.

## Soru 3: Yük altında nasıl davranıyor?

Modelin değerleri bu mafsalın temas çözümlerindendir (ANSYS MAPDL, ct4_test_readiness_20261127/fe_ct4/fe_cases.json): keşif malzeme
değerleri, ölçüm değildir. Her satır **o denemede kullanılan pimle** çözülmüştür; metal pimli çözüm basılı pimli
denemenin yerine konmaz. Modelde başlangıç durumu şudur: pim deliklerin ortasında, dil yuvanın ortasında, stop
kuyruğu duvara değiyor; yerçekimi yoktur. Bu yüzden modelin toplam yer değiştirmesi **serbest oynamanın alınmasını da
içerir** ve gerçek başlangıç konumuna bağlıdır; karşılaştırma için adımlar arasındaki **artış** kullanılır.
Gerilmeler katman yönüne göre verilir (katman yığılma ekseni: çatal: u (veter); dil: u (veter); pim: w (pim ekseni)): katman düzleminde
çekme 40 MPa, katmanlar arası çekme 20 MPa beyan değerine oranlanır
(emniyet katsayısı 2 ile). Basınç ve katmanlar arası kayma için beyan edilmiş değer yoktur;
onlar yalnız büyüklük olarak raporlanır. Değerler düğüm tepe değerleridir, keskin köşelerde ağa bağlıdır.

**Bazı pim çaplarıyla çözülmemiş adımlar:** çekme 20 N, basılı pim (Ø4,70, Ø4,90); pim ekseni 0,1 N, basılı pim (Ø4,70, Ø4,90); pim ekseni 0,25 N, basılı pim (Ø4,70, Ø4,90); pim ekseni 0,5 N, basılı pim (Ø4,70, Ø4,90); pim ekseni 0,75 N, basılı pim (Ø4,70, Ø4,90); stop 0,25 N, basılı pim (Ø4,70, Ø4,90); stop 0,5 N, basılı pim (Ø4,70, Ø4,90); stop 1 N, basılı pim (Ø4,70, Ø4,90); stop 2 N, basılı pim (Ø4,70, Ø4,90); stop 4 N, basılı pim (Ø4,70, Ø4,90).

Pimin kendi esnekliğinin ölçüme etkisi: çekme 40 N, Ø4,80: basılı pimle 0,46 mm, aynı çapta çelik pimle 0,45 mm; stop 6 N, Ø4,80: basılı pimle 1,43 mm, aynı çapta çelik pimle 1,42 mm (aynı çapta çelik pim bir donanım değildir; yalnız pimin malzemesinin payını ayırır).

Pim başı ve klips: Modelde pim bir ucundan eksen boyunca tutulur (baş ve klipsin yerine). Basılı pimle **çözülen** adımlarda (pim ekseni, stop, çekme) bu tutucunun taşıdığı en büyük eksenel kuvvet 0,79 N'dir. Bu kuvvet pimin en ince kesitinde (klips kanalı dibi, Ø4,0 mm) katmanlar arası 0,06 MPa çekme verir (beyan edilen değer 20 MPa). Aynı kuvvet klipsi kalınlığı boyunca keser: kanal çevresinin üçte ikisi üzerinden 0,06 MPa kayma (elle hesap; kayma için beyan edilmiş değer yoktur, yalnız büyüklük). Klipsin kanaldan yana doğru çıkması ve başın yanağa oturması **modellenmedi**: her denemeden sonra klipsin kanalda durduğunu ve başın yanağa değdiğini gözle kontrol edip yazın.

### 3c. Pim eksenine paralel yük (rijitlik ve temas karşılaştırması)

**Bağlama:** kıskaç bloğu mengenede; pim ekseni düşey, pim başı üstte, klips altta (montajdaki duruşun tersi); açıklık yatay. Yük tırnağının geniş yüzü yataydır (gönye veya su terazisiyle
kontrol edin). Yerçekimi ve asılan ağırlık **+w** yönündedir (pim başından klipse).

**Kendi ağırlığı:** dil parçası modelde 4,4 g'dır (dolu kesit; gerçek parça daha
hafiftir) ve ağırlığı tırnak deliğinde 0,02 N'luk bir yüke eşdeğerdir
(0,7 N·mm): en küçük adımın (0,1 N)
%18'i kadardır ve ihmal edilemez. Bu yüzden sıfır okuması
dil **kendi ağırlığıyla dururken** alınır ve ağırlık her adımda aynı yönde kalır.

1. Referans bloğu tırnağın altına koyun. Yüksüz iki okuma alın: tırnak kendi ağırlığıyla dururken (R0) ve parmakla
   yalnız dokunarak yukarı sınırına kaldırılmışken (Rüst). Farkı `note` alanına yazın: yerçekimi yönünde alınmış
   serbest oynamadır.
2. Tırnak deliğinden ağırlık asın: 0,1 → 0,25 → 0,5 → 0,75 → 1 N (10 g → 25 g → 51 g → 76 g → 102 g; kanca ve ip dahil).
   Her adımda 10 s bekleyin ve tırnak ile blok arasını okuyun.
3. Aynı adımlardan **geri inin** ve her adımda yine okuyun; en sonda yüksüz okuyun.
4. Tüm noktaları sırasıyla `readings` alanına yazın. Denemeyi üç kez tekrarlayın; her tekrar ayrı bir satırdır.

Okumalardan çıkarılanlar: (a) **serbest oynama** = yüksüz iki sınır arasındaki fark (Soru 2 ve R0 − Rüst); (b)
**esneme** = oynama alındıktan sonra okumanın kuvvetle doğrusal değişen kısmının eğimi; (c) **histerezis** = aynı
kuvvette yükleme ve boşaltma okumaları arasındaki fark; (d) **kalıcı değişim** = son yüksüz okuma eksi ilk yüksüz
okuma. Dilin bir yanağa dayandığı an bu ölçümle tek bir nokta olarak belirlenemez: yalnız eğimin hangi iki adım
arasında değiştiği yazılır.

| Adım | Kuvvet vektörü (u; v; w) | Pime dik kol → moment | Model: tırnağın yük yönünde yer değiştirmesi [mm] | Modelde yük taşıyan temaslar | Modelde en yüksek oran ve yeri |
|---|---|---|---|---|---|
| 0,1 N | (0; 0; 0,1) N | 40,3 mm → 4,0 N·mm | Ø4,80: 0,75 (çözülmedi: Ø4,70, Ø4,90) | dil yüzü–yanak (baş tarafı), dil yüzü–yanak (klips tarafı), stop kuyruğu–duvar | katmanlar arası çekme 0,6 MPa, çatal kökünde yuva ve stop cebi kenarı (kuyruğun girdiği cebin üstündeki ince kabuk) (%6) |
| 0,25 N | (0; 0; 0,25) N | 40,3 mm → 10,1 N·mm | Ø4,80: 1,06 (çözülmedi: Ø4,70, Ø4,90) | dil yüzü–yanak (baş tarafı), dil yüzü–yanak (klips tarafı), stop kuyruğu–duvar | katmanlar arası çekme 1,4 MPa, çatal kökünde yuva ve stop cebi kenarı (kuyruğun girdiği cebin üstündeki ince kabuk) (%14) |
| 0,5 N | (0; 0; 0,5) N | 40,3 mm → 20,1 N·mm | Ø4,80: 1,58 (çözülmedi: Ø4,70, Ø4,90) | dil yüzü–yanak (baş tarafı), dil yüzü–yanak (klips tarafı), stop kuyruğu–duvar | katmanlar arası çekme 2,9 MPa, çatal kökünde yuva ve stop cebi kenarı (kuyruğun girdiği cebin üstündeki ince kabuk) (%29) |
| 0,75 N | (0; 0; 0,75) N | 40,3 mm → 30,2 N·mm | Ø4,80: 2,09 (çözülmedi: Ø4,70, Ø4,90) | dil yüzü–yanak (baş tarafı), dil yüzü–yanak (klips tarafı), stop kuyruğu–duvar | katmanlar arası çekme 4,2 MPa, çatal kökünde yuva ve stop cebi kenarı (kuyruğun girdiği cebin üstündeki ince kabuk) (%42) |
| 1 N | (0; 0; 1) N | 40,3 mm → 40,3 N·mm | Ø4,70: 2,53; Ø4,80: 2,53; Ø4,90: 2,53 | dil yüzü–yanak (baş tarafı), dil yüzü–yanak (klips tarafı), stop kuyruğu–duvar | katmanlar arası çekme 5,6 MPa, çatal kökünde yuva ve stop cebi kenarı (kuyruğun girdiği cebin üstündeki ince kabuk) (%56) |

**Varsayım H2:** Model (Ø4,80 basılı pim): 0,25 N ile 1 N arasında tırnak 1,47 mm daha yer değiştirir (ortalama 1,95 mm/N). İki okumanın farkının belirsizliği ±0,07 mm alınmıştır; fark bunun üç katından büyüktür ve ölçülebilir. Ölçülen artış modelin yarısından küçük veya iki katından büyükse (seçilmiş bant) **modelin rijitliği** reddedilir; mafsal bu ölçüyle reddedilmez. En büyük adım pim çevresinde
40,3 N·mm'dir; daha uzun bir koldan asılırsa aynı kuvvet bu momenti aşar ve kayıt uyarı alır.

Modelde bu denemenin çözülen adımlarında **pim yük taşımaz**: dil yanak yüzlerine ve stopa dayanır. Bu yüzden modelin sonucu pimin çapına ve malzemesine bağlı değildir; ölçülen sehim yuva boşluğunu ve yanakların esnemesini gösterir. Bu, modelin ortalanmış başlangıç durumunun sonucudur: gerçek parçada pim bir deliğe dayanmış başlayabilir ve o zaman pim de yük alır.

Metal pimle aynı yük ayrı bir yapılandırmadır (istenirse, ayrı satır olarak):

| Adım | Kuvvet vektörü (u; v; w) | Pime dik kol → moment | Model: tırnağın yük yönünde yer değiştirmesi [mm] | Modelde yük taşıyan temaslar | Modelde en yüksek oran ve yeri |
|---|---|---|---|---|---|
| 1 N | (0; 0; 1) N | 40,3 mm → 40,3 N·mm | Ø5,00: 2,53 | dil yüzü–yanak (baş tarafı), dil yüzü–yanak (klips tarafı), stop kuyruğu–duvar | katmanlar arası çekme 5,6 MPa, çatal kökünde yuva ve stop cebi kenarı (kuyruğun girdiği cebin üstündeki ince kabuk) (%56) |

### 3b. Stopa doğru yük

**Bağlama:** kıskaç bloğu mengenede; pim ekseni yatay, açıklık yatay; tablaya basılan düz yüz (hücum kenarı tarafı) yukarı bakar, firar kenarı aşağıda. Yerçekimi ve asılan ağırlık **+u** yönündedir (firar kenarına): dili
stopa bastırır. Dilin kendi ağırlığı da aynı yöndedir (0,7 N·mm).

1. Referans bloğu tırnağın altına koyun; yüksüz okuyun (dil kendi ağırlığıyla stopa dayanmışken).
2. Tırnak deliğinden ağırlık asın: 0,25 → 0,5 → 1 → 2 → 4 → 6 N (25 g → 51 g → 102 g → 204 g → 408 g → 612 g; kanca ve ip dahil).
   Her adımda 10 s bekleyin, okuyun; sonra aynı adımlardan geri inip okuyun; en sonda yüksüz okuyun (`readings`).
3. Her adımda dilin yerinde kalıp kalmadığını (`stop_held`) yazın. En büyük adım pim çevresinde
   242 N·mm'dir; modelde 6000 dev/dk referans durumunda merkezkaç
   kuvveti kanadı stopa 333 N·mm ile bastırır. Daha büyük kuvvet veya daha uzun kol kullanmayın.

| Adım | Kuvvet vektörü (u; v; w) | Pime dik kol → moment | Model: tırnağın yük yönünde yer değiştirmesi [mm] | Modelde yük taşıyan temaslar | Modelde en yüksek oran ve yeri |
|---|---|---|---|---|---|
| 0,25 N | (0,25; 0; 0) N | 40,3 mm → 10,1 N·mm | Ø4,80: 1,20 (çözülmedi: Ø4,70, Ø4,90) | pim–yanak deliği (baş tarafı), pim–yanak deliği (klips tarafı), pim–dil deliği, stop kuyruğu–duvar | katman düzleminde çekme 0,4 MPa, stop kuyruğu kökü (%2) |
| 0,5 N | (0,5; 0; 0) N | 40,3 mm → 20,1 N·mm | Ø4,80: 1,21 (çözülmedi: Ø4,70, Ø4,90) | pim–yanak deliği (baş tarafı), pim–yanak deliği (klips tarafı), pim–dil deliği, stop kuyruğu–duvar | katman düzleminde çekme 0,8 MPa, stop kuyruğu kökü (%4) |
| 1 N | (1; 0; 0) N | 40,3 mm → 40,3 N·mm | Ø4,80: 1,24 (çözülmedi: Ø4,70, Ø4,90) | pim–yanak deliği (baş tarafı), pim–yanak deliği (klips tarafı), pim–dil deliği, stop kuyruğu–duvar | katman düzleminde çekme 1,5 MPa, stop kuyruğu kökü (%8) |
| 2 N | (2; 0; 0) N | 40,3 mm → 80,6 N·mm | Ø4,80: 1,28 (çözülmedi: Ø4,70, Ø4,90) | pim–yanak deliği (baş tarafı), pim–yanak deliği (klips tarafı), pim–dil deliği, stop kuyruğu–duvar | katman düzleminde çekme 3,1 MPa, stop kuyruğu kökü (%15) |
| 4 N | (4; 0; 0) N | 40,3 mm → 161,2 N·mm | Ø4,80: 1,36 (çözülmedi: Ø4,70, Ø4,90) | pim–yanak deliği (baş tarafı), pim–yanak deliği (klips tarafı), pim–dil deliği, stop kuyruğu–duvar | katman düzleminde çekme 6,2 MPa, stop kuyruğu kökü (%31) |
| 6 N | (6; 0; 0) N | 40,3 mm → 241,8 N·mm | Ø4,70: 1,71; Ø4,80: 1,43; Ø4,90: 1,14 | pim–yanak deliği (baş tarafı), pim–yanak deliği (klips tarafı), pim–dil deliği, stop kuyruğu–duvar; bazı pimlerde ayrıca: dil kenarı–çatal | katman düzleminde çekme 9,6 MPa, stop kuyruğu kökü (%48) |

**Varsayım H3:** stop her adımda tutar ve yük kalkınca okuma ilk yüksüz okumaya ±0,10 mm içinde döner.
Model (Ø4,80 basılı pim): 1 N ile 6 N arasında tırnak 0,20 mm daha yer değiştirir (ortalama 0,04 mm/N). Bu fark iki okumanın farkının belirsizliğinin (±0,07 mm) üç katından küçüktür: **bu ölçü aletiyle modelden ayırt edilemez**. Bu aralıkta ölçüm modeli ne doğrular ne reddeder; yalnız büyüklük mertebesi yazılır. **Reddeden sonuç (mafsal için):** stopun tutmaması, dilin geri yönde
dönmesi veya kalıcı değişim.

Metal pimle aynı yük ayrı bir yapılandırmadır:

| Adım | Kuvvet vektörü (u; v; w) | Pime dik kol → moment | Model: tırnağın yük yönünde yer değiştirmesi [mm] | Modelde yük taşıyan temaslar | Modelde en yüksek oran ve yeri |
|---|---|---|---|---|---|
| 6 N | (6; 0; 0) N | 40,3 mm → 241,8 N·mm | Ø5,00: 0,83 | pim–yanak deliği (baş tarafı), pim–yanak deliği (klips tarafı), pim–dil deliği, stop kuyruğu–duvar | katman düzleminde çekme 9,4 MPa, stop kuyruğu kökü (%47) |

### 3a. Açıklık boyunca çekme (en son)

**Bağlama:** kıskaç bloğu mengenede; açıklık düşey, yük tırnağı aşağıda. Yük tırnak deliğinden, açıklık boyunca (+v) uygulanır; yük hattı pimden
geçer, bu yüzden bu denemede kol ve moment yoktur. Tırnak deliği pimin tam altında değilse (gönyeyle bakın) sapmayı
`off_axis_deg` alanına yazın: sapmış bir çekme pime yan kuvvet ve moment de verir ve kayıtta uyarı alır.

- Bağlamadan önce kıskaç deliği ile tırnak deliği arasını kumpasla ölçün.
- **Basılı pimle (`pin_type: basılı`):** 20 → 40 N, daha fazlası değil (asılı ağırlıkla
  2,0 → 4,1 kg, veya el kantarıyla).

| Adım | Kuvvet vektörü (u; v; w) | Pime dik kol → moment | Model: tırnağın yük yönünde yer değiştirmesi [mm] | Modelde yük taşıyan temaslar | Modelde en yüksek oran ve yeri |
|---|---|---|---|---|---|
| 20 N | (0; 20; 0) N | kol yok (yük hattı pimden geçer) | Ø4,80: 0,43 (çözülmedi: Ø4,70, Ø4,90) | pim–yanak deliği (baş tarafı), pim–yanak deliği (klips tarafı), pim–dil deliği, stop kuyruğu–duvar | katmanlar arası çekme 2,0 MPa, yanak deliği kenarı (%20) |
| 40 N | (0; 40; 0) N | kol yok (yük hattı pimden geçer) | Ø4,70: 0,55; Ø4,80: 0,46; Ø4,90: 0,35 | pim–yanak deliği (baş tarafı), pim–yanak deliği (klips tarafı), pim–dil deliği, stop kuyruğu–duvar | katmanlar arası çekme 3,8 MPa, yanak deliği kenarı (%38) |

- **Yalnız Ø5 mm metal pimle (`pin_type: metal`):** 60 → 80 N. Metal pim
  yoksa bu adımları atlayın.

| Adım | Kuvvet vektörü (u; v; w) | Pime dik kol → moment | Model: tırnağın yük yönünde yer değiştirmesi [mm] | Modelde yük taşıyan temaslar | Modelde en yüksek oran ve yeri |
|---|---|---|---|---|---|
| 60 N | (0; 60; 0) N | kol yok (yük hattı pimden geçer) | Ø5,00: 0,27 | pim–yanak deliği (baş tarafı), pim–yanak deliği (klips tarafı), pim–dil deliği, stop kuyruğu–duvar | katmanlar arası çekme 5,1 MPa, çatal kökünde yuva ve stop cebi kenarı (kuyruğun girdiği cebin üstündeki ince kabuk) (%51) |
| 80 N | (0; 80; 0) N | kol yok (yük hattı pimden geçer) | Ø5,00: 0,28 | pim–yanak deliği (baş tarafı), pim–yanak deliği (klips tarafı), pim–dil deliği, stop kuyruğu–duvar | katmanlar arası çekme 6,6 MPa, çatal kökünde yuva ve stop cebi kenarı (kuyruğun girdiği cebin üstündeki ince kabuk) (%66) |

- Her pim için en sonda parçayı mengeneden çıkarıp kıskaç deliği ile tırnak deliği arasını yeniden ölçün: ilk ölçümle
  farkı kalıcı uzamadır (`residual_mm`). Modelde 40 N'daki yer değiştirmenin çoğu pim boşluğunun alınmasıdır, esneme değildir (Ø4,70 pimle 0,55 mm'nin 0,50 mm'si; Ø4,80 pimle 0,46 mm'nin 0,40 mm'si; Ø4,90 pimle 0,35 mm'nin 0,30 mm'si; pim deliklerin ortasından başladığı için boşluk çap farkı kadardır).
  Bu denemede ölçülen büyüklük esneme değil **kalıcı uzamadır**.
- Karşılaştırma: tam dış kanadın (4,46 g) 6000 dev/dk referans durumundaki
  merkezkaç kuvveti modelde 206 N'dir. En büyük çekme adımının buna oranı
  %39: **bu deneme referans yüke ulaşmaz** ve bir devir için kanıt değildir.

**Varsayım H4:** basılı pimle 40 N'a kadar kalıcı uzama 0,10 mm'yi
aşmaz ve ilk hasar belirtisi, modelin en yüksek oranı verdiği yerde görülür (tablonun son sütunu). **Reddeden sonuç:**
daha büyük kalıcı uzama veya çatalda ya da dilde çatlak. Yalnız basılı pimin kırılması pimin sonucudur ve ayrı yazılır.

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
| Ölçülen rijitlik modelin yarısından küçük veya iki katından büyük (yalnız H2 ve H3'te çözülmüş ve ölçülebilir bulunan aralıklarda) | model reddedilir, mafsal değil | seçilmiş bant |

Katlanma ve eksenel boşluk eşikleri modelden ve seçilmiş bir paydan gelir; diğer eşikler seçilmiş değerlerdir
(kumpas çözünürlüğünün birkaç katı). Hiçbiri bir standart değildir.

## Fotoğraflar

Denemelerden önce: açık konum (üstten ve alttan), en büyük katlanma, stop kuyruğu ve duvarı, pim ve klips. **Her yük
denemesinden önce ve sonra, aynı açılardan:** delik çevreleri, yanak kökleri, stop kuyruğu kökü, pim (taşıma bölgesi
ve klips kanalı) ve bağlamanın tamamı (hangi yüzün yukarı baktığı görünecek şekilde).

## Bu deneme neyi göstermez

- Bu bir **elle denenen, basılı pimli kısa numunedir**. Gözlemleri yalnız bu kite aittir; bir tasarıma uygulanmaz.
- Metal pimli montajın boşluğu, sürtünmesi, dayanımı veya izin verilen devri için kanıt **değildir**.
- Onaylı motorlu çalışma zarfı **yoktur**. Motorla döndürmeyin.
- Buradaki kuvvetler deneme adımlarıdır; çalışma onayı değildir. Yorulma denemesi bu paketin dışındadır.
- Önceki F1S ve F1S-R1 kitlerinin gözlemleri bu kite aktarılmaz; bu parçalar için bildirilmiş bir baskı veya gözlem yoktur.
- Fiziksel yeterlilik: yok.
