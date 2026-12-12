# Karar ve kapanış özeti: açık mafsal yüzeyi, yük hesabı ve işlevsel numune (2026-12-08/09)

Ayrıntı ve sayılar: [`README.md`](README.md). Bu kayıttaki hiçbir şey baskı, ölçüm, motorlu çalıştırma ya da dayanım
niteliği değildir (`physical_qualification` her dosyada false). Var olan tek fiziksel gözlem hâlâ CT4'ün elle
gözlemidir.

## Fiziksel olarak ne değişti

Tasarım adayı **S95R**. Pervanenin mimarisi, mafsalı, göbeği ve ucu C1'inkidir. Değişenler:

1. **Çatalda yanak dolgusu (sabit).** Her yanak, tek başına yeterince kalın olduğu her yerde bırakıldı. C1'de yanaklar
   yalnız ikisinin birden kalın olduğu kuşakta vardı; kuşağın yanında kanat boydan boya delikti.
2. **Dilde dolgu (dış kanatla birlikte döner).** Yanağın hâlâ eksik olduğu yerde dilin kendi katmanı dolduruldu ve
   katlanma yolu boyunca üstünden hiçbir yanak geçmeyen yerde emme yüzüne kadar yükseltildi.
3. **Katlanma stopu 100° yerine 95°**, ve stopun ısırığının dilin kenarından ayrıldığı keskin iç köşeye **1,0 mm kök
   yarıçapı** (yalnız malzeme kaldırır).
4. **Pivotta alçak başlı vida, baş emme yüzünde.** Basılı parçalar aynıdır; yalnız parça listesi değişir.
5. **İşlevsel numune:** iki parça da kendi firar kenarı düzlüğünde basılır; ped ve karşı yüzey monte edilen parçaların
   kendisindedir, mastar yoktur.

## Neden

- **Yüzey.** Mal sahibinin gördüğü açıklık esas olarak kuyruk cebi değil, yanak kuşağının yanındaki boydan boya
  deliklerdi. Uçtan uca açık alan mafsal penceresinin %11,8'inden %2,4'üne indi (100° stopun daha uzun ısırığıyla %2,7). İndirgenmiş akış modelinde açıklık
  sürüklemesinin tamamına yakınını sabit yanak dolgusu alıyor; dış kanattaki dolgu küçük bir kaldırma kazancı veriyor;
  yüzeye kadar yükseltme modelde ayırt edilemiyor, ama kuyruk bölgesindeki en derin girintiyi kaldırdığı için tutuldu.
- **Stop açısı.** Onarılan yük hesabıyla ilk kez kabul edilen temas çözümleri, dilin yöneten çekmesini ısırığın köküne
  koyuyor: C1'de güvenlik katsayılı keşif sınırının %31 üstünde, kök yarıçapıyla hâlâ %3 üstünde, 95°'de altında (dolgularla
  0,89); her biri tek bir yerel ağ düzeyinde, yakınsama gösterilmedi. Paket boyu son beş dereceye bağlı değil; 100° dayanım payını karşılıksız harcıyor.
- **Donanım.** Mal sahibinin yönü: bağlantı elemanları ne kadar az görünür ve ne kadar gömülü olursa o kadar iyi. Yığın
  mafsaldaki kalan sürüklemenin yaklaşık yarısı. Yanaklar 1,8 mm ve pimi taşıdığı için pul gömülemiyor; katalog
  parçalarıyla yapılabilen alçak baş, modelde yığının sürükleme maliyetinin yarısını, kaldırma maliyetinin hemen hepsini
  alıyor.

## Ne doğrulandı

- **Yük hesabı:** eski reddin nedeni bulundu (dönme altında doğrusal bağlama sahte bir kuvvet çifti üretiyordu) ve
  tolerans gevşetilmeden onarıldı; elle hesaplanabilen küçük durumlar test olarak duruyor. B3, T2, T95, C1, T95R, C1R ve
  S95R için kabul edilen çözümler var.
- **Hareket:** S95R'nin anma katlanması 95,00°'ye kadar serbest, ilk temas pedde. Oynaklı duruş kümesinin tamamı (81 duruş,
  2989 durum): 1,0°'den 94,5°'ye kadar her duruş serbest, çözülmemiş durum yok; oynaklık stopu en çok çeyrek derece öne
  alıyor (94,75°'de 19 duruşta temas). SolidWorks'te S3 için girişim yok, oynaklık taraması C1 ile aynı; S95R için kısa doğrulama README'de.
- **Dinamik:** 95° ile 100° stoplara varış benzer; varışı belirleyen hız değişiminin süresi. Yavaş bir hız geçmişi,
  **aday bir kontrol gereksinimi** olarak adlandırıldı (nitelikli bir sınır değil).
- **Numune:** yeni düzen bir CAD testinde kuruluyor ve stopa kadar katlanıyor; dilimleme ve SolidWorks montajı README'de.
- **Gizlilik:** paket boyundan ve kirişle ölçeklenen uzunluklardan kaynak kirişi geri veren değerler güncel ağaçtan
  çıkarıldı; bu, eski commit'lerde, PR kayıtlarında, klonlarda ve çatallarda kalanları silmez (README bölüm 9).

## Doğrulanmayan ve açık kalan

- **Mafsal akış açısından sürekli değil.** Kalan kaldırma kaybının çoğu yanak kuşağının arkasında, çoğu da pimin dış
  tarafında; orada hiçbir yerel dolgu işlemiyor. Neden: dilin katmanı düz, kesit kamburlu ve firar kenarına doğru
  inceliyor. Bu, yuvanın kendisinin değişmesini ister (bir sonraki tasarım sorusu).
- **Kuyruk bölgesi düz değil:** firar kenarı şeridinde emme yüzünde yerel kalınlığın yaklaşık yarısı kadar bir basamak
  kalıyor.
- **Dil deliği** her tasarımda keşif sınırında ya da üstünde (0,94–1,02; aday 1,002 ile sınırın üstünde) ve bu temas
  tepesi ağ yakınsamış değil. 95°'nin kök değeri de bir düzey daha inceltilirse sınıra çıkabilir; pay gösterilmiş değildir. Isırık
  kökünde yalnız bir yerel ağ düzeyi var.
- **Stopların çarpma katılığı bilinmiyor;** duyarlılık modeli 95° ile 100°'yi sıralayamıyor.
- **Tam gömülü pivot** bu mafsalda yok; farklı bir pivot gerektirir.
- Akış sayıları dönmesiz, duvar fonksiyonlu, aralıkları çözmeyen bir dilim modelinden gelir: yön gösterir, rotor
  sonucu değildir. Aerodinamik kazanan ilan edilmedi; verim yüzdesi verilmedi.
- Hiçbir parça basılmadı, hiçbir donanım satın alınmadı ya da ölçülmedi.

## Bir sonraki tek fiziksel gözlem

S95R işlevsel numunesini basıp **yüksüz** monte etmek ve [`specimen/GOZLEM_FORMU.md`](specimen/GOZLEM_FORMU.md) formunu
doldurmak: katlanma pedin karşı yüzeye oturmasıyla mı bitiyor, hangi ölçülen açıda; açık konumda kuyruk bölgesi kapalı ve
serbest mi. Operatör notu: [`specimen/OPERATOR_NOTU.md`](specimen/OPERATOR_NOTU.md). Operatöre hiçbir şey gönderilmedi.
