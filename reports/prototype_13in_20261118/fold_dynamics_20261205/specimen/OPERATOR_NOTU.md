# Operatör notu: `SB-h231-p8-t20-c18-fwd55-r73-rf2-s13-env36-s14-fl8` (B3)

Bu not, basılacak şeyi adıyla söyler. Buradaki ayarlar bir **referans süreçtir**: proje dosyaları komut satırından
dilimlenmiş, yeniden açılmış ve takım yolları incelenmiştir, ama bu projelerle **hiçbir parça basılmamıştır**.
Operatörün kendi yazıcısı, nozülü, tablası ve filamenti bilinmiyor. Üç tür ifade ayrı tutulur: *CAD* (ağ),
*dilimleme* (G-kodu) ve *fiziksel* (burada **yok**). Sayılar kaydın `slicer_summary_B3.json` dosyasındandır; parça
boyutları ve alanlar sahibin özel paketindedir.

## Basılacak dosyalar (özel paket, `slicer_B3/`)

| Parça | Proje (`projects/`) | Konum | Referanstan farkı |
|---|---|---|---|
| Çatal | `B3_C0b0_catal_edge_u_pos.3mf` | katlanma tarafındaki kenar düzlüğü tablada (önceki numunelerdeki konum); katman ekseni +u | kenarlık (brim) yok |
| Dil | `B3_T1n_dil_edge_u_neg.3mf` | **firar kenarı tarafındaki kendi düzlüğü** tablada; katman ekseni −u | ağaç yerine **normal destek**, model katmanlarıyla eş yükseklikte, küçük sarkmalar atlanmadan; 3 mm dış kenarlık |
| Kenar mastarı | `B3_G0p_kenar_mastari_edge_u_neg.3mf` | kesik yüzü tablada | kenarlık yok, destek yok |

Parçalar verildiği gibi basılır; **döndürülmez, ölçeklenmez**. Dosya adları ve SHA-256 özetleri özel paketin
`manifest.json` dosyasındadır. Üç proje yeniden açıldığında 636 ayar anahtarının hiçbiri değişmez, geometri ve katmanlar
aynıdır.

## Yön ve nedeni

Çatal ve dil **kenarı üzerinde dik** durur: veter düşey, pim ekseni yatay. Katmanlar iki parçada da veter boyunca
yığılır (çatalda +u, dilde −u: aynı eksen, ters yön). Temas çözümlerinde kullanılan malzeme ekseni budur.

- **Dil artık kendi düzlüğünde durur.** Düzlük parça boyunun yaklaşık %70'i boyunca uzanır; ilk katmandaki model alanı
  düzlüğün %89'udur ve A1 numunesindekinin yaklaşık 21 katıdır. Hacim merkezinin izdüşümü ilk katman ayak izinin
  içindedir (CAD statiği): parça desteksiz de devrilmez. Bu düzenin ilk sürümünde düzlük dış parçanın süpürülmüş firar
  kenarına hiç değmiyordu ve parça yalnız çeki kulağının yan yüzünde duruyordu; dilimleme incelemesi bunu gösterdi ve
  geometri düzeltildi.
- **Destek yine gerekir, ama devrilmemek için değil, kuyruğun öbür yanı için.** Desteksiz dilimlemede dilimleyici
  "havada kalan bölge" uyarısı verir.
- **Ağaç destek kullanılmaz:** yeniden kurulan dilde ağaç destek pim deliğinin içine 31 mm yol koyuyor. Normal destekte
  pim deliğinde ve çeki kulağı deliğinde destek yolu 0 mm'dir.
- **Çatal** önceki konumundadır; kenarlık kapatılmıştır, çünkü dış kenarlık yanaklar arasındaki yarığın ağzına giriyordu
  (referans ayarda 83 mm). Kenarlıksız projede yarıkta kenarlık ve destek 0 mm'dir.

## İşlevsel yüzeyler (dilimleme bulgusu; basılmış parça yok)

Karşılanan gereksinimler (39 satırın 39'u): çalışan stop yanağı ve o taraftaki kök yarıçapı kendi katmanlarının
üstünde; bu iki yüzeye, pim deliğine ve çeki kulağı deliğine 0,6 mm'den yakın destek yolu yok; dilin iki yüzünün
%0,2'si destek üstünde; çatalda yuva halkaları, kılavuz yüzler, geri çekilmiş yüzler ve stop duvarı kendi katmanlarının
üstünde, halka yüzlerinde dikiş yok, yarıkta kenarlık ve destek yok; yarık genişliği dilimlemede kılavuz yüzler arasında
2,50, dışında 2,80 mm (basamak yan başına 0,150 mm).

Açık kalan noktalar (23 satırın 16'sı sınırını karşılamıyor; hepsi basılıp bakılacak şeylerdir):

1. **Kuyruğun öbür yanağı ve o taraftaki kök yarıçapı** destek ya da boşluk üstünde basılır (yanağın tamamı, kökün
   %82'si). Bu yanak stopa dayanmaz; ayarla giderilemedi, giderilmesi bir geometri değişikliğidir.
2. **Pim deliklerinin tavanı** boşluk üstünde kapanır: dilde 1,70 mm, çatalda 2,25 mm açıklık. Köprü ayarları buna
   ulaşmıyor (tavanı duvar halkaları kapatıyor). Damla delik ve rayba payı incelendi, **uygulanmadı**. Delik çapı iki
   yönde ayrı ölçülür (form B1–B3).
3. **Dilin yüzlerinin yanında destek** durur (yüzlere 0,6 mm'den yakın 217 ve 225 mm destek yolu) ve **−w yüzünün
   kenarında 43 mm kenarlık** vardır: düzlük artık bindirme yarıçapının içine uzanıyor. Söküm izi bu yüzlerin
   kenarında kalabilir; yüzler montajdan önce fotoğraflanır.
4. **Stop yüzünde basamak izi:** yüz tablaya 22° eğimlidir; 0,2 mm katmanla yüze dik 0,185 mm basamak. 0,12 mm katman
   0,111 mm'ye indirir ve dilin süresini yaklaşık 22 dakika artırır.
5. **Kılavuz yüz basamağının duvarı** (0,15 mm) üst yayda boşluk üstündedir (%11 ve %16); kılavuz yüzlerin yanında
   dikişler vardır (delik köşesinde).
6. **Çatal kenarlıksızdır;** tablada tutunup tutunmayacağı fiziksel bir sorudur. Kenarlık kulakları yalnız proje
   dosyasına nokta yazarak elde edilebildi (belgelenmemiş bir biçim); önerilen sette yoktur.

Paket bu hâliyle **yüksüz bir geçme ve ölçüm gözlemi için hazırdır** (dilimlemenin söyleyebildiği kadarıyla); bir yük
deneyi ya da baskı talimatı değildir. Üç tasarım kararı açıktır: delik işlemi (basıldığı gibi, damla, rayba payı),
çatalın tutunması (kenarlıksız, kulak, parça üzerinde sekme) ve kuyruğun öbür yanı.

## Referans süreç ayarları (geçici) ve gerçekte kullanılanlar

Tam liste özel paketin `settings/` klasöründedir. Tablo **operatör tarafından** doldurulur; sol sütun referans
değerdir, gözlem değildir.

| Ayar | Referans (geçici) | Gerçekte kullanılan |
|---|---|---|
| Yazıcı / nozül | Bambu Lab P1S, 0,4 mm | |
| Filament | Generic PLA | |
| Tabla tipi ve sıcaklığı | proje dosyasındaki değer komut satırının varsayılanıdır, **öneri değildir** | |
| Katman yüksekliği | 0,20 mm | |
| Duvar sayısı / dolgu | 3 / %100 (zikzak) | |
| Duvar üreteci | Arachne | |
| Destek | çatal: yalnız tabladan yükselen ağaç destek; dil: yalnız tabladan yükselen normal destek | |
| Kenarlık (brim) | çatal: yok; dil: 3 mm dış kenarlık; mastar: yok | |
| Delik ve dış ölçü telafisi / fil ayağı telafisi | 0 / 0 / 0,15 mm | |
| Soğutma, akış, basınç ilerletme, dikiş tercihi | profilin varsayılanı | |
| Diğer değiştirilen her ayar | — | |

Referans dilimlemenin kendi sayıları (yazıcıda ölçülmüş değil): çatal 59,3 dk ve 24,9 g; dil 36,5 dk ve 9,1 g; mastar
8,3 dk ve 0,3 g.

## Destek ve söküm

Baskıdan sonra kaydedilir: destek gerçekte nerede oluştu (referansla aynı mı); hangi yüzeyde iz kaldı ve iz bir
**işlevsel yüzeyde** mi (delik duvarı, yuva halkası, kılavuz yüz, dil yüzleri, çalışan stop yanağı ve duvarı, kuyruk
kökü); söküm için işlevsel bir aralığın içine alet sokmak gerekti mi. İşlevsel bir yüzeyde iz varsa parça
zımparalanmadan önce fotoğraflanır ve `OLCUM_FORMU.md` yüzey gözlemine yazılır.

## Montaj (numune)

Dil, **katlı konumdayken** çatalın yarığına açıklık boyunca sürülür; sonra kovan, baş tarafında pul ve vida, öbür
tarafta pul ve somun. Somun, pullar **kovanın uçlarına** dayanana kadar sıkılır; yanaklar sıkıştırılmaz. Ayrıntı ve
parça listesi: `BASLANGIC.md` ve kaydın `assembly/MONTAJ.md` dosyası. Ölçümler: `OLCUM_FORMU.md`.

## Yapılmaz

Yük uygulamak, motor çalıştırmak, parçayı döndürmek; deliği ya da boşlukları baskıdan önce telafi etmek; CT4'ün yük
adımlarını, önceki kayıtlardaki devir sayılarını ya da bu kayıttaki benzetim durumlarını bu numuneye taşımak.
