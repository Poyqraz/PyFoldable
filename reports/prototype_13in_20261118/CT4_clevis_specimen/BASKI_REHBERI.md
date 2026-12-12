# 13in-ref-CT4 çatal–dil numunesi — baskı rehberi

Bu paket **dilimlenmedi**. Aşağıdaki ayarlar **önerilen** ayarlardır. Gerçekten kullanılan ayarları
`BASKI_VE_DENEME_KAYDI.md` formuna yazın. İlk F1S baskısında kullanılan nozul, tabla ve ayarlar aynı kalsın; farklı
bir şey kullanırsanız yazın.

## Birim, ölçek, yön

- Birim **mm**, ölçek **%100**. Nesneler baskı yönünde ve tablaya oturtulmuş gelir. Döndürmeyin, otomatik
  yönlendirme kullanmayın; yalnız tabla üzerinde yer değiştirebilirsiniz.
- **Çatal parçası kenarı üzerinde durur** (hücum kenarı yüzü tablada). Yuva dikeydir ve destek gerektirmez;
  katmanlar açıklık boyunca uzanır. Düz yatırmayın: yuvanın içine destek gelir ve çalışma yüzeyleri bozulur.
  Bu numunede hücum kenarından 1,5 mm kesilerek tablaya oturan düz bir yüz açılmıştır (yalnız numunede).
- **Dil parçası da kenarı üzerinde durur** (aynı düz yüz tablada; yük tırnağı tablaya kadar uzanır). Kalın kesitin yatacak düz yüzü yoktur ve alt yüzü kesmek dış kanat kökünü değiştirirdi.
- **Pimler dik, kafası tablada.** Klipsler düz.

## Plaka 01A: `3mf/01A_kucuk_parcalar.3mf` (destek yok, brim yok)

| Nesne | Boyut X × Y × Z [mm] |
|---|---|
| `CT4_pim_D4.70_0centik` | 9,0 × 9,0 × 11,2 |
| `CT4_pim_D4.80_1centik` | 9,0 × 9,0 × 11,2 |
| `CT4_pim_D4.90_2centik` | 9,0 × 9,0 × 11,2 |
| `CT4_klips_1` | 9,1 × 6,7 × 1,6 |
| `CT4_klips_2` | 9,1 × 6,7 × 1,6 |

## Plaka 01B: `3mf/01B_catal_ve_dil.3mf` (destek yok, 3 mm brim)

| Nesne | Boyut X × Y × Z [mm] |
|---|---|
| `CT4_catal` | 7,9 × 77,3 × 32,1 |
| `CT4_dil` | 5,8 × 68,3 × 28,8 |

Dilimleyicideki boyutlar bu tablolardan farklıysa ölçek veya birim yanlış içe aktarılmıştır.

## Önerilen ayarlar (P1S)

| Ayar | Önerilen | Not |
|---|---|---|
| Nozul | 0,4 mm | takılı nozulu doğrulayın ve yazın |
| Tabla | PEI (düz veya dokulu: doğrulayın) | hangisi kullanıldıysa yazın |
| Filament | ? | etiketi doğrulayın; profil adını yazın |
| Katman | 0,20 mm | yanaklar 1,8 mm: kenarı üzerinde basıldığı için duvar kalınlığıdır |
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
4. Dilin deliği de yataydır: üst kavisin desteksiz basıldığını görün. Dil, 2,4 mm kalınlığında dik bir levha olarak basılır: brim ile tablaya tutunduğunu doğrulayın.
5. Pimler dik; klips ağzı açık.
6. Yanaklar kanat kesitinden kesilmiştir: pim hizasında 1,8 mm, kenarlarına doğru 0,4 mm'ye kadar incelir. Dilimleyicinin bu ince kenarları bastığını (ince duvar algılama veya Arachne) görün; basmıyorsa formda yazın.

Önizlemenin ekran görüntüsünü alın ve formda belirtin. Delikleri delmeyin, raybalamayın, zımparalamayın: parçalar
basıldığı gibi denenir.
