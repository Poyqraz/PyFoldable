# 13in-ref-CT1 çatal–dil numunesi — baskı rehberi

Bu paket **dilimlenmedi**. Aşağıdaki ayarlar **önerilen** ayarlardır. Gerçekten kullanılan ayarları
`BASKI_VE_DENEME_KAYDI.md` formuna yazın. İlk F1S baskısında kullanılan nozul, tabla ve ayarlar aynı kalsın; farklı
bir şey kullanırsanız yazın.

## Birim, ölçek, yön

- Birim **mm**, ölçek **%100**. Nesneler baskı yönünde ve tablaya oturtulmuş gelir. Döndürmeyin, otomatik
  yönlendirme kullanmayın; yalnız tabla üzerinde yer değiştirebilirsiniz.
- **Çatal parçası kenarı üzerinde durur** (hücum kenarı yüzü tablada). Yuva dikeydir ve destek gerektirmez;
  katmanlar açıklık boyunca uzanır. Düz yatırmayın: yuvanın içine destek gelir ve çalışma yüzeyleri bozulur.
- **Dil parçası düz** yatar (dilin alt yüzü tablada).
- **Pimler dik, kafası tablada.** Klipsler düz.

## Plaka 01A: `3mf/01A_kucuk_parcalar.3mf` (destek yok, brim yok)

| Nesne | Boyut X × Y × Z [mm] |
|---|---|
| `CT1_pim_D3.70_0centik` | 8,0 × 8,0 × 10,8 |
| `CT1_pim_D3.80_1centik` | 8,0 × 8,0 × 10,8 |
| `CT1_pim_D3.90_2centik` | 8,0 × 8,0 × 10,8 |
| `CT1_klips_1` | 8,3 × 5,7 × 1,6 |
| `CT1_klips_2` | 8,3 × 5,7 × 1,6 |

## Plaka 01B: `3mf/01B_catal_ve_dil.3mf` (destek yok, 3 mm brim)

| Nesne | Boyut X × Y × Z [mm] |
|---|---|
| `CT1_catal` | 7,3 × 77,3 × 33,1 |
| `CT1_dil` | 30,3 × 69,3 × 3,0 |

Dilimleyicideki boyutlar bu tablolardan farklıysa ölçek veya birim yanlış içe aktarılmıştır.

## Önerilen ayarlar (P1S)

| Ayar | Önerilen | Not |
|---|---|---|
| Nozul | 0,4 mm | takılı nozulu doğrulayın ve yazın |
| Tabla | PEI (düz veya dokulu: doğrulayın) | hangisi kullanıldıysa yazın |
| Filament | ? | etiketi doğrulayın; profil adını yazın |
| Katman | 0,20 mm | yanaklar 1,6 mm: kenarı üzerinde basıldığı için duvar kalınlığıdır |
| Duvar | 3 döngü | |
| Doluluk | %100 | |
| X-Y delik / kontur telafisi | 0 / 0 | telafi kullanırsanız değeri yazın |
| Destek | kapalı (iki plakada da) | çatalın yatay delikleri desteksiz basılır |
| Brim | 01A: yok. 01B: 3 mm dış brim | çatal dar ve yüksek durur |
| Ütüleme | kapalı | |

## Dilimleme önizlemesinde kontrol (basmadan önce)

1. Boyutlar tablolarla aynı.
2. Çatal kenarı üzerinde; iki yanak iki ayrı ince duvar olarak, aralarında boş yuva ile basılıyor. Yuvanın içinde
   destek veya köprü yok.
3. Çatalın pim delikleri yataydır: üst kavisin desteksiz basıldığını ve deliğin dolmadığını görün.
4. Dilin deliği dikey; çevresinde tam duvar var.
5. Pimler dik; klips ağzı açık.

Önizlemenin ekran görüntüsünü alın ve formda belirtin. Delikleri delmeyin, raybalamayın, zımparalamayın: parçalar
basıldığı gibi denenir.
