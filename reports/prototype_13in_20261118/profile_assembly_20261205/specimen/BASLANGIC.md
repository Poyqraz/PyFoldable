# Buradan başlayın: `SB-h231-p8-t20-c18-fwd55-r73-rf2-s13-q36` kısa mafsal numunesi (A1)

**Bu paket bir tasarım taslağıdır.** Hiçbir parça basılmadı, hiçbir donanım satın alınmadı, hiçbir ölçüm yapılmadı.
Paket sahibine özeldir (kanat, sahibin kaynak dosyasından türetilmiştir) ve kimseye gönderilmemiştir. Baskıya
başlama kararı sahibindir.

## Bu numune nedir

Seçilen tam rotor tasarımının (660,4 mm, mafsal 0,70 R'de, öne katlanan, Ø8 pivot) mafsalının, iki yanında kısa
kanat parçalarıyla kesilmiş hâlidir: bir **çatal** (iç kanat tarafı) ve bir **dil** (dış kanat tarafı). Mafsalın
kendisi (delikler, yarık, dil, yuva halkaları, stop kuyruğu ve duvarı) tam rotordakiyle **aynı katıdır**; fark,
numunenin baskı için kesilmiş kenar düzlüğü ile uçlarındaki kelepçe bloğu ve sekmedir. Bu yüzden:

- numunenin serbest katlanma açısı (CAD: 97,7°) **rotorunki değildir** (rotor 87°'ye kadar serbest);
- numune, mafsalın basılıp monte edilebildiğini ve tasarlandığı gibi oturup katlandığını sınar; kanadın, rotorun ya
  da dayanımın kanıtı değildir.

## Paketin içindekiler (`outputs/private/profile_assembly_20261205/specimen_A1/`)

| Klasör | İçerik |
|---|---|
| `step/` | iki basılı parça montaj çerçevesinde (açık konum), S5 pivotu düz silindirler olarak, basılı mastar pimler ve klips, açık montaj |
| `stl/` | iki basılı parça ve mastarlar (dosyaların kendi baskı konumunda) |
| `drawings/` | mafsalın planı ve pim ekseninden iki kesit; yuva, 2 mm kök, yığın ve en dar kesitler adlarıyla |
| `slicer/` | önerilen baskı konumlarıyla kaydedilmiş dilimleyici projeleri, ayarlar, takım yolu incelemesi, işlevsel yüzey önizlemeleri |
| `docs/` | bu belge, `OPERATOR_NOTU.md`, `OLCUM_FORMU.md` |
| `package.json`, `MANIFEST.json`, `reopen_check.json` | revizyon kimlikleri, ölçüler, her dosyanın SHA-256 özeti, yeniden açma denetimi |

## Sıra

1. `OPERATOR_NOTU.md`: hangi dosya, hangi konum, hangi ayar; referans dilimlemenin işlevsel yüzeylerde gösterdikleri.
2. Baskı (sahibin kararıyla). Dilimleyici, yazıcı, filament ve değiştirilen her ayar kaydedilir.
3. `OLCUM_FORMU.md`: **yüksüz** montaj ve ölçüm. Form boştur; "beklenen" sütunu CAD değeridir.
4. Tam rotorun montaj sırası ve parça listesi: kaydın `assembly/MONTAJ.md` dosyası.

## Yapılmaz

- Yük uygulanmaz, motor çalıştırılmaz, parça döndürülmez. Bu numune için yük adımı tanımlı değildir.
- CT1/CT4 numunelerinin yük adımları, sınır değerleri ve önceki kayıtlardaki devir sayıları bu numuneye taşınmaz.
- Basılı mastar pimler yalnız geçme gözlemi içindir; yük taşımazlar.
- Delikler ve boşluklar baskıdan önce "telafi" edilmez; ne basıldıysa o ölçülür.

## Bilinmesi gerekenler

- **Bu tasarımın kendi temas çözümü yoktur** (çözücü lisans sunucusu çalışmıyordu). Aynı mafsalın önceki
  revizyonundaki çekme değerlendirmesi çözülmemiş bir temas tepesidir: ne hasar tahmini ne de güvenlik payı verir.
- Donanım ölçüleri geçicidir. Kovan boyu, **ölçülen** mafsal kalınlığına göre seçilir.
- Pim deliklerinin tavanı önerilen baskı konumunda boşluk üstünde kapanır; delik çapı iki yönde ayrı ölçülür.
