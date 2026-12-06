# Buradan başlayın: `SB-h231-p8-t20-c18-fwd55-r73-rf2-s13-env36-s14-fl8` kısa mafsal numunesi (B3)

**Bu paket bir tasarım taslağıdır.** Hiçbir parça basılmadı, hiçbir donanım satın alınmadı, hiçbir ölçüm yapılmadı.
Paket sahibine özeldir (kanat, sahibin kaynak dosyasından türetilmiştir) ve kimseye gönderilmemiştir. Baskıya başlama
kararı sahibindir. Numune kimliği `552b1e4e3037`, mafsal kimliği `97581ea68d7a`.

## Bu numune nedir

Seçilen B3 revizyonunun (660,4 mm rotor, mafsal 0,70 R'de, öne katlanan, Ø8 pivot) mafsalının, iki yanında kısa kanat
parçalarıyla kesilmiş hâlidir: bir **çatal** (iç kanat tarafı), bir **dil** (dış kanat tarafı) ve bir **kenar mastarı**.
Mafsalın kendisi (delikler, yarık, kılavuz yüzler, dil, yuva halkaları, stop kuyruğu ve duvarı) tam rotordakiyle aynı
katıdır.

A1 numunesinden farkları:

| Konu | A1 numunesi | B3 numunesi |
|---|---|---|
| Dilin baskı düzlüğü | hücum kenarı (katlanma) tarafında; katlanmayı bitiren kenarı kesiyordu | **firar kenarı tarafında**, dil parçasının kendi kenarından kesilir (düzlük parça boyunun yaklaşık %70'i boyunca uzanır); katlanma tarafındaki kenar rotordaki gibidir |
| Katlanma ucu | numunede 97,7°'ye kadar serbest; rotorunki değil | **kenar mastarı** çatalın düzlüğüne dayalıyken rotorunki (CAD: ilk temas 86,70°); mastarsız 97,7° |
| Yanak iç yüzleri | tüm yüz | pim çevresinde Ø16,2 **kılavuz yüz**; dışında 0,15 mm geri çekilmiş |
| Yuva halkası | Ø13 | Ø14 |
| Donanım | S5 (ölçüler geçici) | S5C (ölçüler standart ve katalog sayfalarından okundu); 5,3 × 12 × 1,0 pul |

Dilin firar kenarı tarafındaki ince kama (parça hacminin %4,3'ü) numunede yoktur; rotorda vardır. Numune bu yüzden o
kenarda rotordan biraz daha zayıftır.

## Parça listesi (bir numune)

| No | Parça | Adet | Ölçü / tanım | Durum |
|---|---|---|---|---|
| 1 | Çatal (`…_catal.stl`) | 1 | iki yanak 1,8; kılavuz yüzler arası 2,5; delik Ø8,2; Ø14 yuva halkaları; kelepçe bloğu | basılacak |
| 2 | Dil (`…_dil.stl`) | 1 | dil 2,0; delik Ø8,2; stop kuyruğu; çeki kulağı | basılacak |
| 3 | Kenar mastarı (`…_kenar_mastari.stl`) | 1 | çatalın baskı düzlüğünün kestiği kenar parçası | basılacak; yük taşımaz |
| 4 | Kovan | 1 | Ø8,0 dış / Ø5,6 iç; boy = **ölçülen** mafsal kalınlığı + 0,15…0,35; anma kalınlıkta (6,10) bu 6,25…6,45 demektir: 0,1 mm adımlı katalogda 6,3 ya da 6,4 | çelik; satın alınmadı. Kovanın kendi boy ve çap toleransı (ISO 2768-m) bu 0,2 mm'lik pencere kadardır: eldeki kovan **ölçülerek** seçilir ya da alıştırılır |
| 5 | Pul | 2 | Ø12 dış / Ø5,3 iç / 1,0 kalın (NF E 25-513) | satın alınmadı |
| 6 | Vida | 1 | M5 × 12, bombe başlı, altıgen yuvalı (ISO 7380-1); baş Ø9,5 × 2,75; anahtar 3 | satın alınmadı |
| 7 | Somun | 1 | M5 ince somun (ISO 4035); anahtar ağzı 8, yükseklik 2,7; diş kilitleyici ile | satın alınmadı |
| 8 | Basılı mastar pimler (isteğe bağlı) | 3 | Ø7,70 / 7,80 / 7,90 | yalnız geçme gözlemi |

Kaynaklar ve boşluk toplamı kaydın `TABLES_B3.md` dosyasındadır (S5C bölümü). Bu liste bir satın alma talimatı
değildir.

## Sıra

1. `OPERATOR_NOTU.md`: hangi dosya, hangi konum, hangi ayar; referans dilimlemenin işlevsel yüzeylerde gösterdikleri.
2. Baskı (sahibin kararıyla). Dilimleyici, yazıcı, filament ve değiştirilen her ayar kaydedilir.
3. `OLCUM_FORMU.md`: **yüksüz** montaj ve ölçüm. Form boştur; "beklenen" sütunu CAD değeridir.
4. Tam rotorun montaj sırası ve parça listesi: kaydın `assembly/MONTAJ.md` dosyası.

## Kenar mastarının kullanımı

Mastar, çatalın baskı düzlüğünün kestiği parçadır; kesik yüzü çatalın düzlüğüne dayanır ve mafsal çevresinde (duvar
yarıçapının 3 mm dışına kadar) çatalın rotordaki kenarını geri verir. Katlanma denemesi **iki kez** yapılır: mastarsız
ve mastar elle çatalın düzlüğüne dayalı tutularak. Mastar yapıştırılmaz; yük taşımaz. Mastarın yerine oturup
oturmadığı (düzlükle arasında ışık boşluğu var mı) formun K bölümüne yazılır.

## Yapılmaz

- Yük uygulanmaz, motor çalıştırılmaz, parça döndürülmez. Bu numune için yük adımı tanımlı değildir.
- CT1/CT4 numunelerinin yük adımları, sınır değerleri, önceki kayıtlardaki devir sayıları ve bu kayıttaki benzetim
  durumları (hızlanma süreleri, devirler) bu numuneye **taşınmaz**.
- Bu numunenin elde açılıp kapanması, rotorun kendiliğinden açılıp kapanacağını göstermez.
- Sıkışma görülürse bütün boşluklar birden büyütülmez: önce ölçülür, sonra tek bir şey değiştirilir.
