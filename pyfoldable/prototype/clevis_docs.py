"""Turkish operator documents of the clevis/tongue short test joint (``clevis_kit.export_package``)."""
from __future__ import annotations

from . import printed_pin as pp

_tr = pp._tr


def _not_evidence():
    return ("- Bu bir **elle denenen, basılı pimli kısa numunedir**. Gözlemleri yalnız bu kite aittir; bir tasarıma "
            "uygulanmaz.\n"
            "- Metal pimli montajın boşluğu, sürtünmesi, dayanımı veya izin verilen devri için kanıt **değildir**.\n"
            "- Onaylı motorlu çalışma zarfı **yoktur**. Motorla döndürmeyin.\n"
            "- Buradaki kuvvetler deneme adımlarıdır; çalışma onayı değildir. Yorulma denemesi bu paketin dışındadır.\n"
            "- Önceki F1S ve F1S-R1 kitlerinin gözlemleri bu kite aktarılmaz; bu kit daha önce basılmadı.\n"
            "- Fiziksel yeterlilik: yok.")


def start(d, spec, pred):
    g, f = pred["geometry"], pred["fold"]
    return f"""# {pred['kit_design_name']} çatal–dil kısa numunesi — önce beni okuyun

Bu paket, bağımsız mühendisin çatal–dil (clevis/tongue) mafsal fikrinden geliştirilen **{spec.name}** revizyonunun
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

- **Katlanma yönü:** {f['direction']}. Model {_tr(f['clear_to_deg'], 1)}° serbest katlanma verir.
- **Pim ekseni** kanadın yerel veter düzlemine diktir (rotor miline göre {_tr(g['axis_tilt_deg'], 1)}° eğik).
  Böylece yanaklar ve dil ince, burulmuş kanadın düzleminde kalır.
- **Kalınlıklar:** dil {_tr(g['tongue_mm'], 1)} mm, iki yanak {_tr(g['cheek_mm'], 1)} mm, toplam
  {_tr(g['knuckle_thickness_mm'], 1)} mm. Kanat pimde {_tr(g['blade_thickness_at_pin_mm'])} mm kalındır; mafsal
  iki yüzden de taşar.
- **Açık stop** mafsalın içindedir: dilin göbek tarafındaki kuyruğu, çatal kökündeki duvara dayanır.
- **Pim:** başlı PLA pim, dik ve kafası tablada basılır. Üst yanağın üstündeki kanala düz PLA klips takılır.
  Üç delik de Ø{_tr(g['hole_diameter_mm'])} mm'dir.

## Bu deneme neyi göstermez

{_not_evidence()}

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

Paket kimliği `{pred['kit_design_sha256'][:12]}` (referans kanat {pred['design_sha256'][:12]}).
"""


def guide(d, spec, pred, dims_a, dims_b):
    pm = d.print_model
    return f"""# {pred['kit_design_name']} çatal–dil numunesi — baskı rehberi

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
{pp._dims_rows(dims_a)}

## Plaka 01B: `3mf/01B_catal_ve_dil.3mf` (destek yok, 3 mm brim)

| Nesne | Boyut X × Y × Z [mm] |
|---|---|
{pp._dims_rows(dims_b)}

Dilimleyicideki boyutlar bu tablolardan farklıysa ölçek veya birim yanlış içe aktarılmıştır.

## Önerilen ayarlar (P1S)

| Ayar | Önerilen | Not |
|---|---|---|
| Nozul | 0,4 mm | takılı nozulu doğrulayın ve yazın |
| Tabla | PEI (düz veya dokulu: doğrulayın) | hangisi kullanıldıysa yazın |
| Filament | {pm.filament or "?"} | etiketi doğrulayın; profil adını yazın |
| Katman | {_tr(pm.layer_mm, 2)} mm | yanaklar {_tr(spec.cheek_mm, 1)} mm: kenarı üzerinde basıldığı için duvar kalınlığıdır |
| Duvar | {pm.wall_loops} döngü | |
| Doluluk | %{pm.infill_fraction * 100:.0f} | |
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
"""


def assembly(d, spec, pred):
    g = pred["geometry"]
    return f"""# {pred['kit_design_name']} çatal–dil numunesi — montaj

Tüm ölçüler mm. Açı işareti: **+ ileri** (dış parçanın ucu hücum kenarına doğru), **− geri**. θ = 0 açık konumdur.

## Parçalar

| Parça | Adet | Not |
|---|---|---|
| Çatal parçası | 1 | iki yanak, kök bloğu, kıskaç bloğu (Ø3,2 delikli) |
| Dil parçası | 1 | dil, stop kuyruğu, yük tırnağı (Ø3,2 delikli) |
| Basılı pim | 3 | Ø3,70 (çentik yok), Ø3,80 (1 çentik), Ø3,90 (2 çentik); boy {_tr(g['pin_length_mm'])} mm |
| Klips | 2 | biri yedek |

## Pim seçimi

1. Üç pimin taşıma bölgesi çapını kumpasla, iki dik yönde ölçün ve yazın.
2. Pimleri önce dil deliğinde, sonra çatalın iki deliğinde ayrı ayrı deneyin.
3. Üç deliğe de **elle, zorlamadan** giren en kalın pimi kullanın. Hiçbiri girmiyorsa durun ve yazın; deliği
   büyütmeyin.

Proje sahibinin bildirimine göre önceki F1S kitinde tek çentikli (Ø3,80) pim elle takılmıştı; hiçbir çap
ölçülmedi. O gözlem o kite ve o baskıya aittir, bu kite aktarılmaz; burada yalnız üç ayrı çapın neden basıldığını
açıklar. Bu kitte çatal delikleri yatay basılır; hangi pimin uyduğu ölçülerek bulunur.

## Montaj

1. Dili yanakların arasına, kuyruğu çatal köküne bakacak şekilde sokun.
2. Üç deliği hizalayın. Pimi **kafa altta** olacak şekilde alttan itin.
3. Pim ucu üst yanaktan çıkınca klipsi kanala yandan takın. Kafa altı ile kanalın yakın kenarı arası
   {_tr(g['pin_under_head_to_groove_mm'])} mm'dir; mafsal kalınlığı {_tr(g['knuckle_thickness_mm'], 1)} mm'dir.
4. Dili geri (−) yönde çevirin: kuyruk duvara dayanmalı ve durmalıdır. Bu açık konumdur. Kuyruk duvara sıfır
   boşlukla tasarlanmıştır; son birkaç derecede hafif direnç olabilir.

## Söküm

Klipsi tırnağından çekip çıkarın, pimi alttan itin. Alet gerekirse hangi aletin kullanıldığını yazın.

## Beklenen boşluklar (model, ölçüm değil)

| Büyüklük | Model |
|---|---|
| Dilin yanaklar arasındaki toplam eksenel boşluğu | {_tr(g['end_play_total_mm'])} mm |
| Sallanma (yalnız yuva boşluğundan; pim boşluğu ve yanak esnemesi hariç) | ±{_tr(g['rocking_deg'])}° |
| Yük tırnağı deliğinde toplam serbest oynama | {_tr(g['rocking_at_tab_total_mm'])} mm |
| Yuva genişliği / dil kalınlığı | {_tr(g['slot_width_mm'])} / {_tr(g['tongue_mm'], 1)} mm |
"""


def _util(pred, step_prefix, key):
    """Stress and share of the allowable (with the safety factor) the model gives for a load step's largest value."""
    c = next(c for c in pred["test_plan"]["checks"] if c["step"].startswith(step_prefix) and c["key"] == key)
    return (f"{_tr(c['stress_mpa'], 1)} MPa (emniyet katsayılı izin verilen değere oranı: "
            f"%{100.0 * c['utilisation_with_safety_factor']:.0f})")


def protocol(d, spec, pred):
    g, f, tp, acc = pred["geometry"], pred["fold"], pred["test_plan"], pred["acceptance"]
    ref, cs = pred["reference_case"], pred.get("contact_solution")
    steps = lambda xs: " → ".join(_tr(x, 1) for x in xs)          # noqa: E731
    elastic = ("Model (temas çözümü, sıfır boşluklu pim, " + cs["source"] + f"): {_tr(cs['force_n'], 0)} N'de iki delik arası "
               f"esneme yaklaşık {_tr(cs['tab_displacement_mm'], 2)} mm'dir. Bu, kumpasla güvenilir ölçülemeyecek kadar "
               "küçüktür; bu yüzden ölçülen büyüklük esneme değil **kalıcı uzamadır**."
               if cs else "Bu numune için yük altındaki esnemenin model değeri pakete eklenmedi; ölçülen büyüklük **kalıcı uzamadır**.")
    return f"""# {pred['kit_design_name']} çatal–dil numunesi — deneme protokolü

Deneme dört soruya yanıt arar. El uyumu, statik yük ve yorulma ayrı sorulardır; bu protokol ilk ikisini kapsar.
Hiçbir sonuç çalışma onayı değildir.

Açı işareti: **+ ileri**, **− geri**; θ = 0 açık konum. Kuvvetler N, uzunluklar mm.

## Güvenlik

- Yük denemelerinde **koruyucu gözlük** takın. Basılı parça ve basılı pim uyarı vermeden kırılabilir; parça fırlayabilir.
- Kendinize doğru değil, yüzünüzden uzağa çekin. Çatalı mengeneye sıkıca bağlayın; elle tutmayın.
- Numuneyi motora bağlamayın, döndürmeyin.

## Gerekli aletler

- Kumpas (0,01 veya 0,02 mm), sentil takımı, açıölçer.
- El kantarı veya yay kantarı (çözünürlüğünü yazın) ve Ø3 mm kanca veya tel.
- Mengene (çatal parçasının kıskaç bloğu için).
- İsteğe bağlı: Ø4 mm metal pim (ör. Ø4 silindirik pim veya matkap sapı). Yalnız 3a'nın son iki adımı için gerekir.

## Soru 1: Takılıyor, dönüyor, stopa oturuyor ve katlanıyor mu?

1. `MONTAJ.md` ile takın. Pimin hangi çeşit olduğunu ve geçmesini yazın.
2. Dili geri yönde çevirin: kuyruk duvara oturmalı (`open_stop_seats`). Kuyruk duvara sıfır boşlukla tasarlanmıştır;
   açık konuma gelirken hafif bir direnç olabilir. Zorlamayın, gördüğünüzü yazın.
3. Dili ileri yönde, zorlamadan çevirin. Durduğu açıyı açıölçerle ölçün (`fold_reached_deg`) ve neyin durdurduğunu
   yazın (`fold_limit_contact`).

Model (katı tarama): açık konumda örtüşme {_tr(f['open_overlap_mm3'], 3)} mm³; ileri yönde
{_tr(f['clear_to_deg'], 1)}° serbest (yasa {_tr(f['law_travel_deg'], 0)}°), ilk temas {_tr(f['first_contact_deg'], 0)}°
civarında. Modelde katlanmayı dış gövdenin kenarı ile çatal kökü sınırlar; gerçekte neyin sınırladığını siz yazın.

## Soru 2: Uyum ve boşluk ne, çevrimlerle değişiyor mu?

1. Yanak dışından dışına kalınlığı, yuva genişliğini ve dil kalınlığını ölçün.
2. Toplam eksenel boşluğu sentille ölçün (`end_play_total_mm`).
3. Çatalı mengeneye bağlayın. Yük tırnağı deliğinde, pim eksenine paralel serbest oynamayı iki yöne ölçün
   (`rocking_at_tab_mm`). Tırnak deliği pimden {_tr(g['tab_lever_mm'], 1)} mm uzaktadır.
4. 50 kez açıp katlayın (`cycle_count`). 2 ve 3'ü tekrar ölçün (`end_play_after_mm`, `rocking_after_mm`).

Model (yalnız yuva boşluğundan): eksenel boşluk {_tr(g['end_play_total_mm'])} mm, tırnakta oynama
{_tr(g['rocking_at_tab_total_mm'])} mm. Pimin deliklerdeki boşluğu ve yanakların esnemesi bu sayıya dahil değildir;
ölçülen oynama daha büyük çıkabilir.

## Soru 3: Yük altında nasıl davranıyor, hasar nerede başlıyor?

Her yük adımında 10 s bekleyin, yükü kaldırın, bakın. Ses, beyazlama veya çatlak görürseniz durun ve yazın.
Adımlar seçilmiş sabit değerlerdir; model yalnız her denemenin en büyük adımını denetler (aşağıdaki gerilmeler elle
hesaptır, gerçek parçanın dayanımı değildir). Yük denemesinde kullandığınız pimi yazın (`load_test_pin`).

**3a. Açıklık boyunca çekme** (merkezkaç yükünün yönü).

- Bağlamadan önce kıskaç deliği ile tırnak deliği arasını kumpasla ölçün.
- Çatalı kıskaç bloğundan mengeneye bağlayın (yanaklar ve kök bloğu mengenenin dışında kalmalı). Kancayı yük tırnağı
  deliğine takıp açıklık boyunca çekin.
- **Basılı pimle:** {steps(tp['tension_steps_n'])} N. Burada zayıf parça pimin kendisidir: en büyük adımda en ince
  basılı pimde eğilme {_util(pred, 'çekme ' + format(tp['tension_steps_n'][-1], 'g'), 'printed_pin_bending')}. Pim kırılırsa bu
  mafsalın değil **pimin** sonucudur; öyle yazın ve durun.
- **Yalnız Ø4 metal pimle:** {steps(tp['tension_steps_metal_pin_n'])} N. Metal pim yoksa bu adımları atlayın. En
  büyük adımda dilde yatak basıncı {_util(pred, 'çekme ' + format(tp['tension_steps_metal_pin_n'][-1], 'g'), 'bearing_tongue')},
  dil tablasının net kesitinde {_util(pred, 'çekme ' + format(tp['tension_steps_metal_pin_n'][-1], 'g'), 'net_tongue')}.
- Adımlar arasında, mengenedeyken, kök bloğunun görünen yüzü ile tırnak deliği arasını ölçebilirsiniz. En sonda
  parçayı mengeneden çıkarıp kıskaç deliği ile tırnak deliği arasını yeniden ölçün: ilk ölçümle farkı kalıcı uzamadır
  (`tension_residual_mm`).
- {elastic}
- Karşılaştırma: tam dış kanadın ({_tr(ref['outer_blade_mass_g'])} g) {_tr(ref['rpm'], 0)} dev/dk referans durumundaki
  merkezkaç kuvveti modelde {_tr(ref['cf_force_n'], 0)} N'dir. En büyük çekme adımının buna oranı
  %{100.0 * tp['largest_tension_over_reference']:.0f}: **bu deneme referans yüke ulaşmaz** ve bir devir için kanıt değildir.

**3b. Stopa doğru yük.** Açık konumda, tırnak deliğinden geri (−) yönde, açıklığa dik çekin:
{steps(tp['stop_steps_n'])} N. En büyük adım pim çevresinde {_tr(tp['stop_moment_at_max_nmm'], 0)} N·mm moment verir;
modelde {_tr(ref['rpm'], 0)} dev/dk referans durumunda merkezkaç kuvveti kanadı stopa {_tr(ref['seating_moment_nmm'], 0)}
N·mm ile bastırır. Zayıf yer stop kuyruğunun dil tablasından çıktığı köktür: en büyük adımda kök eğilmesi
{_util(pred, 'stop', 'stop_tail_bending')}. Daha büyük kuvvet uygulamayın.
Her adımda dilin stoptan ayrılıp ayrılmadığını ve yük kalkınca geri gelip gelmediğini yazın (`stop_max_n`).

**3c. Pim eksenine paralel yük** (itki yönü). Açık konumda, tırnak deliğinden pim eksenine paralel bastırın:
{steps(tp['flap_steps_n'])} N (en büyük adım {_tr(tp['flap_moment_at_max_nmm'], 0)} N·mm). Her adımda tırnağın sehimini
ölçün (`flap_deflection_note`). Önce serbest oynama alınır; sonra dil bir yanağa dayanır ve sehim kuvvetle artar. Bu
yönde mafsal bilerek yumuşaktır; modelin bu yük için temas çözümü yoktur, ölçüm bu yüzden istenir. En büyük adımda
yanak kökünde elle hesap {_util(pred, 'pim eksenine paralel', 'cheek_root')}.

## Soru 4: Hangi sonuç tasarımı reddeder?

| Ölçüt | Eşik | Eşiğin kaynağı |
|---|---|---|
| Hiçbir pim üç deliğe elle girmiyor | ret (delik yönü ve boyutu yeniden ele alınır) | — |
| Açık stop oturmuyor veya geri yönde dönüyor | ret | — |
| İleri katlanma | < {_tr(acc['fold_min_deg'], 0)}° ise ret | katı tarama eksi 5° pay |
| Toplam eksenel boşluk | > {_tr(acc['end_play_max_mm'])} mm ise yeniden tasarım | yuva boşluğu artı 0,4 mm pay |
| Çevrimlerden sonra boşluk artışı | > {_tr(acc['play_growth_max_mm'])} mm ise yeniden tasarım | seçilmiş değer |
| Çekmede kalıcı uzama | > {_tr(acc['tension_residual_max_mm'])} mm ise ret | seçilmiş değer |
| Herhangi bir adımda çatlak, katman ayrılması, yanak açılması | ret; yeri ve yükü yazın | — |

Katlanma ve eksenel boşluk eşikleri modelden ve seçilmiş bir paydan gelir; diğer eşikler seçilmiş değerlerdir
(kumpas çözünürlüğünün birkaç katı). Hiçbiri bir standart değildir.

## Fotoğraflar

Açık konum (üstten ve alttan), en büyük katlanma, stop kuyruğu ve duvarı, pim ve klips, her yük denemesinden sonra
delik çevreleri.

## Bu deneme neyi göstermez

{_not_evidence()}
"""


def form(d, spec, pred):
    pm = d.print_model
    return f"""# Baskı ve deneme kaydı — {pred['kit_design_name']} çatal–dil numunesi (paket {pred['kit_design_sha256'][:12]})

Aynı bilgiler `deneme_kaydi.json` dosyasına da yazılır. Ölçülmeyen alan boş bırakılır.

## Baskı (operatör)

| Alan | Önerilen | Gerçekten kullanılan |
|---|---|---|
| Yazıcı | {pm.printer or "?"} | |
| Nozul [mm] | 0,4 | |
| Tabla | PEI | |
| Filament ürünü, üretici, lot | {pm.filament or "?"} | |
| Dilimleyici ve sürüm | | |
| Katman [mm] | {_tr(pm.layer_mm, 2)} | |
| Duvar döngüsü | {pm.wall_loops} | |
| Doluluk | %{pm.infill_fraction * 100:.0f} | |
| Çatalın baskı yönü | kenarı üzerinde, hücum kenarı yüzü tablada | |
| Destek / brim | yok / 01B'de 3 mm | |
| Önerilenden farklar | | |
| Önizleme ekran görüntüsü | | |

## Ölçümler ve gözlemler (proje sahibi)

| Alan | Değer |
|---|---|
| Kullanılan pim (CAD çapı) ve ölçülen çapı (iki yön) | |
| Diğer pimlerin ölçüsü ve geçmesi | |
| Mafsal kalınlığı / yuva genişliği / dil kalınlığı | |
| Pimin üç deliğe geçmesi | |
| Klips takıldı mı, yerinde kaldı mı | |
| Elle serbest dönüyor mu | |
| Açık stop oturuyor mu | |
| Ulaşılan ileri katlanma [°] ve sınırlayan temas | |
| Toplam eksenel boşluk (önce / sonra) | |
| Tırnakta serbest oynama (önce / sonra) | |
| Çevrim sayısı | |
| Yük denemesinde kullanılan pim (basılı/metal, çap) | |
| Çekme: en büyük kuvvet ve kalıcı uzama | |
| Stop: en büyük kuvvet ve gözlem | |
| Pim eksenine paralel yük: kuvvet → sehim | |
| Hasar, aşınma, ses | |
| Ölçü aleti ve kuvvet ölçer çözünürlüğü | |
| Fotoğraflar | |
"""
