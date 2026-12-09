# Montaj paketi: `SB-h231-p8-t20-c18-fwd55-r73-rf2-s13-q36` (A1), iki kanatlı tam rotor

**Durum: tasarım modeli.** Hiçbir parça basılmadı, hiçbir donanım satın alınmadı ya da ölçülmedi. Aşağıdaki sıra CAD
üzerinde denetlenmiştir (hangi adımın nasıl denetlendiği yanında yazılıdır); fiziksel bir montaj gözlemi değildir.
Ölçüler mm, kütleler tasarım kütle modelindendir (PLA 1,24 g/cm³, tam dolu; çelik 7,85 g/cm³).

## Parça listesi (bir rotor)

| No | Parça | Adet | Ölçü / tanım | Kaynak ve durum | Kütle (adet başına) |
|---|---|---|---|---|---|
| 1 | Göbek (`gobek`) | 1 | Ø60 × 24, **yer tutucu** | basılı; motor mili ve bağlantı arayüzü tanımlı değil | 83,6 g |
| 2 | İç kanat, çatallı (`ic_kanat`) | 2 | göbekten mafsala; çatal: iki yanak 1,8, yarık 2,5, delik Ø8,2, Ø13 yuva halkası | basılı; üretici modelden STEP | 59,7 g |
| 3 | Dış kanat, dilli (`dis_kanat`) | 2 | mafsaldan uca; dil 2,0, delik Ø8,2, stop kuyruğu, 2 mm kök yarıçapı | basılı; üretici modelden STEP | 10,1 g |
| 4 | Kovan (`burc_S5`) | 2 | Ø8,0 dış / Ø5,1 iç, boy = **ölçülen** mafsal kalınlığı + 0,15 (en çok 0,35); anma 6,25 | çelik; geçici ölçü, satın alınmadı; boyu kesilerek ya da seçilerek ayarlanır | 1,46 g |
| 5 | Pul (`pul_5p3x12x1`) | 4 | Ø12 dış / Ø5,3 iç / 1,0 kalın | **kaynağı doğrulanmadı** (aşağıda seçenekler) | 0,71 g |
| 6 | Vida (`civata_M5_bombe`) | 2 | M5 × 12, bombe başlı, altıgen yuvalı (ISO 7380-1); baş Ø9,5 × 2,75 | geçici; baş ölçüsü satıcı sayfalarından, standart tablosu okunmadı | modelde 3,4 g (düz silindir; gerçek daha hafif) |
| 7 | Somun (`somun_M5_ince`) | 2 | M5 ince somun (ISO 4035), anahtar ağzı 8, yükseklik 2,7; diş kilitleyici ile | geçici; ölçüler bellekten, doğrulanmadı | 0,76 g |

Rotor toplamı (SolidWorks, 15 bileşen): **237,5 g**; ağırlık merkezi rotor ekseninde, z = 4,88 mm. Her kanat
yarısı (iç + dış + donanım) 77,0 g; iki yarı aynı parçaların 180° döndürülmüş kopyasıdır, bu yüzden modeldeki
dengesizlik sıfırdır. Gerçek dengesizlik baskı ve donanım saçılmasıdır: iki yarı **tartılarak** eşleştirilmelidir.

### Pul seçenekleri

| Pul | Durum | Bu mafsalda |
|---|---|---|
| 5,3 × 12 × 1,0 | modelin referansı; bu ölçü için standart ya da katalog kaynağı **bulunamadı**: satın alınabildiği doğrulanmadı | çizildiği gibi sığar: yuva halkasında her yanda 0,5 mm pay, vidada 0,15 mm kaçıklıkla 0,35 mm |
| 5,3 × 10 × 1,0 (DIN 125 A / ISO 7089, M5) | standart ölçü, bellekten; sayfası okunmadı | halkaya tam oturur, ama delikten yalnız 0,90 mm dışarı uzanır (12 mm pulda 1,90 mm): tutma halkası dar |
| 6,4 × 12 × 1,6 (Bossard BN 715, DIN 125 A, **M6** için) | ölçüler 2026-12-05'te Bossard sayfasından okundu (çelik 140 HV, çinko kaplı; sayfada tolerans yok) | **koşullu aday.** M5 vidada 0,70 mm kaçık durabilir: o durumda kenarı düz halkadan 0,20 mm taşıp cebin eğimine biner, kovan ucuna tek yanda 0,10 mm basar, ince somunun altında tek yanda 0,10 mm kalır. Sıkarken ±0,50 mm içinde ortalanmalı; somun altına daha geniş somun ya da ikinci küçük pul gerekir. Vida 14 mm (her yerde stok boyu değil) ya da 16 mm (somundan 3,9 mm taşar) olur. Baş tarafı yüzeyden 4,35 mm, somun tarafı 6,3 mm yükselir (1,0 mm pulda 3,75 ve 4,9 mm) |

## Montaj sırası (bir kanat için; öbür kanat aynıdır)

1. **Parçaları denetleyin.** Üç delikten Ø8 kovan elle geçmeli; yuva halkaları ve yarık çapaksız olmalı. Mafsal
   kalınlığını yuva halkası üzerinde ölçün ve kovan boyunu buna göre seçin (ölçülen kalınlık + 0,15…0,35 mm).
   *Denetim: yok; ölçüm formunun B ve D bölümleri bunun içindir.*
2. **Dış kanadı katlı konumda yerine sürün.** Dili, dış kanat **katlanmış** durumdayken (yaklaşık 87°) açıklık
   boyunca çatalın yarığına sokun; delikler hizalanınca durun. *Denetim: katı modelde, pim takılı değilken, katlı
   konumda açıklık boyunca 0,25…45 mm arasındaki on dokuz adımın hiçbirinde örtüşme yok. Açık konumda düz çekiş/itişte
   0,25…2,5 mm adımlarında stop kuyruğu kendi duvarına biner (1,5 mm³'e kadar örtüşme), 3 mm'den sonra yol açıktır; bu
   yüzden takma ve sökme açık konumda yapılmaz. Oynamasız, anma ölçülü katılarla denetlenmiştir.*
3. **Kovanı takın.** Kovanı baş tarafından (−w yüzü) üç delikten geçirin; iki ucu yuva halkalarından eşit taşmalı.
4. **Baş tarafı:** vidaya bir pul geçirin, vidayı kovanın içinden sürün. Pul, baş tarafındaki yuva halkasına oturur.
5. **Somun tarafı:** öbür pulu ve somunu takın. Somunu, pullar **kovanın iki ucuna** dayanana kadar sıkın. Pullar
   yanakları sıkmaz; eksenel boşluğu kovanın boyu belirler. Diş kilitleyici kullanın. *Denetim: SolidWorks kesitinde
   yığın sırası baş | pul | kovan | pul | somun; vida somundan 1,05 mm taşar (M5 × 12).*
6. **Kanadı açın ve stopa dayayın.** Dış kanat elle açık konuma getirilir; stop kuyruğu duvarına oturur.
   *Denetim: 0…87° arası katlanma katı modelde 1°'lik adımlarla serbest; ilk temas 88°'de.*
7. **Erişim.** Vida başına 3 mm altıgen anahtar pim ekseni boyunca, somuna 8 mm açık ağız anahtar yandan girer.
   *Denetim: pim ekseni boyunca 30 mm'lik erişim silindirleri önceki revizyonda açık ve katlı konumda serbest
   bulundu; yuva ve pim yeri bu tasarımda aynıdır. Bu tasarım için ayrıca yinelenmedi.*
8. **İki yarıyı tartın** ve farkı kaydedin.

## Söküm sırası

1. Kanadı **katlı** konuma getirin. 2. Somunu ve somun tarafı pulunu çıkarın. 3. Vidayı baş pulu ile birlikte
çekin. 4. Kovanı itin (sıkıysa ahşap bir çubukla; çekiçlemeyin). 5. Dış kanadı katlı konumda açıklık boyunca dışarı
çekin.

## SolidWorks dosyaları (özel paket)

`rotor.SLDASM`, yapılandırmalar: `Acik` (0°), `Katli` (iki dış kanat 87°), `Tek_katli` (yalnız 1. kanat 87°),
`Serbest` (açı bağlantıları kapalı: kanat elle sürüklenir), `Patlatilmis` (`ExplView1` üzerinde "Patlat").
`ic_kanat`, `dis_kanat` ve `gobek` **STEP'ten içe aktarılmış gövdelerdir; unsur geçmişleri yoktur** (her parçanın
`Kaynak` özelliğinde yazılıdır). Parametrik kaynak depodaki üreticidir (`pyfoldable/prototype/clevis.py` ve bu kaydın
`tools/alt.py` dosyası); geometri değişikliği orada yapılır ve STEP yeniden üretilir. Donanım parçaları SolidWorks'te
unsurlarla kurulmuştur. İçe aktarılan parçaların kütlesi "kütleyi geçersiz kıl" değeriyle girilmiştir (hacim ×
1,24 g/cm³); bu parçaların geometrisi SolidWorks'te değiştirilirse kütle kendiliğinden güncellenmez.

## Modelin söylediği ve söylemediği

- **Girişim (SolidWorks, çakışık yüzler sayılmadan):** göbek ile her iç kanat arasında 22,4 mm³. Bu, yer tutucu
  göbeğin tasarımında vardır: kanat kökü göbeğin 1,5 mm içine girer; gerçek göbek–kanat bağlantısı tasarlanmamıştır.
  Katlı konumda dış kanat ile iç kanat arasında kanat başına 0,005 mm³ (katlanmanın denetlenen ucu: temas eşiğinin
  altında bir dokunma). Donanım hiçbir yapılandırmada hiçbir parçayla girişmez.
- **Zarf (SolidWorks uç noktaları):** açık, iki kanat katlı ve tek kanat katlı zarf ölçüleri özel mühendislik
  paketindedir (2026-12-08'den beri): katlı boy, mafsalın duvar yarıçapı üzerinden kaynak kanadın kordunu geri verir.
  Açık rotorun boyu rotor çapıdır (660,4 mm).
- **İki kanat ve farklı katlanma sıraları:** bir dış kanadın pim çevresinde süpürdüğü bölge (boşluklar dahil) öbür
  kanada, göbeğe ve öbür kanadın donanımına ulaşmaz; bu yüzden kanatların hangi sırayla ve hangi açıda katlandığı
  birbirini etkilemez. Bu bir erişim hesabıdır, iki kanadın birlikte tarandığı bir katı tarama değildir.
- **Yapılmayanlar:** boşluklu (oynamalı) katlanma bu tasarım için yinelenmedi (önceki revizyonun kaydı geçerli
  sayılmadı, aktarılmadı); hareket dizisi yalnız kinematiktir (temas ve dinamik yok); vida başı ve somun
  basitleştirilmiş silindir ve altıgendir.
