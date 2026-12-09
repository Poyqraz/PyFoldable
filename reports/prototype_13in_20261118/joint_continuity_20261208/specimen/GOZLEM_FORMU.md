# Yüksüz gözlem formu: S95R işlevsel kısa mafsal numunesi (boş form)

Bu form yalnız bu numuneye aittir: revizyon **S95R** (yanak dolgusu 0,8 mm + dil dolgusu 0,8 mm ve yüzeye kadar yükseltilmesi + katlanma stopu 95° + ısırık kökünde 1,0 mm yarıçap), düzen **"iki parça da
kendi uzak kenar düzlüğünde; mastar yok"**. Mafsal ve numune kimlikleri `specimen.json` dosyasındadır ve aşağıya **elle
yazılır**; kimliği yazılmamış bir form bu numuneye ait sayılmaz.

Bu görev altındaki tek fiziksel iş **yüksüz montaj ve elle gözlemdir**. Yük deneyi, dönme deneyi, motor çalıştırma
**yoktur**. Hiçbir satır önceden doldurulmamıştır. "Beklenen (CAD)" sütunu tasarımın anma değeridir, gözlem değildir.

- CT4 numunesinin kuvvet adımları, sınır değerleri ve önceki kayıtlardaki devir sayıları bu numuneye **taşınmaz** ve bu
  formda kullanılmaz. B3 numunesinin formu da bu numunenin yerine geçmez.
- Bu numunenin öncekilerden farkı: **çatal da firar kenarı tarafındaki kendi düzlüğü üzerinde** basılır. Böylece
  katlanmayı bitiren iki yüz, yani dış kanadın omzundaki **ped** (dil parçasında) ve iç kanadın burnundaki **karşı
  yüzey** (çatal parçasında), monte edilen iki parçanın kendi üzerindedir. Ayrı bir kenar mastarı yoktur.
- Üç ayrı "katlanma sonu açısı" vardır ve birbirinin yerine yazılmaz: (1) **anma** (CAD, oynaksız), (2) **tolerans
  durumlarında en erken temas** (CAD, oynaklı; kayıttaki hareket taraması), (3) **fiziksel olarak ölçülen** (bu form).
  Yalnız (3) bir gözlemdir.
- Fiziksel nitelik: yok. Bu gözlemler numunenin tasarlandığı gibi basılıp monte edilebildiğini ve katlanmanın pedle
  bittiğini sınar; dayanım, izinli devir ya da rotor uygunluğu göstermez.

## 0. Kayıt

| Alan | Yazılacak |
|---|---|
| Tarih, gözleyen kişi | |
| Mafsal kimliği / numune kimliği (`specimen.json`) | |
| Basılan dosyaların adı ve SHA-256'sı (çatal, dil) | |
| Yazıcı, nozül, tabla tipi | |
| Filament (üretici, tür, renk, parti), kurutma | |
| Dilimleyici ve sürümü; kullanılan proje dosyası | |
| Referans projeden değiştirilen ayarlar (hepsi) | |
| Baskı yönü referanstaki gibi mi (iki parça da uzak kenar düzlüğünde) | |
| Destek: nerede vardı, nasıl söküldü, hangi yüzeyde iz kaldı | |
| Pivot donanımı (kovan, vida, pullar, somun): ölçülen boyutlar | |
| Ölçü aletleri ve çözünürlükleri (kumpas, sentil, açıölçer) | |
| Ortam sıcaklığı; baskıdan gözleme geçen süre | |

Her ölçüm **üç kez** alınır; üç değer de yazılır. Hiçbir değer düzeltilmez ya da "beklenen"e yuvarlanmaz.

## 1. Montajdan önce: parçalar

| No | Bakılan | Nasıl | Beklenen (CAD) | 1 | 2 | 3 |
|---|---|---|---|---|---|---|
| P1 | Çatal pim deliği çapı (iki yanak) | u ve v yönünde ayrı ayrı | 8,20 | | | |
| P2 | Dil pim deliği çapı | u ve v yönünde | 8,20 | | | |
| P3 | Mafsal kalınlığı | yuva halkası üzerinde dört noktada | 6,10 | | | |
| P4 | Dil kalınlığı | delik çevresinde üç noktada | 2,00 | | | |
| P5 | Yarık genişliği (kılavuz yüzler arası) | sentil, delik yanında iki noktada | 2,50 | | | |
| P6 | Yanak dolgusunun kenarı | yanak dolgusunun bittiği basamak boyunca: çapak, ayrılma, eksik katman var mı | basamak sürekli | | | |
| P6b | Çatalda cep köşesinin üstündeki ince film ve dilin hücum kenarındaki ince kenar (basınç yüzü) | lup ile: basılmış mı, eksik mi, sarkmış mı | referans dilimlemede basılmıyor (eksik beklenir) | | | |
| P6c | Çatal yarığının içindeki destek | tümüyle çıktı mı; kılavuz yüzlerde iz, kalıntı | kalıntı yok | | | |
| P7 | Yanak dolgusunun en ince yeri | sentil ya da kumpas ucu ile, basamağın dibinde üç noktada | en az 0,8 | | | |
| P8 | Dil dolgusu (loblar) ve bağlantı kolu | dile bağlı mı; kolda ya da lobda çatlak, ayrılma var mı | tek parça | | | |
| P8b | Dil dolgusunun yükseltilmiş kısmı (somun tarafı, firar kenarı yanı) | lup ile: kenarı keskin bıçak ağzı mı, eksik katman, sarkma, destek izi var mı; en ince duvarı kumpasla | tam katmanlı, dile bağlı | | | |
| P8c | Isırığın iç ucundaki yuvarlatma (dil parçası, pedin yanı) | lup ile: yuvarlak mı, keskin köşe ya da çatlak var mı | yuvarlak, çatlaksız | | | |
| P9 | Ped (dil parçası, hücum kenarı köşesi) | lup ile: yüzü düz mü, katman basamakları, destek izi | destek izi yok | | | |
| P10 | Karşı yüzey (çatal parçası, burun) | lup ile: yüzey var mı, katman basamakları kaç tane görünüyor | görülür bir düzlük | | | |
| P11 | Tablaya basan düzlükler | iki parçada: tabladan kalkma, çarpılma | düz | | | |

## 2. Montaj

Sıra: (1) dil yarığa **açık konumda** ve stop kuyruğu cebine girecek biçimde sürülür; (2) kovan üç delikten geçirilir;
(3) emme yüzünden pul ve alçak başlı vida, basınç yüzünden pul ve somun takılır; (4) somun yalnız pullar kovanın uçlarına dayanana kadar sıkılır (kovan mafsaldan
uzundur: pullar yanakları sıkmaz). Söküm aynı sıranın tersidir.

| No | Bakılan | Beklenen (CAD) | Gözlem |
|---|---|---|---|
| M1 | Dil yarığa elle girdi mi; nerede sürttü | sürtmeden girer | |
| M2 | Dil dolgusu (loblar ve yükseltilmiş kısım) yarığa girerken bir yanağa ya da cebin kenarına takıldı mı | takılmaz | |
| M3 | Kovan üç delikten elle geçti mi; hangi delikte sıkı | elle geçer | |
| M4 | Somun sıkıldıktan sonra dil elle dönüyor mu | döner | |
| M5 | Eksenel boşluk (dil, pim ekseni boyunca toplam gidiş-dönüş) | 0,15 ile 0,35 arası (donanıma bağlı) | |
| M6 | Düzlem içi boşluk (toplam gidiş-dönüş, kovan serbest) | 0,40 (anma çaplarıyla) | |

## 3. Açık konum: stop ve yüzey

| No | Bakılan | Nasıl | Beklenen (CAD) | Gözlem |
|---|---|---|---|---|
| A1 | Açık stop teması | kuyruğun yanağı cebin uç duvarına dayanıyor mu; ışık sızıyor mu | dayanır | |
| A2 | Açık konumda iki parçanın yüzeyi | iki yüzde (somun tarafı, vida başı tarafı) ayrı ayrı fotoğraf, yan ışıkta | aşağıdaki A3–A6 | |
| A3 | Uçtan uca görülen açıklık (ışık geçiyor mu) | parça ışığa tutulur; yerleri krokiye işaretlenir | yalnız firar kenarındaki dar çentik ve hücum kenarı köşesindeki ısırık | |
| A4 | Yanak dolgusu ile kanat yüzeyi arasında basamak | tırnakla ve sentille, vida başı tarafında | basamak yok (dolgu kanadın kendi kesitidir) | |
| A5 | Dil dolgusunun yükseltilmiş kısmı ile kanat yüzeyi | somun tarafında, firar kenarı yanında: basamak tırnakla ve sentille; yükseltilmiş kısım yüzeyden taşıyor mu | yüzeyle aynı hizada; taşmaz | |
| A5b | Yükseltilmeyen şeritlerde kalan girinti | somun tarafında: yanak kuşağının yanındaki dar şeritler, firar kenarı şeridi, hücum kenarı şeridi; derinlik sentille | sığ girinti (en çok yaklaşık 1 mm) | |
| A6 | Dil ile yanaklar arasındaki dikiş | hücum ve firar kenarında yarığın ağzı: genişlik sentille | 0,25 (yan başına) | |
| A7 | Donanımın yüzeyden taşması | vida başı (emme yüzü) ve somun (basınç yüzü): yüzeyden ne kadar dışarıda (kumpas derinlik çubuğu) | taşar: emme yüzünde yaklaşık 2,5, basınç yüzünde yaklaşık 3,7 | |

## 4. Elle katlama

Katlama **elle, yavaş** yapılır; parça zorlanmaz. Açı, çatalın firar kenarı düzlüğü bir düzleme dayalıyken dilin firar
kenarı düzlüğüne dayanan açıölçerle ya da fotoğraftan ölçülür; yöntem yazılır.

| No | Bakılan | Beklenen (CAD) | 1 | 2 | 3 |
|---|---|---|---|---|---|
| K1 | Açıktan katlıya serbest yol: takılma, sürtme, ses; hangi açıda | serbest | | | |
| K2 | 0–15° arası (kuyruk cebinden çıkarken) takılma var mı | yok | | | |
| K3 | Katlanma nerede bitti: **ped karşı yüzeye mi oturdu**, yoksa başka bir yer mi önce değdi (neresi) | ped karşı yüzeye oturur | | | |
| K3b | Karşı yüzeydeki katman basamakları | lup ile: ped kaç basamağa değiyor | yüzey dört katman basamağıdır; bir basamak yaklaşık 0,4° eder | | | |
| K4 | Katlanma sonu açısı (ölçülen) | anma 95,00°; tolerans durumlarında en erken temas için kayda bakınız | | | |
| K5 | Katlanma sonunda dile eksenel ve düzlem içi yönde hafifçe bastırınca açı değişiyor mu, ne kadar | küçük değişim (oynaklık kadar) | | | |
| K6 | Ped ve karşı yüzeyde iz (parlama, ezilme) | on kez açıp kapadıktan sonra lup ile | iz yok ya da hafif parlama | | | |
| K7 | Katlarken ve katlıyken dil dolgusu (loblar ve yükseltilmiş kısım): bir yanağa ya da kenara değiyor mu; hangi açıda | değmez (yükseltilmiş kısım firar kenarından dışarı döner) | | | |
| K8 | Katlıdan açığa dönüş: takılma var mı; açık stop yine oturuyor mu | serbest; oturur | | | |

## 5. Fotoğraflar (hepsi ölçek çubuğu ile)

1. İki parça ayrı ayrı, tablaya basan yüzleri ve ped / karşı yüzey yakın plan.
2. Monte, açık konum: somun tarafı ve vida başı tarafı, dik bakış; ayrıca ışığa karşı.
3. Monte, açık konum: mafsal yakın plan, hücum ve firar kenarından.
4. Katlı konum: üstten ve pedin oturduğu köşe yakın plan.
5. On açma-kapamadan sonra ped ve karşı yüzey.

## 6. Yapılmayanlar (bu formun kapsamı dışında)

Yük uygulanmaz. Parça döndürülmez. Motor çalıştırılmaz. Yay, mandal ya da sönümleyici takılmaz. Açık stopa ya da pede
vurdurularak deneme yapılmaz. Bu formdaki hiçbir gözlem dayanım ya da izinli devir olarak okunmaz.

## 7. Notlar ve beklenmeyenler

(serbest metin; her beklenmeyen gözlem fotoğraf numarasıyla)
