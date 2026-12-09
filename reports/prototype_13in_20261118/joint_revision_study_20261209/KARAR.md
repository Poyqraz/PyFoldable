# Karar özeti: mafsalın bir sonraki revizyonu için inceleme (2026-12-09)

Ayrıntı, tablolar ve kaynaklar: [`README.md`](README.md). Bu bir **incelemedir**: hiçbir mafsal yeniden tasarlanmadı,
basılmadı, satın alınmadı, ölçülmedi (`physical_qualification` false). S95R ve çıkarılmış bütün kitler kimliğini korur.

## 1. Pivot: önerilen T4C

- **Ne:** burç, aynı dış çapta (8 mm) içten dişli bir ara parça olur; her yüzde bir pul (12 x 1,0) ve kendi kısa, çok alçak
  başlı vidası (M4, baş 8 x 0,9). Somun yok. Basılı parçalar, delikler, oturma yüzeyleri ve pullar S95R'ninkidir.
- **Kazanç:** pul ve başın yüzeyden taşan yüksekliği emme yüzünde 2,5 mm'den, basınç yüzünde 3,7 mm'den her iki yüzde
  1,9 mm'ye iner (uzak yüzde her yığında buna eksenel boşluk eklenir). Yanağın pimi taşıdığı boy (1,8 mm) değişmez.
- **Tam gömülü pivot bulunamadı.** Katalog parçalarıyla gömmek ya yanağın taşıma boyunu (pul yuvası) ya da kesit
  kalınlığını ister; yapıştırılan tapalı "kör delikli pim" tutmayı yapıştırıcıya bırakır ve yanakları açılmaya karşı
  sınırlayan pulları kaldırır. Daha küçük pim, zaten keşif sınırındaki dil deliğinde yatak basıncını 8/5 oranında artırır.
- **Açık riskler:** akış çözümü yok; iki kısa diş (0,64 ile 0,75 d) var, katlanma hareketi pullardan birini vidasının
  gevşeme yönünde sürter ve bir vidayı sıkmak ara parçayı diğerine karşı döndürebilir; 6 mm'lik ara parça mafsaldan kısa
  olduğu için ayar pulları zorunludur; diş toleransları okunmadı. Parçalar yalnız kaynaklarında okundu, satın alınmadı.

## 2. Yuva: önerilen tek kol, katmanı yaklaşık 3 derece yatırmak (firar tarafı emme yüzüne doğru)

- **Bulgu:** üç katman (yanak, boşluk, dil, boşluk, yanak) 4,1 mm ister; firar tarafındaki dış çeyrekte kesit bu kalınlığa
  alanın yalnız %36'sında ulaşır. Yani sınırı koyan yerleşim değil kalınlıktır. Yığının emme yüzünde bittiği yerde yüzey,
  en ince yanak artı boşluk kadar (0,65 mm) dilin yüzüne iner; bu basamak hiçbir yerleşimle kalkmaz.
- **Denenen kollar** (analitik; üreteç kesitleri üzerinde, katı ve akış yok): katmanı basınç yüzüne kaydırmak, o yöne
  yatırmak, konik katman, daha ince dil, kenara doğru incelen dil, daha küçük bindirme yarıçapı (serbest katlanmayı 84°'den
  59°'ye düşürür), kalınlaştırmayı firar kenarına doğru uzatmak. Hiçbiri emme yüzünü kapatmıyor; çoğu bir yüzü diğerine
  karşı satıyor ya da dayanımdan alıyor.
- **Öneri görevdeki ilk tahminin tersi yönde:** firar tarafında üç katman zaten sığmadığı için katman kesitin kalın olduğu
  ön tarafa uydurulur. Ön şerit yanağını geri kazanır (%84 → %92), basınç yüzü firar kenarına kadar yanakla kapanır
  (%68 → %100), emme yüzündeki girinti hacmi dörtte bir azalır. Kesit kalınlığı, yanak boyu ve dil kalınlığı değişmez.
  **Karşılığında verilen:** firar tarafında emme yüzündeki sabit yanak azalır (dış çeyrekte %42 → %32); orada yüzey dilin
  kendi yüzü olur. 3° bir başlangıç değeridir (alan 4° ile sınırlı olacak); değeri akış durumları seçer.
- **Tek fizibilite denemesi** (özel betik, alan değil): çerçevesi -3° yatırılmış S95R kısa mafsalı değişmemiş üreteçte
  kuruluyor; 5°'lik adımlarla 95°'ye kadar serbest, açık stop kuyrukta kavrıyor. Katlı stoptaki temas yeri bulunmadı.
- **Açık riskler:** bu geometrik bir vekil ölçüttür, arkasında akış çözümü yoktur; var olan tek akış denemesi basınç
  yüzünün kaldırma kaybında belirleyici olmadığını söylüyor. Katlanma düzlemi 3° yatar (katlı uç, dış kanat boyunun
  yaklaşık %5'i kadar basınç yüzüne kayar), stoplar yeniden üretilir, temas çözümleri taşınmaz. Pim de katmanla yatar:
  14 mm'lik oturma yüzeyi boyunca kabuk yaklaşık 0,7 mm eğik kalır; bu, pivotu alçaltma hedefine karşı çalışır.

## 3. Taşınan iki dayanım maddesi

Dil deliğindeki temas tepesi ve eksik ağ yakınsaması burada çözülmedi. Önerilen hiçbir değişiklik deliğin çapına ya da
dilin kalınlığına dokunmaz; bu bir eleme ölçütüydü. Bir sonraki artımın ilk işi S95R üzerinde üç ağ düzeyidir.

## 4. Bir sonraki artım (README bölüm 4)

1. S95R'de yakınsama (delik ve ısırık kökü, üç düzey), sonra `hole_relief_mm`.
2. T4C ile oynaklı katlanma, açıklık taraması ve bir akış durumu; parça alımı mal sahibinin kararı.
3. `slot_lean_deg` alanı (önce test, varsayılan kapalı), anahtar S95L ve onu okunur kılan iki akış ayrıştırma durumu.
4. S95L tutulursa kendi temas çözümü.

Hiçbir donanım satın alınmadı, baskı başlatılmadı, operatöre bir şey gönderilmedi.
