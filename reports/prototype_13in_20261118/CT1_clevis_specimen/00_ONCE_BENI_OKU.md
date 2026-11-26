# 13in-ref-CT1 çatal–dil kısa numunesi — önce beni okuyun

Bu paket, bağımsız mühendisin çatal–dil (clevis/tongue) mafsal fikrinden geliştirilen **CT1** revizyonunun
kısa deneme numunesidir. İç kanat ucunda iki yanak (çatal), dış kanat kökünde yanakların arasına giren dil vardır;
ikisi tek pim üzerinde döner. İki kanat aynı düzlemdedir: basamak yoktur.

Bambu Studio'da açılıp dilimlenmedi; geometri ve talimat paketidir. Dilimlemeyi operatör kendi P1S
yapılandırmasıyla yapar.

## İlk baskı: yalnız bu iki dosya

1. `3mf/01A_kucuk_parcalar.3mf`: üç pim (Ø3,70 / Ø3,80 / Ø3,90 mm; kafa kenarında 0 / 1 / 2 çentik) ve iki klips.
   **Destek yok, brim yok.**
2. `3mf/01B_catal_ve_dil.3mf`: çatal parçası (hücum kenarı yüzü tablada, **kenarı üzerinde**) ve dil parçası (düz).
   **Destek yok, 3 mm brim.**

İki dosya aynı işte, ayrı plakalarda basılabilir. Başka hiçbir dosya basılmaz. Tam boy kanat bu denemenin parçası
değildir.

## Sonra

Parçalar proje sahibine teslim edilir. Montaj `MONTAJ.md`, deneme `DENEME_PROTOKOLU.md` ile yapılır. Gözlemler
`deneme_kaydi.json` ve `BASKI_VE_DENEME_KAYDI.md` formuna yazılır.

## Seçilen düzen (kısaca)

- **Katlanma yönü:** ileri (uç hücum kenarına doğru). Model 106,0° serbest katlanma verir.
- **Pim ekseni** kanadın yerel veter düzlemine diktir (rotor miline göre 14,6° eğik).
  Böylece yanaklar ve dil ince, burulmuş kanadın düzleminde kalır.
- **Kalınlıklar:** dil 2,4 mm, iki yanak 1,6 mm, toplam
  6,1 mm. Kanat pimde 3,64 mm kalındır; mafsal
  iki yüzden de taşar.
- **Açık stop** mafsalın içindedir: dilin göbek tarafındaki kuyruğu, çatal kökündeki duvara dayanır.
- **Pim:** başlı PLA pim, dik ve kafası tablada basılır. Üst yanağın üstündeki kanala düz PLA klips takılır.
  Üç delik de Ø4,20 mm'dir.

## Bu deneme neyi göstermez

- Bu bir **elle denenen, basılı pimli kısa numunedir**. Gözlemleri yalnız bu kite aittir; bir tasarıma uygulanmaz.
- Metal pimli montajın boşluğu, sürtünmesi, dayanımı veya izin verilen devri için kanıt **değildir**.
- Onaylı motorlu çalışma zarfı **yoktur**. Motorla döndürmeyin.
- Buradaki kuvvetler deneme adımlarıdır; çalışma onayı değildir. Yorulma denemesi bu paketin dışındadır.
- Önceki F1S ve F1S-R1 kitlerinin gözlemleri bu kite aktarılmaz; bu kit daha önce basılmadı.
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

Paket kimliği `c94aa763f6f1` (referans kanat a63583a90205).
