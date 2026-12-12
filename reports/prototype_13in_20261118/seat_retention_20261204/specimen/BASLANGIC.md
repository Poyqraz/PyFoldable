# Buradan başlayın: `SB-h231-p8-t20-c18-fwd55-r73-rf2-s13` kısa mafsal numunesi

**Durum: tasarım taslağı. Hazır bir baskı talimatı değildir.** İki nedeni var: (1) referans dilimlemede dilin stop yüzü ve alt kuyruk kökü destek üstünde çıkıyor, yarık ağzına kenarlık giriyor (`OPERATOR_NOTU.md`, "işlevsel yüzeylere değen dört şey"); (2) sayısal kayıtta belirleyici ölçüt (yanak deliği duvarındaki katmanlar arası çekme) ağ inceldikçe hâlâ artıyor. Paket incelenebilir ve boyut, montaj, eksenel boşluk ve katlanma ölçümleri için basılabilir; stop oturması gözlemleri bu kusur bilinerek okunur.

Bu klasör, ileri katlanan adayın (Ø8 pim, 2 mm kuyruk kökü yarıçapı, tam çevre pim yuvası) kısa mafsal numunesinin
tek bir revizyonuna ait dosyaları içerir. Numune kaynak kanattan türetilmiş gerçek kesiti taşır; bu yüzden klasör
özeldir ve depoya konmaz. Hiçbir şey basılmadı, satın alınmadı, ölçülmedi. Fiziksel nitelik: **yok**.

Değiştirilmemiş CT4 yeniden baskısı bundan ayrı bir iştir (süreç kontrolü): o, bu yeni geometriyi doğrulamaz; bu
numune de CT4'ün yük adımlarını ya da sonuçlarını devralmaz.

## 1. Ne basılır

| Tabla | Dosya (`slicer/`) | İçinde | Zorunlu mu |
|---|---|---|---|
| A | `SBs13_plateA_blade_parts.3mf` | çatal parçası + dil parçası, ikisi de katlanma tarafındaki kenar düzlüğü üzerinde dik | evet |
| B | `SBs13_plateB_gauges.3mf` | Ø7,70 / 7,80 / 7,90 mastar pimler (baş çentiği 0 / 1 / 2) ve iki klips | isteğe bağlı |

Aynı parçaların ağları `stl/` altında (baskı konumunda), montaj çerçevesindeki katıları `step/` altındadır. Bütün
dosyaların SHA-256 özetleri `MANIFEST.json` içindedir; baskıdan önce kullanılan proje dosyasının özeti oradaki ile
karşılaştırılır.

Tabla B'deki basılı pimler yalnız **geçme ve katlanma denemesi** içindir (metal donanım gelmeden önce numune elle
monte edilebilsin diye). Onlarla yük taşınmaz.

## 2. Hangi donanım

Geçici donanım **S5**; ölçüler anma değeridir, satın alınan parçada doğrulanacaktır:

| Parça | Ölçü | Not |
|---|---|---|
| Kovan | dış Ø8,0, iç Ø5,1, boy = ölçülen mafsal kalınlığı + 0,15…0,35 mm | boya kesilir; 6 mm ara parça + şim de olur |
| Pul, 2 adet | 5,3 × 12 × 1,0 | ISO 7089 M5 pulu Ø10'dur; Ø12 ölçüsü için bir standart ya da tedarikçi doğrulanmadı. Bulunamazsa Ø10 pul kullanılır: o da yuvaya tam oturur, taşıma halkası 0,9 mm kalır |
| Vida | M5, bombe başlı (ISO 7380-1), boy ≥ 14 | baş Ø9,5 × 2,75 |
| Somun | M5, ince somun + vida sabitleyici, ya da fiberli somun | |

Pullar kovanın iki ucuna dayanır ve vida ile sıkılır; yanaklar **sıkıştırılmaz**. Eksenel boşluğu kovan boyu belirler.
Aynı yuvalara, başı Ø12 olan tornalanmış bir pim ve segman da oturur (H12); o seçenekte segman ve kanalı ayrı bir
bağlantıdır ve değerlendirilmemiştir.

## 3. Sıra

1. `OPERATOR_NOTU.md`: yön, ayarlar, destek, baskıdan sonra kaydedilecekler.
2. Baskı (Tabla A; istenirse B).
3. `OLCUM_PROTOKOLU.md`: önce yüzey gözlemi ve boyutlar, sonra montaj, eksenel boşluk, stop oturması, katlanma.
4. Sonuçlar hiçbir değer düzeltilmeden, protokoldeki tablolarla geri gönderilir.

## 4. Yapılmayacaklar

- Statik yük deneyi (bu numune için tanımlı bir yük protokolü yoktur).
- Motor çalıştırma, dönme deneyi.
- Parçaların yönünü ya da ölçeğini değiştirmek; deliği baskıdan önce "telafi" etmek. Bir ayar değiştirilirse yazılır.

## 5. Klasörde ne var

| Yol | İçerik |
|---|---|
| `package.json` | revizyon kimlikleri, anma ölçüleri, katılar üzerinde ölçülen en küçük kesitler |
| `step/` | çatal ve dil (montaj çerçevesi, açık konum), donanım S5, mastar pimler, açık montaj |
| `stl/` | baskı konumunda çatal, dil, mastar pimler, klips |
| `drawings/` | mafsal planı, pim ekseninden iki kesit, eksenel dizilim şeması |
| `slicer/` | kaydedilmiş Bambu Studio projeleri, ayarlar, yeniden açma denetimi, takım yolu incelemesi, `PROCESS_REFERENCE_SBs13.md` |
| `docs/` | bu dosya, operatör notu, ölçüm protokolü |
| `MANIFEST.json`, `reopen_check.json` | her dosyanın özeti; STEP ve 3MF dosyalarının yeniden açılma denetimi |

## 6. Bu paketin göstermedikleri

Sayısal kayıt (`reports/prototype_13in_20261118/seat_retention_20261204/README.md`) keşif malzeme değerleriyle, tek
bir çalışma noktasında ve geçici donanımla yapılmış bir taramadır. Bu numune basılıp ölçülse bile dayanım, yorulma,
sürünme ya da izinli devir hakkında bir şey söylemez; yalnız tasarlanan geometrinin basılabildiğini, monte
edilebildiğini ve katlanabildiğini sınar.
