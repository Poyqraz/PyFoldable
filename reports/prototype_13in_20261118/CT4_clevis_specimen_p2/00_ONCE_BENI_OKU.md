# 13in-ref-CT4 çatal–dil kısa numunesi — önce beni okuyun

Bu paket, bağımsız mühendisin çatal–dil (clevis/tongue) mafsal fikrinden geliştirilen **CT4** revizyonunun
kısa deneme numunesidir. İç kanat ucunda iki yanak (çatal), dış kanat kökünde yanakların arasına giren dil vardır;
ikisi tek pim üzerinde döner. İki kanat aynı düzlemdedir: basamak yoktur.

Bambu Studio'da açılıp dilimlenmedi; geometri ve talimat paketidir. Dilimlemeyi operatör kendi P1S
yapılandırmasıyla yapar.

## Geometri değişmedi

Bu paket, daha önce yayımlanan `CT4_clevis_specimen` paketinin (kimlik `b18c479d89c6`) **aynı
parçalarının** güncellenmiş deneme protokolüdür (protokol sürümü 2). Basılacak dosyaların
tümü (13 dosya: `3mf/`, `stl/`, `step/`) o paketteki dosyalarla **bayt bayt
aynıdır**. Önceki paketten dilimleme hazırlığı yapıldıysa veya parçalar basıldıysa yeniden basmak gerekmez; yalnız
deneme bu paketin protokolü ve formuyla yapılır. Değişenler: yük adımları, bağlama ve yerçekimi yönü, kayıt alanları
ve modelin her adım için kullanılan pime göre verdiği değerler. Kayıt bu paketin kimliğiyle tutulur.

## İlk baskı: yalnız bu iki dosya

1. `3mf/01A_kucuk_parcalar.3mf`: üç pim (Ø4,70 / Ø4,80 / Ø4,90 mm; kafa kenarında 0 / 1 / 2 çentik) ve iki klips.
   **Destek yok, brim yok.**
2. `3mf/01B_catal_ve_dil.3mf`: çatal parçası (hücum kenarı yüzü tablada, **kenarı üzerinde**) ve dil parçası (o da kenarı üzerinde).
   **Destek yok, 3 mm brim.**

İki dosya aynı işte, ayrı plakalarda basılabilir. Başka hiçbir dosya basılmaz. Tam boy kanat bu denemenin parçası
değildir.

## Sonra

Parçalar proje sahibine teslim edilir. Montaj `MONTAJ.md`, deneme `DENEME_PROTOKOLU.md` ile yapılır. Gözlemler
`deneme_kaydi.json` ve `BASKI_VE_DENEME_KAYDI.md` formuna yazılır. Her yük denemesi, kullanılan pimle birlikte ayrı bir
satır olarak kaydedilir.

## Seçilen düzen (kısaca)

- **Katlanma yönü:** ileri (uç hücum kenarına doğru). Bu kısa numunenin modeli 99,8° serbest katlanma verir;
  tam rotorun sınırı ayrı hesaplanır ve farklıdır.
- **Pim ekseni** kanadın yerel veter düzlemine diktir (rotor miline göre 14,6° eğik).
  Böylece yanaklar ve dil ince, burulmuş kanadın düzleminde kalır.
- **Kalınlıklar:** dil 2,4 mm, pimde iki yanak 1,80 mm, toplam
  6,5 mm.
- **Yüzey:** Kanat kesiti mafsal çevresinde **yumuşakça kalınlaştırılmıştır** (pimde 6,5 mm; referans kesit 3,39 mm; açıklık boyunca 66 mm'lik bölge). Yanaklar ve kök bu kesitin içinden çıkar: dışarı taşan plaka veya kök bloğu yoktur. Bu, değiştirilmemiş kanat profili değildir (her yüzde en çok 1,8 mm sapma, kalınlık oranı en çok %25).
- **Açık stop** mafsalın içindedir: dilin göbek tarafındaki kuyruğu, çatal kökündeki duvara dayanır.
- **Pim:** başlı PLA pim, dik ve kafası tablada basılır. Üst yanağın üstündeki kanala düz PLA klips takılır.
  Üç delik de Ø5,20 mm'dir.

## Bu deneme neyi göstermez

- Bu bir **elle denenen, basılı pimli kısa numunedir**. Gözlemleri yalnız bu kite aittir; bir tasarıma uygulanmaz.
- Metal pimli montajın boşluğu, sürtünmesi, dayanımı veya izin verilen devri için kanıt **değildir**.
- Onaylı motorlu çalışma zarfı **yoktur**. Motorla döndürmeyin.
- Buradaki kuvvetler deneme adımlarıdır; çalışma onayı değildir. Yorulma denemesi bu paketin dışındadır.
- Önceki F1S ve F1S-R1 kitlerinin gözlemleri bu kite aktarılmaz; bu parçalar için bildirilmiş bir baskı veya gözlem yoktur.
- Fiziksel yeterlilik: yok.

## Dosyalar

| Dosya | İçerik |
|---|---|
| `BASKI_REHBERI.md` | birim, ölçek, yön, beklenen boyutlar, önerilen ayarlar, önizleme kontrolleri |
| `MONTAJ.md` | parça listesi, pim seçimi, montaj ve söküm |
| `DENEME_PROTOKOLU.md` | dört soru, yük adımları, ölçüm yöntemi, kabul ve ret ölçütleri |
| `BASKI_VE_DENEME_KAYDI.md` | kullanılan ayarlar ve gözlem formu |
| `deneme_kaydi.json` | deneme kaydı şablonu |
| `gorseller/` | montajlı görünüş, patlatılmış montaj, kesit ve katlanma konumları, iki plakanın CAD önizlemesi |
| `3mf/`, `stl/` | baskı yönünde geometri (mm, %100 ölçek); `step/`: montaj konumunda CAD |
| `predictions.json`, `spec.json`, `SHA256SUMS` | model değerleri, tasarım kaydı, dosya özetleri |

Paket kimliği `61a0ec8c12e5` (referans kanat a63583a90205).
