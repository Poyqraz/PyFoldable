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


def _pins(pred, sep=" / "):
    return sep.join(f"Ø{_tr(p)}" for p in pred["pin_diameters_mm"])


def _metal(pred):
    """The metal pin's nominal diameter as text (the joint's pin diameter; Ø4 for packages that predate the field)."""
    return f"Ø{_tr(pred['geometry'].get('pin_diameter_mm', 4.0), 0)}"


def _skin(pred):
    """Two sentences on how the knuckle sits in the blade, from the package's surface report."""
    s, g = pred.get("surface") or {}, pred["geometry"]
    if s.get("skin") == "blended":
        return (f"Kanat kesiti mafsal çevresinde **yumuşakça kalınlaştırılmıştır** (pimde {_tr(s['thickness_at_pin_mm'], 1)} mm; "
                f"referans kesit {_tr(s['reference_thickness_at_pin_mm'])} mm; açıklık boyunca {_tr(s['affected_span_mm'], 0)} mm'lik "
                f"bölge). Yanaklar ve kök bu kesitin içinden çıkar: dışarı taşan plaka veya kök bloğu yoktur. Bu, "
                f"değiştirilmemiş kanat profili değildir (her yüzde en çok {_tr(s['smooth_deviation_mm'], 1)} mm sapma, "
                f"kalınlık oranı en çok %{100.0 * s['max_thickness_ratio']:.0f}).")
    return (f"Kanat pimde {_tr(g['blade_thickness_at_pin_mm'])} mm kalındır; düz yanak plakaları ve kök bloğu iki yüzden "
            "de taşar.")


def start(d, spec, pred):
    g, f = pred["geometry"], pred["fold"]
    return f"""# {pred['kit_design_name']} çatal–dil kısa numunesi — önce beni okuyun

Bu paket, bağımsız mühendisin çatal–dil (clevis/tongue) mafsal fikrinden geliştirilen **{spec.name}** revizyonunun
kısa deneme numunesidir. İç kanat ucunda iki yanak (çatal), dış kanat kökünde yanakların arasına giren dil vardır;
ikisi tek pim üzerinde döner. İki kanat aynı düzlemdedir: basamak yoktur.

Bambu Studio'da açılıp dilimlenmedi; geometri ve talimat paketidir. Dilimlemeyi operatör kendi P1S
yapılandırmasıyla yapar.

## İlk baskı: yalnız bu iki dosya

1. `3mf/01A_kucuk_parcalar.3mf`: üç pim ({_pins(pred)} mm; kafa kenarında 0 / 1 / 2 çentik) ve iki klips.
   **Destek yok, brim yok.**
2. `3mf/01B_catal_ve_dil.3mf`: çatal parçası (hücum kenarı yüzü tablada, **kenarı üzerinde**) ve dil parçası ({"o da kenarı üzerinde" if (pred.get("surface") or {}).get("skin") == "blended" else "düz"}).
   **Destek yok, 3 mm brim.**

İki dosya aynı işte, ayrı plakalarda basılabilir. Başka hiçbir dosya basılmaz. Tam boy kanat bu denemenin parçası
değildir.

## Sonra

Parçalar proje sahibine teslim edilir. Montaj `MONTAJ.md`, deneme `DENEME_PROTOKOLU.md` ile yapılır. Gözlemler
`deneme_kaydi.json` ve `BASKI_VE_DENEME_KAYDI.md` formuna yazılır. Her yük denemesi, kullanılan pimle birlikte ayrı bir
satır olarak kaydedilir.

## Seçilen düzen (kısaca)

- **Katlanma yönü:** {f['direction']}. Bu kısa numunenin modeli {_tr(f['clear_to_deg'], 1)}° serbest katlanma verir;
  tam rotorun sınırı ayrı hesaplanır ve farklıdır.
- **Pim ekseni** kanadın yerel veter düzlemine diktir (rotor miline göre {_tr(g['axis_tilt_deg'], 1)}° eğik).
  Böylece yanaklar ve dil ince, burulmuş kanadın düzleminde kalır.
- **Kalınlıklar:** dil {_tr(g['tongue_mm'], 1)} mm, pimde iki yanak {_tr(g['cheek_mm'], 2)} mm, toplam
  {_tr(g['knuckle_thickness_mm'], 1)} mm.
- **Yüzey:** {_skin(pred)}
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
  {"Bu numunede hücum kenarından 1,5 mm kesilerek tablaya oturan düz bir yüz açılmıştır (yalnız numunede)." if (pred.get("surface") or {}).get("skin") == "blended" else "Tablaya oturan yüz, yanakların ve kök bloğunun düz kenarıdır."}
- {"**Dil parçası da kenarı üzerinde durur** (aynı düz yüz tablada; yük tırnağı tablaya kadar uzanır). Kalın kesitin yatacak düz yüzü yoktur ve alt yüzü kesmek dış kanat kökünü değiştirirdi." if (pred.get("surface") or {}).get("skin") == "blended" else "**Dil parçası düz** yatar (dilin alt yüzü tablada)."}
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
4. {"Dilin deliği de yataydır: üst kavisin desteksiz basıldığını görün. Dil, " + _tr(spec.tongue_mm, 1) + " mm kalınlığında dik bir levha olarak basılır: brim ile tablaya tutunduğunu doğrulayın." if (pred.get("surface") or {}).get("skin") == "blended" else "Dilin deliği dikey; çevresinde tam duvar var."}
5. Pimler dik; klips ağzı açık.{(chr(10) + "6. Yanaklar kanat kesitinden kesilmiştir: pim hizasında " + _tr(spec.cheek_mm, 1) + " mm, kenarlarına doğru " + _tr(spec.cheek_min_mm, 1) + " mm'ye kadar incelir. Dilimleyicinin bu ince kenarları bastığını (ince duvar algılama veya Arachne) görün; basmıyorsa formda yazın.") if (pred.get("surface") or {}).get("skin") == "blended" else ""}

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
| Basılı pim | 3 | {", ".join(f"Ø{_tr(dia)} ({k} çentik)" for k, dia in enumerate(pred["pin_diameters_mm"]))}; boy {_tr(g['pin_length_mm'])} mm |
| Klips | 2 | biri yedek |

## Pim seçimi

1. Üç pimin taşıma bölgesi çapını kumpasla, iki dik yönde ölçün ve yazın.
2. Pimleri önce dil deliğinde, sonra çatalın iki deliğinde ayrı ayrı deneyin.
3. Üç deliğe de **elle, zorlamadan** giren en kalın pimi kullanın. Hiçbiri girmiyorsa durun ve yazın; deliği
   büyütmeyin.

Proje sahibinin bildirimine göre önceki F1S kitinde, Ø4,20 deliklerde, delikten 0,40 mm küçük tek çentikli pim
elle takılmıştı; hiçbir çap ölçülmedi. O gözlem o kite ve o baskıya aittir, bu kite aktarılmaz; burada yalnız üç ayrı
çapın neden basıldığını açıklar (bu kitte delikler Ø{_tr(g['hole_diameter_mm'])} mm'dir). Bu kitte çatal delikleri
yatay basılır; hangi pimin uyduğu ölçülerek bulunur.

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
    ref, cs = pred["reference_case"], pred.get("contact_solution") or {}
    steps = lambda xs: " → ".join(f"{x:g}".replace(".", ",") for x in xs)   # noqa: E731  (0.25 stays 0,25)
    grams = lambda xs: " → ".join(f"{1000.0 * x / 9.81:.0f} g" for x in xs)   # noqa: E731
    lever = g["tab_lever_mm"]
    pull = (f"Model (temas çözümü, {cs['source']}): {_tr(cs['force_n'], 0)} N'de tırnak deliği yük yönünde yaklaşık "
            f"{_tr(cs['tab_displacement_mm'], 2)} mm yer değiştirir; bunun çoğu pim boşluğunun alınmasıdır (modelde pim "
            "deliklerin ortasında başlar), esneme değildir ve pimin başlangıç konumuna bağlıdır." if cs.get("tab_displacement_mm") is not None
            else "Yük altındaki esneme kumpasla güvenilir ölçülemeyecek kadar küçüktür (yüzde birkaç milimetre).")
    flap = (f" Model (temas çözümü): {_tr(cs['flap']['force_n'], 1)} N'de tırnak sehimi yaklaşık "
            f"{_tr(cs['flap']['deflection_mm'], 2)} mm ({cs['flap']['note']})." if cs.get("flap") else
            " Bu yük için modelin temas çözümü pakete eklenmedi; ölçüm bu yüzden istenir.")
    fe_rows = [f"| {c['step']} | " + ("çözülmedi | — | — |" if c.get("run") is None else
                                      f"{_tr(c['s1_mpa'], 1)} MPa | {c['label']} | %{100.0 * c['utilisation_with_safety_factor']:.0f} |")
               for c in cs.get("checks") or []]
    watch = next((c["label"] for c in cs.get("checks") or [] if c.get("run") and c["step"].startswith("çekme") and "metal" in c["step"]), None)
    fe_block = "" if not fe_rows else f"""
Bu mafsalın temas çözümü (ANSYS, keşif malzeme değerleri; ölçüm değildir) aynı adımların en büyüğünde şunu verir:

| Adım | En büyük çekme gerilmesi | Yeri | Emniyet katsayılı izin verilen değere oranı |
|---|---|---|---|
{chr(10).join(fe_rows)}

Bunlar düğüm tepe değerleridir; keskin iç köşelerde ağa bağlıdır ve gerçek parçanın dayanımı değildir. "Çözülmedi"
yazan adım için model bir şey söylemez: o adımı daha dikkatli uygulayın.{"" if not watch else f" **Her çekme adımından sonra bakılacak yerler:** yanak deliklerinin kenarları ve {watch}. İki yüze de bakın; beyazlama veya kılcal çatlak arayın."}
"""
    return f"""# {pred['kit_design_name']} çatal–dil numunesi — deneme protokolü

Deneme dört soruya yanıt arar. El uyumu, statik yük ve yorulma ayrı sorulardır; bu protokol ilk ikisini kapsar.
Hiçbir sonuç çalışma onayı değildir. Yük adımları keşif adımlarıdır: varsayılan malzeme değerleriyle seçilmiştir,
güvenli olduğu **garanti edilmez**.

Açı işareti: **+ ileri**, **− geri**; θ = 0 açık konum. Kuvvetler N, uzunluklar mm.

## Güvenlik

- Yük denemelerinde **koruyucu gözlük** takın. Basılı parça ve basılı pim uyarı vermeden kırılabilir; parça fırlayabilir.
- Kendinize doğru değil, yüzünüzden uzağa çekin. Çatalı mengeneye sıkıca bağlayın; elle tutmayın.
- Ses, beyazlama, çatlak veya kalıcı şekil görürseniz **o denemeyi durdurun**, yükü kaldırın ve yazın. Daha büyük adıma geçmeyin.
- Numuneyi motora bağlamayın, döndürmeyin.

## Gerekli aletler

- Kumpas (0,01 veya 0,02 mm; derinlik çubuğu olan), sentil takımı, açıölçer.
- **Bilinen ağırlıklar** (ör. tartılmış su şişeleri) ve ip: küçük kuvvetler asılarak uygulanır. 1 N ≈ 102 g.
- El kantarı veya yay kantarı (çözünürlüğünü yazın) ve Ø3 mm kanca veya tel: yalnız çekme denemesi için.
- Mengene ve mengene üstüne konabilen düz bir referans blok (sehim ölçümü için).
- İsteğe bağlı: {_metal(pred)} mm metal pim (silindirik pim veya matkap sapı). Yalnız 3a'nın son iki adımı için gerekir.

## Kayıt: her yük denemesi ayrı bir satırdır

`deneme_kaydi.json` içindeki `load_trials` listesine **her deneme için bir nesne** yazın (form sayfasında aynı tablo
vardır). Bir numune birden çok pimle denenebilir; pimi değiştirdiğinizde yeni satır açın.

| Alan | Ne yazılır |
|---|---|
| `test` | `çekme` (3a), `stop` (3b) veya `pim ekseni` (3c) |
| `pin_type` | `basılı` veya `metal`. Boş bırakılırsa donanım bilinmiyor sayılır ve basılı pim sınırı uygulanır |
| `pin_nominal_mm`, `pin_measured_mm` | pimin CAD çapı ve taşıma bölgesinde ölçülen çapı |
| `force_n`, `lever_mm`, `repeats` | uygulanan en büyük kuvvet, pimden kuvvetin uygulandığı yere uzaklık (boşsa {_tr(lever, 1)} mm), tekrar sayısı |
| `residual_mm` | çekmeden sonra iki delik arası kalıcı uzama |
| `deflection_mm` | `pim ekseni` denemesinde, o kuvvette tırnağın yüksüz konuma göre sehimi |
| `stop_held` | `stop` denemesinde stop yük altında tuttu mu |
| `damaged_part`, `damage` | hasar varsa hangi parça (`pim`, `dil`, `çatal`, `klips`) ve ne görüldü |

Sınırın üstünde yapılmış bir deneme silinmez: kayıtta uyarısıyla kalır. Basılı pimle yapılan deneme metal pimle
yapılmış gibi yazılmaz.

## Soru 1: Takılıyor, dönüyor, stopa oturuyor ve katlanıyor mu?

1. `MONTAJ.md` ile takın. Pimin hangi çeşit olduğunu ve geçmesini yazın.
2. Dili geri yönde çevirin: kuyruk duvara oturmalı (`open_stop_seats`). Kuyruk duvara sıfır boşlukla tasarlanmıştır;
   açık konuma gelirken hafif bir direnç olabilir. Zorlamayın, gördüğünüzü yazın.
3. Dili ileri yönde, zorlamadan çevirin. Durduğu açıyı açıölçerle ölçün (`fold_reached_deg`) ve neyin durdurduğunu
   yazın (`fold_limit_contact`).

Model (bu **kısa numunenin** katı taraması): açık konumda örtüşme {_tr(f['open_overlap_mm3'], 3)} mm³; ileri yönde
{_tr(f['clear_to_deg'], 1)}° serbest (yasa {_tr(f['law_travel_deg'], 0)}°), ilk temas {_tr(f['first_contact_deg'], 0)}°
civarında. Bu sayı numuneye aittir: tam rotorun katlanma sınırı ayrı hesaplanır ve numunenin katlanması rotoru
doğrulamaz. Gerçekte neyin sınırladığını siz yazın.

## Soru 2: Uyum ve boşluk ne, çevrimlerle değişiyor mu?

1. Yanak dışından dışına kalınlığı (pim hizasında), yuva genişliğini ve dil kalınlığını ölçün.
2. Toplam eksenel boşluğu sentille ölçün (`end_play_total_mm`).
3. Çatalı mengeneye bağlayın. Yük tırnağı deliğinde, pim eksenine paralel serbest oynamayı iki yöne ölçün
   (`rocking_at_tab_mm`): referans bloğu tırnağın altına koyun, tırnağı parmakla hafifçe aşağı ve yukarı alın, iki
   konumda tırnak ile blok arasını kumpasın derinlik çubuğuyla ölçün. Tırnak deliği pimden {_tr(lever, 1)} mm uzaktadır.
4. 50 kez açıp katlayın (`cycle_count`). 2 ve 3'ü tekrar ölçün (`end_play_after_mm`, `rocking_after_mm`).

Model (yalnız yuva boşluğundan): eksenel boşluk {_tr(g['end_play_total_mm'])} mm, tırnakta oynama
{_tr(g['rocking_at_tab_total_mm'])} mm. Pimin deliklerdeki boşluğu ve yanakların esnemesi bu sayıya dahil değildir;
ölçülen oynama daha büyük çıkabilir.

## Soru 3: Yük altında nasıl davranıyor, temas nerede başlıyor, hasar nerede başlıyor?

Her yük adımında 10 s bekleyin, yükü kaldırın, bakın. Adımlar seçilmiş sabit değerlerdir; model yalnız her denemenin
en büyük adımını denetler (aşağıdaki gerilmeler elle hesaptır, gerçek parçanın dayanımı değildir).
{fe_block}
**3c. Pim eksenine paralel yük (itki yönü) — rijitlik ve temas başlangıcı buradan ölçülür.** Çatal mengenede, kanat
düzlemi yatay. Tırnak deliğinden ağırlık asın: {steps(tp['flap_steps_n'])} N ({grams(tp['flap_steps_n'])}). Her
adımda tırnak ile referans blok arasını ölçün ve yüksüz ölçümle farkını `deflection_mm` olarak yazın. Önce serbest
oynama alınır (kuvvet neredeyse sıfırken sehim oynama kadar olur); sonra dil bir yanağa dayanır ve sehim kuvvetle
doğru orantılı artar: bu kırılma noktası **temas başlangıcıdır**. Üç adımı üç kez tekrarlayın (`repeats`).
Beklenen ölçek milimetre düzeyindedir ve kumpasla ölçülebilir.{flap} En büyük adımda ({_tr(tp['flap_moment_at_max_nmm'], 0)}
N·mm) yanak kökünde elle hesap {_util(pred, 'pim eksenine paralel', 'cheek_root')}.

**3b. Stopa doğru yük.** Açık konumda, kanat düzlemi düşey ve stop yönü aşağı gelecek şekilde bağlayın; tırnak
deliğinden ağırlık asın: {steps(tp['stop_steps_n'])} N ({grams(tp['stop_steps_n'])}). En büyük adım pim çevresinde
{_tr(tp['stop_moment_at_max_nmm'], 0)} N·mm moment verir; modelde {_tr(ref['rpm'], 0)} dev/dk referans durumunda
merkezkaç kuvveti kanadı stopa {_tr(ref['seating_moment_nmm'], 0)} N·mm ile bastırır. Zayıf yer stop kuyruğunun dil
tablasından çıktığı köktür: en büyük adımda kök eğilmesi {_util(pred, 'stop', 'stop_tail_bending')}. Daha büyük
kuvvet uygulamayın. Her adımda dilin yerinde kalıp kalmadığını (`stop_held`) ve yük kalkınca geri gelip gelmediğini yazın.

**3a. Açıklık boyunca çekme** (merkezkaç yükünün yönü) — en son yapılır.

- Bağlamadan önce kıskaç deliği ile tırnak deliği arasını kumpasla ölçün.
- Çatalı kıskaç bloğundan mengeneye bağlayın (yanaklar ve kök mengenenin dışında kalmalı). Kancayı yük tırnağı
  deliğine takıp açıklık boyunca çekin.
- **Basılı pimle (`pin_type: basılı`):** {steps(tp['tension_steps_n'])} N, daha fazlası değil. Burada zayıf parça
  pimin kendisidir: en büyük adımda en ince basılı pimde eğilme
  {_util(pred, 'çekme ' + format(tp['tension_steps_n'][-1], 'g'), 'printed_pin_bending')}. Pim kırılırsa bu mafsalın değil
  **pimin** sonucudur: `damaged_part: pim` yazın ve durun.
- **Yalnız {_metal(pred)} mm metal pimle (`pin_type: metal`):** {steps(tp['tension_steps_metal_pin_n'])} N. Metal pim
  yoksa bu adımları atlayın. En büyük adımda dilde yatak basıncı
  {_util(pred, 'çekme ' + format(tp['tension_steps_metal_pin_n'][-1], 'g'), 'bearing_tongue')}.
- Her pim için en sonda parçayı mengeneden çıkarıp kıskaç deliği ile tırnak deliği arasını yeniden ölçün: ilk ölçümle
  farkı kalıcı uzamadır (`residual_mm`). {pull} Bu denemede ölçülen büyüklük esneme değil **kalıcı uzamadır**.
- Karşılaştırma: tam dış kanadın ({_tr(ref['outer_blade_mass_g'])} g) {_tr(ref['rpm'], 0)} dev/dk referans durumundaki
  merkezkaç kuvveti modelde {_tr(ref['cf_force_n'], 0)} N'dir. En büyük çekme adımının buna oranı
  %{100.0 * tp['largest_tension_over_reference']:.0f}: **bu deneme referans yüke ulaşmaz** ve bir devir için kanıt değildir.

## Soru 4: Hangi sonuç tasarımı reddeder?

| Ölçüt | Eşik | Eşiğin kaynağı |
|---|---|---|
| Hiçbir pim üç deliğe elle girmiyor | ret (delik yönü ve boyutu yeniden ele alınır) | — |
| Açık stop oturmuyor, geri yönde dönüyor veya 3b'de tutmuyor | ret | — |
| İleri katlanma | < {_tr(acc['fold_min_deg'], 0)}° ise ret | numunenin katı taraması eksi 5° pay |
| Toplam eksenel boşluk | > {_tr(acc['end_play_max_mm'])} mm ise yeniden tasarım | yuva boşluğu artı 0,4 mm pay |
| Çevrimlerden sonra boşluk artışı | > {_tr(acc['play_growth_max_mm'])} mm ise yeniden tasarım | seçilmiş değer |
| Çekmede kalıcı uzama | > {_tr(acc['tension_residual_max_mm'])} mm ise ret | seçilmiş değer |
| Çatalda veya dilde çatlak, katman ayrılması, yanak açılması | ret; yeri ve yükü yazın | — |
| Yalnız basılı pimin kırılması | mafsal reddedilmez; pim sonucu olarak kaydedilir | — |

Katlanma ve eksenel boşluk eşikleri modelden ve seçilmiş bir paydan gelir; diğer eşikler seçilmiş değerlerdir
(kumpas çözünürlüğünün birkaç katı). Hiçbiri bir standart değildir.

## Fotoğraflar

Açık konum (üstten ve alttan), en büyük katlanma, stop kuyruğu ve duvarı, pim ve klips, her yük denemesinden sonra
delik çevreleri ve yanak kökleri.

## Bu deneme neyi göstermez

{_not_evidence()}
"""


def form(d, spec, pred):
    pm = d.print_model
    blank = "\n".join("| " + " | ".join([str(k)] + [""] * 10) + " |" for k in range(1, 13))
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
| Hasar, aşınma, ses (yük denemeleri dışında) | |
| Ölçü aleti ve kuvvet ölçer çözünürlüğü | |
| Fotoğraflar | |

## Yük denemeleri (her deneme bir satır; `load_trials`)

Tür: çekme / stop / pim ekseni. Pim: basılı / metal. Pimi değiştirdiğinizde yeni satır açın.

| # | Tür | Pim türü | Pim Ø nominal [mm] | Pim Ø ölçülen [mm] | Kuvvet [N] | Kol [mm] | Tekrar | Sehim veya kalıcı uzama [mm] | Stop tuttu mu | Hasar (parça ve gözlem) |
|---|---|---|---|---|---|---|---|---|---|---|
{blank}
"""
