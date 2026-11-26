# 13in-F1S-R1 basılı pim gösterici — montaj

## Parçalar

| Parça | Adet | Not |
|---|---|---|
| Proksimal kısa parça | 1 | lug 5,16 mm, mengene bloğu yok |
| Distal kısa parça | 1 | lug 5,38 mm, yük dili yok; ters basıldı, montajda çevrilir |
| Pim Ø3,80 / Ø3,90 / Ø4,00 | 1 / 1 / 1 | kafa kenarında 1 / 2 / 3 çentik; boy 15,59 mm |
| Klips | 3 | biri kullanılır, ikisi yedek |
| Delik kuponu | 1 | delikler Ø4,0–4,4 mm; pim/delik hatasını ayırmak için |

Mafsal deliği CAD'de Ø4,20 mm (metal tasarımın deliği). CAD çap boşluğu: Ø3,80 →
0,40, Ø3,90 → 0,30, Ø4,00 → 0,20 mm. Basılı deliğin ve pimin gerçek çapı bundan
farklı olabilir.

## Pim seçimi (delik değişmez)

1. Üç pimin taşıma bölgesindeki çapını kumpasla iki dik yönde ölçün.
2. Her pimi kupon deliklerine ve iki mafsal deliğine elle itin: `girmez` / `sıkı` / `akıcı` / `boşluklu`.
3. **İki mafsal deliğinde de `akıcı` olan en büyük pimi kullanın.** Hiçbiri akıcı değilse (hepsi sıkı/girmez)
   delikleri delmeyin veya büyütmeyin: sonucu kaydedin; en küçük pimle `sıkı` olarak deneyin ya da durun. Hepsi
   boşluklu ise Ø4,00'ü kullanın ve kaydedin.

Bu seçim yalnız gösterici içindir; metal pimin delik boşluğu bu sonuca göre seçilmez.

## Montaj (alttan üste)

1. Destek ve brim kalıntısını temizleyin; deliklere, lug yüzlerine, stop burnu ve pedine zımpara yok.
2. Distal parçayı çevirin: pul yüzü yukarı. Proksimalin lug'ı altta, distalinki üstte; delikleri hizalayın.
3. Pimi **alttan**, kafası proksimalin pul yüzüne dayanacak şekilde itin. Kanal distal lug'ın üstünde açıkta kalır.
4. Klipsi ağzı önde, tutma dili size dönük olarak pimin kanalına **yandan** itin; hafif bir tıkla oturur.
5. Distal'i elle açık stopa (burun pede) getirin ve geri katlayın (dönüş yönünün tersine). Yararlı hareket modelde
   ≈ 143°'dir; burun ≈ 144°'de proksimale değer.

Açı işareti: açık konum θ = 0°. Distal dönüş yönünün tersine geri katlanır; bu yön **negatif θ** ile gösterilir (θ = −103° = 103° katlanma). Kayıtta katlanma açısını pozitif yazın (ör. 140).

## Söküm

Klipsi tutma dilinden tırnakla yandan itip çıkarın; pimi yukarıdan bastırıp alttan çekin. Zorlamayın; kırılan
parçayı kaydedin.

## Yığın (CAD)

Lug yığını q1 − p0 = 10,84 mm (iki lug + aralarındaki 0,30 mm). Kanal bu yığının
0,15 mm üstünde başlar (taşıma bölgesinin dışında), genişliği 1,80 mm,
kanal dibi Ø3,0 mm; klips 1,6 mm.

Boy referansları (kafa altından ölçülür):

- **kanalın yakın kenarı: 10,99 mm** — kayıtta ölçülen değer (`pin_head_to_groove_near_mm`);
- kanalın uzak kenarı: 12,79 mm (yakın kenar + klips + klips boşluğu).

Eksenel hareket (açık montaj, proksimal kafaya oturmuş):

- **uçtan uca eksenel boşluk: 0,65 mm** (CAD katılarından da aynı bulundu);
- bunun **0,30 mm**'si nominal lug arası aralıktır: distal proksimale doğru yalnız bu kadar iner
  (metal tasarımın çalışma aralığı);
- **0,35 mm**'si tek taraflı, klips tarafı montaj payıdır: distal nominal konumundan bu kadar
  yükselebilir (0,15 mm kalın basılan lug payı + 0,20 mm klipsin
  kanal içindeki boşluğu).

Basılı lug'lar toplamda 0,35 mm'ye kadar kalın çıksa da klips takılır (bu durumda
uçtan uca boşluk o kadar azalır). Klips tarafındaki pay nedeniyle distal, metal modelden fazla sallanabilir: yüz sınırı
≈ 6,8° (metal model 3,1°). Metal referans (pim
ISO 2341-A Ø4 (kafa Ø6×1) + DIN 6799 kanalı (Ø3,2 × 0,64), iki pul ve segman) ayrı bir yığındır; bu pim onun boyunu kopyalamaz.

## Kontrol listesi

- [ ] Pim çapları ölçüldü, seçilen pim kayda yazıldı
- [ ] Pim alttan takıldı, klips kanala oturdu
- [ ] Distal açık stopta oturuyor, geri katlanma serbest
- [ ] Görseller (`gorseller/`) ile montaj karşılaştırıldı
