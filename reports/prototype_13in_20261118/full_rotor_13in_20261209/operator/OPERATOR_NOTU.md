# Operatör notu: 13 inç (330,2 mm) R13 tam rotor, PLA ve ASA, Bambu Lab P1S 0,4 mm

**Amaç:** rotorun tam boyda basılıp **motorsuz** monte edilmesi; kanat biçimini, mafsal yüzeyini, donanım oturmasını ve elle
katlanmayı görmek ve ölçmek. Motor bağlantısı **tasarlanmadı** (mil deliği ve cıvata deseni yok): rotor motora takılmaz,
döndürülmez, yüklenmez. Fiziksel nitelik yok.

Bu not, eski 660,4 mm S95R kitinin ve kısa numunelerin yerine geçmez; onlar oldukları gibi kalır. Bu kitin dosyaları yalnız
aşağıdakilerdir.

## 1. Basılacak dosyalar (malzeme başına bir plaka)

Dosyalar sahibin özel klasöründedir: `outputs/private/full_rotor_13in_20261209/`. SHA-256 değerleri paket listesindedir
(`package/PAKET.json`).

| Malzeme | Bambu Studio projesi | Plakada |
|---|---|---|
| PLA | `slicer/R13/projects/R13_PLA_P1S04_plate1.3mf` | 2 × iç kanat + kök (`ic_kanat_kok`), 2 × dış kanat (`dis_kanat`), 1 × göbek alt (`gobek_alt`), 1 × göbek üst (`gobek_ust`) |
| ASA | `slicer/R13/projects/R13_ASA_P1S04_plate1.3mf` | aynı altı parça |

- Bir plaka = bir rotorun bütün basılı parçaları. İki kanat **aynı parçanın iki kopyasıdır** (ayna değil); montajda biri
  180° çevrilerek takılır.
- Ölçek %100, birim mm. Parçaları **yeniden yönlendirmeyin, otomatik yerleştirme yapmayın, ölçeklemeyin**: yönler mafsalın
  kayma yüzeyleri dik duvar olacak biçimde seçildi.
- PLA ve ASA takımları ayrı tutulur ve etiketlenir (kalemle, kök yüzüne: `PLA-İ1`, `ASA-D2` gibi).

## 2. Profiller ve bilinmeyenler

- Makine "Bambu Lab P1S 0.4 nozzle"; işlem "0.20mm Standard @BBL X1C"; filament **"Generic PLA" / "Generic ASA"**
  (marka ve tür bilinmediği için genel profil). 3 duvar (Arachne), %100 doluluk, XY telafisi yok, tabladan destek, dış brim.
- **Tabla:** projede **Textured PEI** varsayıldı. Gerçek tabla farklıysa projede tabla tipini değiştirip yeniden dilimleyin
  ve formda yazın (Generic ASA profilinde Cool Plate için tabla sıcaklığı yoktur).
- Sıcaklıklar genel profilin değerleridir; üreticinin değeri değildir. Filamentinizin üreticisi başka değer veriyorsa onu
  kullanıp formda yazın. Çekme (shrinkage) telafisi girilmedi.
- **ASA:** kapak ve kapı kapalı basın; filament kuru olsun; plaka soğumadan parçaları sökmeyin.
- Süre ve filament dilimleyici **tahminidir** (paket listesinde).

## 3. Baskıdan önce bakın

- Kanatlar **hücum kenarı üstünde dik** durur ve tablaya küçük şeritlerle basar. Dış kanatlar ve göbek yarıları 8 mm brim
  ile tutunur; **iç kanatlar** iki küçük adacık üzerinde durur ve brim onlara ulaşmaz (çevrelerini destek tabanı sarar).
  İlk katmanları izleyin; bir kanat kalkarsa baskıyı durdurup formun Bölüm 7'sine yazın. Tabla temiz olsun.

## 4. Baskıdan sonra: söküm sırası

Önce **ölçün** (formun Bölüm 1'i), sonra gerekiyorsa tek bir düzeltme yapın.

1. Plaka soğuduktan sonra parçaları brim ile birlikte alın; brimi hücum kenarından dikkatle soyun.
2. **Göbek yarıları:** destek yoktur.
3. **İç kanat + kök:**
   - Kök mili, yaka ve kök geçişinin altındaki destek: aşağı ve yana doğru sökün. Bu destek milin alt yüzüne değer (göbeğe
     oturan yüz): önce mili ölçün (P9), sonra gerekirse hafifçe düzeltin.
   - Yarığın hücum kenarı ağzındaki alçak destek bandı: **ağızdan dışarı**, hücum kenarı yönüne çekin. Yarığın kayma
     yüzlerinde destek yoktur; içeriye alet sokmayın.
   - Hücum kenarı altındaki alçak bantlar: aşağı doğru.
   - **Katlanma karşı yüzeyi (facet)** destek arayüzü üzerine basılır; çizilenden yaklaşık 0,1 mm derin çıkması beklenir.
     Zımparalamadan önce lup ile bakın ve formda yazın.
4. **Dış kanat:**
   - Dilin üst kayma yüzünün yanındaki destek sütunu: yüzden **uzağa**, açık tarafa doğru, sonra aşağı çekin; dil yüzünü
     kazımayın.
   - Ped yanındaki küçük destek (ısırık boşluğunda) ve uç / hücum kenarı altındaki destek: aşağı ve uca doğru.
5. Pim delikleri desteksizdir; tepe noktası havada kapanır. Kovan (4,5 mm) elle geçmiyorsa zorlamayın, formda yazın.

## 5. Metal parçalar (rotor başına; hiçbiri satın alınmadı ya da ölçülmedi)

| Adet | Parça | Ölçü | Not |
|---|---|---|---|
| 2 | Kovan (pim), paslanmaz 18-8, M3 için düz ara parça | dış 4,5 × iç 3,2; katalog boyu 6 | ölçülen mafsal kalınlığı + 0,15 mm boyuna kesilir (en çok + 0,35), çapağı alınır |
| 4 | Pul ISO 7089 M3 | 7,0 × 3,2 × 0,5 | standart tablo değeri |
| 2 | Vida NBK SSH-M3, ultra alçak başlı, altıgen lokma | baş 6,0 × 1,3, lokma 1,5; **boy 8 mm** | pul + kovan + pul + somun = 7,45–7,65 mm; 8 mm vida somunun dışına 0,35–0,55 mm çıkar (bir diş adımı 0,5). Vida ucu en az somun yüzüyle aynı hizada olmalı; değilse 10 mm boy (somunun dışına yaklaşık 2,4 mm taşar). 8 mm boyun üreticinin listesinde olduğu okunmadı |
| 2 | İnce somun ISO 4035 M3 | anahtar ağzı 5,5 × 1,8 | orta mukavemet vida sabitleyici ile |
| 4 | Göbek cıvatası ISO 4762 M3 × 16 | | standart tablo; göbek 12 mm |
| 8 | Pul ISO 7089 M3 (göbek) | 7,0 × 3,2 × 0,5 | |
| 4 | Somun ISO 4032 M3 (göbek) | anahtar ağzı 5,5 | |

Aletler: 1,5 mm altıgen anahtar (SSH vida), 2,5 mm altıgen anahtar (göbek cıvataları), 5,5 mm anahtar ya da lokma,
kovan için küçük testere ve eğe, kumpas, sentil.

## 6. Montaj sırası

**Emme yüzü** kanadın **bombeli** yüzüdür (rotorun itme yönüne, göbek üst yarısı tarafına bakar); **basınç yüzü** düz /
hafif içbükey yüzdür.

Her kanat için:

1. Mafsal kalınlığını ölçün (form P6); kovanı bu kalınlık + 0,15 mm boyuna kesin, ölçün (form H1).
2. Dış kanadın dilini yarığa **açık konumda** sürün; stop kuyruğu cebine girsin.
3. Kovanı üç delikten geçirin.
4. **Emme yüzünden:** pul + SSH-M3 vida. **Basınç yüzünden:** pul + ince somun (vida sabitleyici ile).
5. Vidayı 1,5 mm anahtarla tutup somunu 5,5 mm anahtarla, pullar kovanın uçlarına dayanana kadar sıkın. Kovan mafsaldan
   uzundur: pullar yanakları sıkmaz, dış kanat elle dönmelidir (form M3).
6. Dış kanadı elle bir kez katlayıp açın; takılma varsa zorlamayın.

Göbek:

7. İki iç kanadın kök milini göbek alt yarısının yuvalarına oturtun: yaka omzu yuvaya dayanır, mildeki düzlük yuvadaki
   düzlüğe gelir. İkinci kanat birinciye göre 180° çevrilidir.
8. Üst yarıyı kapatın; 4 cıvatayı pullarla takıp somunları **çapraz sırayla, hafifçe** sıkın. Delikle göbek dış kenarı
   arasındaki duvar yalnız 1,3 mm'dir: fazla sıkmayın, çatlak olursa formda yazın.

Söküm aynı sıranın tersidir.

## 7. Bilinen açık noktalar (baskıda bakılacak)

- Katlanma karşı yüzeyi destek üzerine basılır (yaklaşık 0,1 mm derin); başka bir yön ise yarığı destekle doldurur.
- Dil 1,6 mm (eski "beş ekstrüzyon genişliği = 2,0 mm" kuralının altında); dilimlemede dört duvar çizgisiyle dolu basılıyor.
- CAD'e göre oynaklıkla ilk temas pedden önce mafsal içinde olabilir (94,25–94,5°); formda K3.
- Uç bölgesinde iki dış duvar arasında küçük boşluklar (uçtan 0,45–3 mm arasındaki bölgede örneklerin yaklaşık %3,7'si)
  dilimlemede görülür.
- İç kanatların ilk katmanı iki küçük adacıktır; brim onlara ulaşmaz. Özellikle ASA'da kalkma riski.
- Göbekte motor bağlantısı yok; kelepçe duvarı ince.

Hiçbir yazdırma işi gönderilmedi; projeler yalnız hazırlandı.
