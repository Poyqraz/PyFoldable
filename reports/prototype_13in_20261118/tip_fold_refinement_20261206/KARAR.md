# Karar notu: dış kanat ucu ve daha büyük katlanma açısı (C1, 2026-12-06)

**Durum: tasarım modeli ve hesap. Bu kayıt için hiçbir şey basılmadı, ölçülmedi, motorda çalıştırılmadı, satın alınmadı
ya da kimseye gönderilmedi. Fiziksel yeterlilik yok.** B3 ve yayımlanmış bütün kitler olduğu gibi duruyor. C1, B3'ün
iki yerinde yapılmış küçük bir düzeltmedir ve **geometrik adaydır**: dayanımı hakkında hiçbir şey söylenmiyor.

Ayrıntı ve kaynak dosyalar: [`README.md`](README.md), karşılaştırma tablosu: [`COMPARISON.md`](COMPARISON.md).

## 1. Uç neden öyle görünüyordu?

İki ayrı neden vardı:

- **Küt bitiş, kanat tanımından geliyordu.** Kaynak tablo uç yarıçapında bir noktaya iniyor. Üretici istasyonları
  0,98 R'de kesip oradaki kesiti (kord, burulma, ön kenar konumu) uca kadar sabit tutuyordu. Kanat bu yüzden tablonun
  incelen ucu yerine tam kordlu bir kesitle bitiyordu.
- **Kanca, yüzey oluşturmadan geliyordu.** Dış kanat yaklaşık 3 mm aralıklı kesitlerden geçen bir spline yüzeyle
  kuruluyordu. 0,98 R'den sonraki son üç kesit aynıydı ve hemen öncesinde ön kenar hızla geriye süpürülüyordu. Spline
  bu dizide taşıyor: B3'ün dışa aktarılan katısında ön kenar sabit kesitten 0,77 mm ayrılıyor, 0,98 R'de bile 0,30 mm
  sapmış durumda ve geri dönüyor. Sizin STEP kontrolünüzde gördüğünüz yaklaşık 1,1 mm'lik dalga budur.

Bu bir tasarım özelliği değil, sayısal bir yan ürün. Kanat ucu kanatçığı (winglet) değil; aerodinamik bir yararı ya da
zararı hesaplanmadı ve iddia edilmiyor.

Nedensellik kontrollü bir değişiklikle gösterildi: aynı kanat tanımı, spline son istasyonda bitirilip sabit kesit düz
bir prizma olarak sürdürüldüğünde (T1) geri dönüş kalmıyor ve ön kenar sabit kesite 0,012 mm'ye oturuyor.

## 2. Ne değişti?

**Uç (T2, C1'de kullanılan).** 0,98 R'nin dışında kanat artık kaynak tablonun kendi incelmesini uç yarıçapına kadar
izliyor ve 4 mm kordlu düz bir uçla bitiyor (tablonun kendi uç kordu basılamayacak kadar kısa). Bitiş bölgesi eşit
aralıklı kesitlerle kuruluyor; ön kenar, firar kenarı ve üst yüzeyde dönüş noktası yok. Rotor çapı, 0,98 R'nin
içindeki kord, burulma ve istifleme aynı. Kenarların 0,10 mm'den fazla değiştiği açıklık yarıçapın %2,2'si.

Yolda iki ara sürüm elendi: biri uçta iç köşeli küçük bir çıkıntı, diğeri son milimetrede dudak ve dalga bıraktı.
İkisi de ilk kancayla aynı mekanizmaydı (eşit olmayan ya da ani değişen kesitlerden geçen spline) ve kural buna göre
düzeltildi.

**Katlanma.** B3'te katlanma 86,70°'de, iki kanadın katlanma tarafındaki köşeleri mafsal duvar çemberinin hemen
dışında birbirine değince bitiyordu; tasarlanmış bir katlı durdurma yoktu. C1'de:

- dış kanadın o köşesinden, iç kanadın 100°'deki dış hattına paralel küçük bir ısırık alındı (63,8 mm³); ısırık dilin kendi kenarından başlıyor;
- ısırık yüzeyinde bir pabuç bırakıldı, iç kanadın burnuna, pabuçtan her iki uçta 1 mm uzun, 0,3 mm'lik bir yüzey açıldı (2,5 mm³);
- pabuç bu yüzeye **100,00°**'de oturuyor; o anda başka hiçbir yüzey değmiyor ve diğer yüzeyler 0,5 mm uzakta.

**Boşluklu kontrol ilk tasarımı düzeltti.** İlk durdurma nominal katılarda ve SolidWorks'te temizdi ama burç boşluğuyla
yanlıştı: 81 boşluklu pozun üçte biri 89°'den itibaren mafsal içinde sürtüyordu. İki neden bulundu ve giderildi: ısırık
duvar çemberinde bitiyordu (altında kalan omuz kökü boşluğun erişimindeydi; artık dilin kenarından başlıyor) ve yüzey
pabuçtan yalnızca 0,4 mm uzundu (pabuç eğik yaklaştığı için ucuna takılıyordu; artık 1 mm). Düzeltilmiş durdurmayla 81
pozun tamamı 15°'den 99°'ye kadar serbest; en erken temas 99,75°'de ve pabuçta. SolidWorks'te dış kanat 0,19 mm dört
yöne kaydırıldığında da 95° ve 99°'de iç kanatla girişim yok.

Üç açı ayrı ayrı: tasarlanan durdurma 100,00°; pabuç ve yüzey olmadan tesadüfi temas durdurmadan sonra geliyor;
0,5 mm boşluğun korunduğu sınır da durdurmanın kendisi.

Kesim sınırlı: omuz yayının en çok 25°'si, duvar yarıçapının en çok 8 mm dışı; bunları aşan, hiçbir şey kesmeyen ya da
mafsalın mevcut hareketinin içinde kalan bir durdurma üretici tarafından reddediliyor.

Dokunulmayanlar: pim deliği ve yatak boyu, pul oturma yüzeyleri, yanaklar, dil, kuyruk ve açık durdurma, kök, göbek.

## 3. Kaç derece kazanıldı?

**+13,30°** (86,70° → 100,00°, nominal katılar; SolidWorks montajında 100,0°'de girişim yok).

90° ve 95° durdurmaları da kuruldu ve aynı şekilde çalışıyor; 100° seçildi çünkü hâlâ tek yüzlü bir köşe kesimi.
105°'de kaldırılan malzeme 2,1 katına çıkıyor (pabuçsuz kesimde 76 → 156 mm³) ve omuz kesiti %77'ye düşüyor; 110° erişim
sınırını aşıyor.

## 4. Bedeli ne?

| Konu | B3 | C1 |
|---|---|---|
| Dış kanadın mafsala girdiği kabuk kesiti | 1 | 0,848 (köşede %15 eksik) |
| Köşenin içinden geçen düzlem kesitler, en küçük: alan / düzlem içi modül / düzlem dışı modül | 1 | 0,72 / 0,59 / 0,30 (kiriş kesiti değil, ama ısırığın en çok aldığı yer) |
| Dış kanat kütlesi | 10,03 g | 9,90 g (-0,14 g: uç -0,06, ısırık -0,08) |
| Dış kanadın pim eksenine göre ataleti | 1 | 0,966 |
| Dış %10'luk açıklıkta plan alanı | 1 | 0,952 |
| Katlı uçta açılma momenti (referans devir) | 2182 N·mm | 2026 N·mm (0,93) |
| Açık durdurmaya çarpma enerjisi (1 s hızlanma) | 25,4 mJ | 36,7 mJ (1,44 kat) |
| Mil açısal itkisi (en büyük) | 1 | 1,17–1,19 kat |
| Katlı boyut (uzunluk, genişlik, yükseklik), B3'ün 87°'deki boyutuna göre | referans | 100°'de: uzunluk aynı, genişlik −%0,26, yükseklik +%1,24 (aynı gövdeler 87°'den 100°'ye: +%0,36 ve +%3,77). Milimetre değerleri özel mühendislik paketindedir (katlı boy kaynak kanadın kordunu geri verir) |

- **Paket küçülmüyor.** Uzunluğu iç kanatlar ve göbek belirliyor; 13° yalnızca hareket açısı.
- **Açılma daha sert.** Kanat 13° daha uzun yoldan açıldığı için açık durdurmaya daha geç, daha yüksek devirde ve
  %40–45 daha fazla enerjiyle varıyor. Açık durdurmanın kendisi değişmedi, taşıdığı çarpma yükü değişti.
- **Dayanım kanıtı yok.** Temas çözümü yapılmadı: önceki kayıttaki yük dengesi kapısı onarılmadan yapılacak bir çözüm
  sayılmayacaktı ve kapı gevşetilmedi.

## 5. Doğrulanmayanlar

1. Baskı: ucun son katmanları (4 mm'lik uç 0,4 mm nozulun sınırında), basılı pabuç ve yüzeyin gerçek durdurma açısı.
   Dilimleyicide 0,3 mm'lik yüzey 0,2 mm'lik katman basamakları olarak çıkıyor, 0,3 mm olarak değil.
2. C1'in dayanımı: omuz kesiti, pabuç yatağı ve daha enerjik açılma çarpması.
3. Ucun aerodinamik etkisi: mevcut rotor hesabı 0,98 R'de bitiyor, değişen bölge kapsam dışı; CFD yapılmadı.
4. Durdurmayı gösterecek bir kısa mafsal numunesi: B3 tipi numunede çatalın baskı düzlemi burnu kestiği için yüzey
   ayrı kenar mastarında kalıyor; numune durdurmayı gösteremiyor. Yeni bir numune yerleşimi tasarlanmadı.
5. C1 için tam katlanma döngüsü matrisi ve yay pencereleri (yalnızca beş temsilî durum koşuldu).

## 6. Ayrı tutulan seçenek: B5 delik pahı

Delik girişlerine 0,25 mm pah, önceki kayıttaki sayılmayan çözümlerde dil deliğindeki talebi %22–33 düşürmüştü; bedeli
düz yatak boyu (dilde 2,0 mm'den 1,5 mm'ye, yanakta 1,8 mm'den 1,55 mm'ye). Durdurmayla geometrik olarak çakışmıyor ve
birlikte kurulabilir. Kanıtı sayılmadığı için C1'e alınmadı; yük dengesi onarılınca ilk çözülecek şey bu.

## 7. Fiziksel adımlar

Bu kayıt hiçbir baskı ya da test başlatmıyor. Sahibinin ikinci fiziksel baskısı **elle çalıştırılan CT4**'tür; B3 ya da
C1 değil, motor testi de değil.
