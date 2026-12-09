# Montaj paketi: `SB-h231-p8-t20-c18-fwd55-r73-rf2-s13-env36-s14-fl8` (B3), iki kanatlı tam rotor

**Durum: tasarım modeli.** Hiçbir parça basılmadı, hiçbir donanım satın alınmadı ya da ölçülmedi. Aşağıdaki sıra CAD
üzerinde denetlenmiştir (hangi adımın nasıl denetlendiği yanında yazılıdır); fiziksel bir montaj gözlemi değildir.
Ölçüler mm, kütleler tasarım kütle modelindendir (PLA 1,24 g/cm³, tam dolu; çelik 7,85 g/cm³).

## Parça listesi (bir rotor)

| No | Parça | Adet | Ölçü / tanım | Kaynak ve durum | Kütle (adet başına) |
|---|---|---|---|---|---|
| 1 | Göbek alt yarısı (`gobek_alt`) | 1 | Ø66 × 12; kök mili ve bilezik yuvaları; 4 × Ø4,3 kelepçe deliği (Ø54 çemberde 60°, 150°, 240°, 330°); motor tarafı delikleri **parametredir** | basılı; üretici modelden STEP | 41,4 g |
| 2 | Göbek üst yarısı (`gobek_ust`) | 1 | Ø66 × 12; alt yarının karşılığı | basılı; üretici modelden STEP | 41,7 g |
| 3 | İç kanat, kök milli ve çatallı (`ic_kanat_kok`) | 2 | kök mili Ø16, bilezik Ø22 × 5 (1,5 mm düzlükle), göbekten mafsala kanat, çatal: iki yanak 1,8, kılavuz yüzler arası 2,5, delik Ø8,2, Ø14 yuva halkası | basılı; üretici modelden STEP | 66,8 g |
| 4 | Dış kanat, dilli (`dis_kanat`) | 2 | mafsaldan uca; dil 2,0, delik Ø8,2, stop kuyruğu | basılı; üretici modelden STEP | 10,05 g |
| 5 | Kovan (`burc_S5C`) | 2 | Ø8,0 dış / Ø5,6 iç; boy = **ölçülen** mafsal kalınlığı + 0,15…0,35 (katalogda 0,1 adım: 6,3 ya da 6,4) | çelik; ölçüler katalog sayfasından; satın alınmadı | 1,26 g (6,25 mm boyda) |
| 6 | Pul (`pul_5p3x12x1`) | 4 | Ø12 / Ø5,3 / 1,0 (NF E 25-513) | ölçüler standart tablosundan; satın alınmadı | 0,71 g |
| 7 | Vida (`civata_M5x12_bombe`) | 2 | M5 × 12, bombe başlı, altıgen yuvalı (ISO 7380-1); baş Ø9,5 × 2,75; anahtar 3 | ölçüler standarttan; satın alınmadı | modelde 3,4 g (düz silindir; gerçek daha hafif) |
| 8 | Somun (`somun_M5_ince`) | 2 | M5 ince somun (ISO 4035); anahtar ağzı 8, yükseklik 2,7; diş kilitleyici ile | ölçüler standarttan; satın alınmadı | 0,76 g |
| 9 | Kelepçe vidası (`civata_M4x30_silindir`) | 4 | M4 × 30, silindir başlı | göbek yarılarını birleştirir; satın alınmadı | modelde 4,2 g (düz silindir) |
| 10 | Kelepçe somunu (`somun_M4`) | 4 | M4 | satın alınmadı | 0,75 g |

Rotor toplamı (SolidWorks, 24 bileşen): **270,2 g**; ağırlık merkezi rotor ekseninde, z = 8,91 mm; mil ekseni
çevresindeki atalet açıkken 4,859 × 10⁻³, iki kanat katlıyken 4,583 × 10⁻³, tek kanat katlıyken 4,721 × 10⁻³ kg·m². Bir kanat
(iç + dış + pivot donanımı) 83,7 g. İki kanat aynı parçaların 180° döndürülmüş kopyasıdır; modeldeki dengesizlik sıfırdır.
Tek kanat katlıyken ağırlık merkezi eksenden 1,41 mm kayar (yaklaşık 380 g·mm). Gerçek dengesizlik baskı ve donanım
saçılmasıdır: iki kanat **tartılarak** eşleştirilmelidir.

## Montaj sırası

**Göbek (bir kez):**

1. **Kök millerini denetleyin.** Bilezik ve mil çapaksız olmalı; bilezikteki düzlük temiz olmalı. *Denetim: yok;
   yuva boşluğu yarıçapta 0,15 mm'dir ve baskıda doğrulanması gerekir.*
2. **İki iç kanadı alt göbek yarısına oturtun.** Her kök mili kendi yuvasına, bileziğin düzlüğü yuvanın düzlüğüne
   gelecek biçimde. İki mil ekseni aynı çap üzerinde değildir (her biri kendi kanat kökünün veter ortasındadır); parça
   yanlış yuvaya oturmaz. *Denetim: katı modelde kök, kanat ve göbek yarıları arasında örtüşme 0 mm³.*
3. **Üst yarıyı kapatın ve dört M4 vidayı takın.** Vidalar kök millerinin ve kanat köklerinin yanından geçer.
   *Denetim: her deliğin çapında bir silindir iki köke karşı 0 mm³ (ilk düzende iki vida kanat kökünü kesiyordu;
   desen çevrildi). Vidaların ön yükü ve göbek yarılarının açılması değerlendirilmedi.*
4. **Santrifüj yük yolu:** kanadın kuvveti bileziğin omzundan göbeğe geçer; kelepçe vidaları bu yükü taşımaz.

**Her kanat mafsalı (iki kez):**

5. **Parçaları denetleyin.** Üç delikten Ø8 kovan elle geçmeli; yuva halkaları, kılavuz yüzler ve yarık çapaksız
   olmalı. Mafsal kalınlığını yuva halkası üzerinde ölçün ve kovan boyunu buna göre seçin.
6. **Dış kanadı katlı konumda yerine sürün.** Dili, dış kanat katlanmışken açıklık boyunca çatalın yarığına sokun.
   *Denetim: A1 için yapılan takma taraması (katlı konumda açıklık boyunca) bu revizyon için yinelenmedi; mafsalın dil,
   yarık ve kuyruk geometrisi aynıdır.*
7. **Kovanı takın;** iki ucu yuva halkalarından eşit taşmalı.
8. **Baş tarafı:** vidaya bir pul geçirin, vidayı kovanın içinden sürün. **Somun tarafı:** öbür pulu ve somunu takın.
   Somunu, pullar **kovanın iki ucuna** dayanana kadar sıkın; yanaklar sıkıştırılmaz. Diş kilitleyici kullanın. Pul
   elle ortalanmaz: Ø14 yuva halkası, pulun bütün kaçıklığında (en çok 0,81 mm) pulun kenarını düz yüzeyde tutar
   (en az 0,19 mm pay).
9. **Kanadı açın ve stopa dayayın.**
10. **Erişim.** Vida başına 3 mm altıgen anahtar pim ekseni boyunca, somuna 8 mm açık ağız anahtar yandan girer.
    *Denetim: bu revizyonun boşluklu katlanma taramasının erişim adımında vida ve somun tarafı, kanatlar açık ve katlıyken serbest bulundu.*
11. **İki yarıyı tartın** ve farkı kaydedin.

## Söküm sırası

1. Kanadı **katlı** konuma getirin. 2. Somunu ve somun tarafı pulunu çıkarın. 3. Vidayı baş pulu ile birlikte çekin.
4. Kovanı itin (sıkıysa ahşap bir çubukla; çekiçlemeyin). 5. Dış kanadı katlı konumda açıklık boyunca dışarı çekin.
6. Göbek için: dört M4 vidayı çıkarın, üst yarıyı kaldırın, iç kanatları yuvalarından alın.

## SolidWorks dosyaları (özel paket)

`rotor.SLDASM`, yapılandırmalar: `Acik` (0°), `Katli` (iki dış kanat 86,7°), `Tek_katli` (yalnız 1. kanat 86,7°), `Serbest`
(açı bağlantıları kapalı), `Patlatilmis` (on adımlı, servis sırasıyla), `Servis` (üst göbek yarısı ve dört kelepçe vidası
gizli: kök milleri ve yuvalar görünür), `Dinamik` (mil açısı ve iki katlanma açısı serbest: hareket çalışmaları ve
oynatma bu yapılandırmadadır).

Hiçbir bileşen sabitlenmemiştir. Göbek alt yarısı mil eksenine iki bağlantıyla oturur ve bir açı bağlantısıyla tutulur;
göbek grubunun öbür 21 bileşeni alt yarıya kilit bağlantısıyla bağlıdır; her dış kanat pim eksenine iki bağlantı ve bir
katlanma açısı bağlantısıyla bağlıdır. İkinci kanat birincinin 180° döndürülmüş örneğidir (ayna değil).

`gobek_alt`, `gobek_ust`, `ic_kanat_kok` ve `dis_kanat` **STEP'ten içe aktarılmış gövdelerdir; unsur geçmişleri
yoktur** (her parçada yazılıdır). Parametrik kaynak depodaki üreticidir (`pyfoldable/prototype/clevis.py`, bu kaydın
`tools/rev.py` ve `tools/hub.py` dosyaları); geometri değişikliği orada yapılır ve STEP yeniden üretilir. Donanım
parçaları SolidWorks'te unsurlarla kurulmuştur (sadeleştirilmiş silindir ve altıgenler; diş, baş kubbesi ve anahtar
yuvası yok). Göbek STEP'inde vida başı havşası ve somun cebi yoktur: M4 başları üst yüzde, somunlar alt yüzde durur.

Görüntüler (`goruntuler/`): açık, katlı, tek kanat katlı, servis ve patlatılmış görünümler; `rotor_acik.step`,
`rotor_katli.step`; kinematik katlanma dizisi (`rotor_katlanma_kinematik.gif/.mp4`); hareket çalışması tabloları
(`motion/`); sayısal modelin iki yörüngesinin oynatması (`sayisal_model_oynatma_*.gif/.mp4`). Betik: `tools/sw_rotor.py`;
herkese açık özet: `solidworks_B3.json`.

## Modelin söylediği ve söylemediği

- **Girişim (SolidWorks, çakışık yüzler sayılmadan):** yedi yapılandırmanın hiçbirinde girişim yok; kelepçe vidaları
  ile kanat kökleri ve göbek yarıları arasında da yok. Göbeğin ilk deliği düzeninde iki kelepçe vidası birer kanat
  kökünü kesiyordu (SolidWorks'te vida başına 28 mm³); desen çevrildikten sonra sıfırdır. Önceki yer tutucu göbekteki
  22,4 mm³ örtüşme de yoktur.
- **Katlanma ucu:** SolidWorks dış kanat ile iç kanat arasında 87,0°'de 0,010 mm³, 86,9°'de 0,004 mm³, 86,8°'de
  0,0004 mm³ girişim buluyor, 86,7°'de bulmuyor. `Katli` bu yüzden 86,7°'dedir. Üreticinin ikiye bölme araması ilk teması
  86,70°'de verir: iki bağımsız yol aynı yeri gösteriyor. Mafsalda tasarlanmış bir katlı-uç durdurucusu yoktur.
- **Zarf (SolidWorks uç noktaları):** açık, iki kanat katlı ve tek kanat katlı zarf ölçüleri özel mühendislik
  paketindedir (2026-12-08'den beri): katlı boy, mafsalın duvar yarıçapı üzerinden kaynak kanadın kordunu geri verir.
  Açık rotorun boyu rotor çapıdır (660,4 mm).
- **Hareket çalışması (SOLIDWORKS Motion Analysis, lisanslı):** mil hızı 1 s'de 1750 d/dk'ya, 1 s bekleme, 3 s'de sıfıra;
  kanatlar 60°'den bırakılır; pim sürtünmesiz, stop teması için değerler bildirilmiş varsayımlardır (ölçülmüş değil).
  İki kanat 0,06 s'de açık stopa varır, hızda stopta kalır, yavaşlamada mil yaklaşık 163 d/dk'ya düştüğünde 5°'yi geçer
  ve 4,98 s'de 86,7°'de katlıdır. Bu, sayısal çevrim modelinin sırasıyla (aç, otur, yavaşlamada bırak, katlan) aynıdır;
  ikisi de ölçüm değildir ve biri öbürünü kalibre etmez.
- **Oynatma:** `Dinamik` yapılandırmasında sayısal modelin iki yörüngesi (yaysız ve örnek yaylı kanat çifti) bileşen
  dönüşümleriyle oynatılmıştır; her karede "sayısal model yörüngesinin CAD'de oynatılması; SolidWorks Motion çözümü
  değildir, ölçüm değildir" yazar. Mil açısı okunabilirlik için 0,02 ile ölçeklenmiştir ve bu da karede yazılıdır.
- **Yapılmayanlar:** STEP dışa aktarımları yeniden içe alınıp denetlenmedi; vida ön yükleri, göbek yuvası geçmesi ve
  motor arayüzü değerlendirilmedi; hiçbir parça basılmadı, tartılmadı ya da monte edilmedi.
