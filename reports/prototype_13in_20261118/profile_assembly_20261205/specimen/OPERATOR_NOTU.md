# Operatör notu: `SB-h231-p8-t20-c18-fwd55-r73-rf2-s13-q36` (A1)

Bu not, basılacak şeyi adıyla söyler. Buradaki ayarlar bir **referans süreçtir**: proje dosyaları komut satırından
dilimlenmiş, yeniden açılmış ve takım yolları incelenmiştir, ama bu projelerle **hiçbir parça basılmamıştır**.
Operatörün kendi yazıcısı, nozülü, tablası ve filamenti bilinmiyor. Aşağıda üç tür ifade ayrı tutulur: *CAD* (ağ),
*dilimleme* (G-kodu) ve *fiziksel* (burada **yok**).

## Basılacak dosyalar

| Parça | Proje (`slicer/projects/`) | Konumlandırılmış STL (`slicer/poses/`) | Konum |
|---|---|---|---|
| Çatal | `A1_C0b0_catal_edge_u_pos.3mf` | `catal_edge_u_pos.stl` | katlanma tarafındaki kenar düzlüğü tablada (önceki numunelerdeki konum) |
| Dil | `A1_T1ba_dil_edge_u_neg.3mf` | `dil_edge_u_neg.stl` | **öbür kenarı** üzerinde: önceki konuma göre açıklık ekseni çevresinde 180° çevrilmiş |
| Mastarlar (isteğe bağlı) | — (`stl/gauge_*.stl`) | — | pimler dik, başı tablada; klips yatık. Yalnız geçme gözlemi içindir |

Parçalar verildiği gibi basılır; **döndürülmez, ölçeklenmez**. Dosya adları ve SHA-256 özetleri `MANIFEST.json` ve
`slicer/manifest.json` içindedir. `stl/` klasöründeki `…_print_pose.stl` dosyaları numunenin kendi kaydındaki
(eski) konumdur; dil için **önerilen konum o değildir**.

## Yön ve nedeni

İki parça da **kenarı üzerinde dik** durur: veter düşey, pim ekseni yatay. Katmanlar iki parçada da veter boyunca
yığılır (katman ekseni çatalda +u, dilde −u: aynı eksen, ters yön). Bu, önceki revizyonun temas çözümlerinde
kullanılan malzeme eksenidir.

- **Çatal** önceki konumunda kalır; tek değişiklik kenarlığın (brim) kapatılmasıdır. Eski "dış kenarlık" ayarında
  kenarlık yanaklar arasındaki yarığın ağzına 55 mm giriyordu; kenarlıksız projede bu 0 mm'dir.
- **Dil** çevrilmiştir, çünkü önceki konumda stopa dayanan (çalışan) kuyruk yanağı ve o taraftaki 2 mm kök
  yarıçapı tablaya bakıyor, destek ya da boşluk üstünde basılıyordu (çalışan yanak bandının tamamı, kökün %84'ü).
  Çevrilmiş konumda çalışan yanağın %99'u ve o taraftaki kökün tamamı kendi katmanlarının üstündedir.
- **Dili düz yatırmak** (pim ekseni düşey) denendi ve **önerilmedi**: stop yanakları, kökler ve delik düşey duvar
  olur, ama kanat parçası dilin iki yüzünden de taştığı için hiçbir yüz tablaya oturmaz; yarıkta kayan bir yüzün
  tamamı destek arayüzünün üstünde basılır ve katmanlar arası yön pim eksenine geçer (mevcut temas çözümleri o
  eksen için yeniden okunamaz).

## Bu seçimin bedeli ve açık kalanlar (dilimleme bulgusu; basılmış parça yok)

1. **Dil tablaya neredeyse hiç oturmaz.** Çevrilmiş konumda ilk katmandaki model alanı 4,9 mm²'dir (önceki konumda
   50,2 mm²); parça ağaç desteğin (732 mm²) ve dilimleyicinin kendiliğinden koyduğu geniş kenarlığın üstünde durur.
   **Tablada kalıp kalmayacağı fiziksel bir sorudur; bilinmiyor.** Destek kapatılırsa dilimleyici "havada kalan
   bölge" uyarısı verir: destek bu konumda zorunludur.
2. **Kuyruğun öbür yanağı ve o taraftaki kök** artık destek ya da boşluk üstündedir (o kökün %79'u). Bu yanak
   stopa dayanmaz; yine de kök yarıçapının durumu ölçüm formunun yüzey gözlemine yazılır.
3. **Pim deliklerinin tavanı** üç delikte de boşluk üstünde kapanır: çatalda 2,25 mm, dilde 1,15 mm açıklık.
   Delik içine destek koymadan bunu kapatan bir ayar bulunmadı; damla (teardrop) delik bir geometri değişikliğidir
   ve uygulanmadı. Delik çapı iki yönde ayrı ölçülür (form B1–B3).
4. **Dikişler** deliklerde, deliğin parça yüzüyle birleştiği köşede kalır; çatal deliklerinde dış (+v) yarıda,
   dil deliğinde iç (−v) yarıda.
5. **Çatal kenarlıksızdır**; ilk katmanının (425 mm²) tablada tutunup tutunmayacağı fiziksel bir sorudur.
6. **Stop yüzlerinde basamak izi:** kenar konumlarında iki stop yüzü tabla düzlemine 22° eğimlidir; 0,2 mm katmanla
   basamaklı çıkar. Bunu yalnız düz konum giderir.
7. Yuva halkaları, cebin yarıçaplı kenarı, 45° etek, yanakların iç yüzleri ve stop duvarı kendi katmanlarının
   üstündedir; halka yüzlerinde dikiş yoktur; deliklerde ve yanaklar arasında destek yoktur.

Bu yüzden paket bir **tasarım taslağıdır, hazır bir baskı talimatı değildir**. Dilin tablada durması denenmeden
bilinemez; durmuyorsa seçenekler (düz konum, elle yerleştirilmiş kenarlık kulakları, sal) ayrıca incelenmelidir.

## Referans süreç ayarları (geçici) ve gerçekte kullanılanlar

Tam liste `slicer/settings/` altındadır. Aşağıdaki tablo **operatör tarafından** doldurulur; sol sütun referans
değerdir, gözlem değildir.

| Ayar | Referans (geçici) | Gerçekte kullanılan |
|---|---|---|
| Yazıcı / nozül | Bambu Lab P1S, 0,4 mm | |
| Filament | Generic PLA | |
| Tabla tipi | proje dosyasında "Cool Plate" yazar: komut satırının varsayılanıdır, **öneri değildir** | |
| Katman yüksekliği | 0,20 mm | |
| Duvar sayısı / dolgu | 3 / %100 (zikzak) | |
| Duvar üreteci | Arachne | |
| Destek | yalnız tabladan yükselen ağaç destek | |
| Kenarlık (brim) | çatal: yok; dil: dilimleyicinin otomatik kenarlığı (3 mm) | |
| Delik ve dış ölçü telafisi | 0 / 0 | |
| Diğer değiştirilen her ayar | — | |

Referans dilimlemenin kendi sayıları (yazıcıda ölçülmüş değil): çatal 59,7 dk, 25,4 g; dil 44,1 dk, 10,5 g.

## Destek ve söküm

Desteğin model yüzeyine değdiği yerler `slicer/POSE_COMPARISON.md` içinde yüzey adıyla listelenmiştir; işlevsel
yüzey önizlemeleri `slicer/figures/` altındadır (G-kodundan çizilmiştir; dilimleyici ekran görüntüsü değildir).
Baskıdan sonra kaydedilir:

- destek gerçekte nerede oluştu (referans listeyle aynı mı); dil tablada kaldı mı, yerinden oynadı mı;
- hangi yüzeyde iz kaldı; iz bir **işlevsel yüzeyde** mi (delik duvarı, yuva halkası, yanak iç yüzü, dil yüzleri,
  stop yanağı ve duvarı, kuyruk kökü);
- söküm için işlevsel bir aralığın içine alet sokmak gerekti mi.

İşlevsel bir yüzeyde iz varsa parça zımparalanmadan önce fotoğraflanır ve `OLCUM_FORMU.md` yüzey gözlemine yazılır.

## Montaj (numune)

Dil, **katlı konumdayken** çatalın yarığına açıklık boyunca sürülür (açık konumda düz itişte stop kuyruğu kendi
duvarına biner); sonra kovan, baş tarafında pul ve vida, öbür tarafta pul ve somun. Somun, pullar **kovanın
uçlarına** dayanana kadar sıkılır; yanaklar sıkıştırılmaz. Ayrıntı ve parça listesi: kaydın `assembly/MONTAJ.md`
dosyası. Ölçümler: `OLCUM_FORMU.md`.

## Yapılmaz

Yük uygulamak, motor çalıştırmak, parçayı döndürmek; deliği ya da boşlukları baskıdan önce telafi etmek; CT4'ün
yük adımlarını ya da önceki kayıtlardaki devir sayılarını bu numuneye taşımak.
