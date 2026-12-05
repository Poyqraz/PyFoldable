# Operatör notu: `SB-h231-p8-t20-c18-fwd55-r73-rf2-s13`

Bu not, basılacak şeyi adıyla söyler. Buradaki ayarlar bir **referans süreçtir**: proje dosyaları komut satırından
dilimlenmiş, yeniden açılmış ve takım yolları incelenmiştir, ama bu projelerle hiçbir parça basılmamıştır.
Operatörün kendi yazıcısı, nozülü, tablası ve filamenti bilinmiyor.

## Basılacak dosyalar

| Tabla | Proje | Parçalar | Konum |
|---|---|---|---|
| A | `slicer/SBs13_plateA_blade_parts.3mf` | `…_catal_print_pose.stl` (çatal), `…_dil_print_pose.stl` (dil) | verildiği gibi; **döndürülmez, ölçeklenmez** |
| B (isteğe bağlı) | `slicer/SBs13_plateB_gauges.3mf` | mastar pim 770 / 780 / 790, klips × 2 | pimler dik, başı tablada; klipsler yatık |

Dosya adları ve SHA-256 özetleri `MANIFEST.json` içindedir.

## Yön ve nedeni

İki kanat parçası, katlanma tarafındaki kanat kenarının hemen içinden kesilmiş düzlük üzerinde **dik** durur: veter
yukarı, pim ekseni yatay.

- **Üretim açısından:** yanaklar arasındaki yarık düşeydir ve destek istemez; yuva halkaları düşey yüzlerdir;
  pim deliği yatay eksenlidir, tavanı köprüyle kapanır (destek konmaz, delik içi temiz kalır). Hücum kenarı
  tarafındaki yuva cebi tablaya yakın yarıdadır ve yarıçaplı bir geçişle açılır; firar kenarı tarafındaki dolgu
  45° eteklidir. İkisi de desteksiz basılacak biçimde seçilmiştir; gerçekten öyle olup olmadığı
  `slicer/PROCESS_REFERENCE_SBs13.md` içindeki takım yolu incelemesinde yazılıdır.
- **Malzeme açısından:** katmanlar veter boyunca yığılır (katman düzlemi açıklık ve pim eksenini içerir). Pimin
  açıklık yönündeki çekmesi (merkezkaç) katman düzlemindedir; deliğin iki yanındaki net kesit bu çekmeyi katman
  içinde taşır. Veter yönündeki her gerilme ise katmanlara diktir: deliğin çevresinde bu yönde oluşan çekme ve stop
  kuvvetinin (veter yönünde) duvarda ve kuyruk kökünde doğurduğu çekme katmanlar arasıdır. Sayısal kayıtta
  belirleyici ölçütlerden biri yanak deliğindeki katmanlar arası çekmedir ve bu yönde keşif sınırı yarı yarıya
  düşüktür (40 MPa'ya karşı 20 MPa). Yön bu yüzden bir uzlaşmadır: parçayı düz yatırmak katmanlar arası yönü pim
  eksenine taşır, ama yarığa ve yanak altlarına destek ister.

## Referans süreç ayarları (geçici) ve gerçekte kullanılanlar

Referans projedeki ayarların tam listesi `slicer/settings/` altındadır; profil varsayılanından farklı olanlar
`slicer/PROCESS_REFERENCE_SBs13.md` içindeki tablodadır. Aşağıdaki tablo **operatör tarafından** doldurulur; sol
sütun referans değerdir, gözlem değildir.

| Ayar | Referans (geçici) | Gerçekte kullanılan |
|---|---|---|
| Yazıcı / nozül | Bambu Lab P1S, 0,4 mm | |
| Filament | Generic PLA | |
| Tabla tipi | proje dosyasında "Cool Plate" yazar: komut satırının varsayılanıdır, **öneri değildir** | |
| Katman yüksekliği | 0,20 mm | |
| Duvar sayısı | 3 | |
| Dolgu | %100 | |
| Duvar üreteci | Tabla A: Arachne; Tabla B: klasik | |
| Destek | Tabla A: yalnız tabladan yükselen ağaç destek; Tabla B: yok | |
| Kenarlık (brim) | Tabla A: dış, 3 mm; Tabla B: yok | |
| Diğer değiştirilen her ayar | — | |

## Referans dilimlemede işlevsel yüzeylere değen dört şey

Takım yolu incelemesi (G-kodundan; basılmış parça yok) şunları işaretledi. Bunlar bu yön ve bu ayarlarla
beklenen kusurlardır; **bu yüzden paket bir tasarım taslağıdır, hazır bir baskı talimatı değildir**:

1. **Dilin stop yüzü destek üstünde.** Kuyruğun çalışan yanağı (stop duvarına dayanan yüz) bu konumda tablaya
   bakar; 5,95 mm²'lik taşıma bandının 3,13 mm²'si 0,2 mm aralıklı desteğin, 2,82 mm²'si boşluğun üstündedir.
   Stop oturması ölçülürken (protokol S1–S3) bu yüzün durumu ayrıca yazılır.
2. **Alt kuyruk kökü tablaya bakan bir çentik tavanı.** 2 mm yarıçapın alt kökü destek ya da boşluk üstünde
   basılır (3,83 / 5,15 mm²) ve dikiş başlangıçları yarıçapa 0,5 mm'den yakındır.
3. **Yarık ağzında kenarlık.** Dış kenarlığın 49,7 mm'si yanaklar arasındaki 2,5 mm'lik yarığın içine girer;
   sökmek için yarığa ince bir alet sokmak gerekir. Çatal için kenarlığı kapatmak bunu giderir, ama bu referans
   projede denenmemiştir.
4. **Pim deliğinin tavanı boşluk üstünde kapanır** (en büyük desteksiz açıklık 2,25 mm, köprü yok) ve dikişler
   deliğin yüzle birleştiği köşededir. Delik, tabla normali yönünde 8,20, düzlem içinde 8,25–8,30 mm dilimlenir.

Yuva halkalarına, cebin yarıçaplı kenarına ve 45° eteğe destek değmez; halka yüzü her katmanda dış duvardır ve
üzerinde dikiş yoktur. Pim deliklerinde, yanaklar arasında ve stop cebinde destek yoktur.

## Destek ve söküm

Desteğin model yüzeyine değdiği her yer, yüzeyin adı ve mafsal çerçevesindeki konumuyla
`slicer/PROCESS_REFERENCE_SBs13.md` içinde listelenmiştir. Baskıdan sonra şunlar kaydedilir:

- destek gerçekte nerede oluştu (referans listeyle aynı mı);
- hangi yüzeyde iz kaldı; iz bir **işlevsel yüzeyde** mi (delik duvarı, yuva halkası, yanak iç yüzü, stop yanağı
  ve duvarı, kuyruk kökü);
- söküm için işlevsel bir aralığın içine alet sokmak gerekti mi.

İşlevsel bir yüzeyde iz varsa parça zımparalanmadan önce fotoğraflanır ve ölçüm protokolündeki yüzey gözlemi
bölümüne yazılır.

## Baskıdan sonra kaydedilecekler

Yazıcı, nozül, tabla; filament (üretici, tür, parti, kurutma); dilimleyici sürümü; kullanılan proje dosyasının adı
ve özeti; referanstan değiştirilen ayarlar; baskı süresi ve hatalar; oda sıcaklığı. Sonra `OLCUM_PROTOKOLU.md`.

## Yapılmaz

Parçanın yönünü değiştirmek, deliği ya da boşlukları baskıdan önce telafi etmek, yük uygulamak, motor çalıştırmak.
