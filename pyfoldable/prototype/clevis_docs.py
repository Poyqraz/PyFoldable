"""Turkish operator documents of the clevis/tongue short test joint (``clevis_kit.export_package``)."""
from __future__ import annotations

from . import printed_pin as pp

_tr = pp._tr


def _not_evidence(pred=None):
    printed = ("bu kit daha önce basılmadı" if not (pred or {}).get("issued_kit") else
               "bu parçalar için bildirilmiş bir baskı veya gözlem yoktur")
    return ("- Bu bir **elle denenen, basılı pimli kısa numunedir**. Gözlemleri yalnız bu kite aittir; bir tasarıma "
            "uygulanmaz.\n"
            "- Metal pimli montajın boşluğu, sürtünmesi, dayanımı veya izin verilen devri için kanıt **değildir**.\n"
            "- Onaylı motorlu çalışma zarfı **yoktur**. Motorla döndürmeyin.\n"
            "- Buradaki kuvvetler deneme adımlarıdır; çalışma onayı değildir. Yorulma denemesi bu paketin dışındadır.\n"
            f"- Önceki F1S ve F1S-R1 kitlerinin gözlemleri bu kite aktarılmaz; {printed}.\n"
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


def _same_parts(pred):
    """For a later protocol of an issued kit: the parts are the issued ones, said once and plainly."""
    old = pred.get("issued_kit")
    if not old:
        return ""
    return f"""
## Geometri değişmedi

Bu paket, daha önce yayımlanan `{old['folder']}` paketinin (kimlik `{old['kit_design_sha256'][:12]}`) **aynı
parçalarının** güncellenmiş deneme protokolüdür (protokol sürümü {pred['protocol_revision']}). Basılacak dosyaların
tümü ({len(old['geometry_files_identical'])} dosya: `3mf/`, `stl/`, `step/`) o paketteki dosyalarla **bayt bayt
aynıdır**. Önceki paketten dilimleme hazırlığı yapıldıysa veya parçalar basıldıysa yeniden basmak gerekmez; yalnız
deneme bu paketin protokolü ve formuyla yapılır. Değişenler: yük adımları, bağlama ve yerçekimi yönü, kayıt alanları
ve modelin her adım için kullanılan pime göre verdiği değerler. Kayıt bu paketin kimliğiyle tutulur.
"""


def start(d, spec, pred):
    g, f = pred["geometry"], pred["fold"]
    return f"""# {pred['kit_design_name']} çatal–dil kısa numunesi — önce beni okuyun

Bu paket, bağımsız mühendisin çatal–dil (clevis/tongue) mafsal fikrinden geliştirilen **{spec.name}** revizyonunun
kısa deneme numunesidir. İç kanat ucunda iki yanak (çatal), dış kanat kökünde yanakların arasına giren dil vardır;
ikisi tek pim üzerinde döner. İki kanat aynı düzlemdedir: basamak yoktur.

Bambu Studio'da açılıp dilimlenmedi; geometri ve talimat paketidir. Dilimlemeyi operatör kendi P1S
yapılandırmasıyla yapar.
{_same_parts(pred)}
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

{_not_evidence(pred)}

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
            + (" – ".join(_tr(x, 2) for x in cs['flap']['deflection_mm']) if isinstance(cs['flap']['deflection_mm'], list)
               else _tr(cs['flap']['deflection_mm'], 2)) + f" mm ({cs['flap']['note']})." if cs.get("flap") else
            " Bu yük için modelin temas çözümü pakete eklenmedi; ölçüm bu yüzden istenir.")
    fe_rows = [f"| {c['step']} | " + ("çözülmedi | — | — |" if c.get("run") is None else
                                      f"{_tr(c.get('demand_mpa', c.get('s1_mpa')), 1)} MPa | {c['label']} | %{100.0 * c['utilisation_with_safety_factor']:.0f} |")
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


# ------------------------------------------------------------------------------------------ protocol revision 2
CONTACT_TR = {"pin_tongue": "pim–dil deliği", "pin_cheek_pos": "pim–yanak deliği (klips tarafı)",
              "pin_cheek_neg": "pim–yanak deliği (baş tarafı)", "face_pos": "dil yüzü–yanak (klips tarafı)",
              "face_neg": "dil yüzü–yanak (baş tarafı)", "stop": "stop kuyruğu–duvar", "edge": "dil kenarı–çatal"}
TEST_NAMES = {"pim ekseni": "3c", "stop": "3b", "çekme": "3a"}


def _num(x):
    return f"{x:g}".replace(".", ",")


def _vector(c):
    return "(" + "; ".join(_num(round(v, 3)) for v in c["force_n"]) + ") N"


def _moved(c):
    """Tab displacement along the load per pin diameter, with the pins that have no run of their own named."""
    if c.get("run") is None:
        return "çözülmedi"
    rows = sorted(c["tab_along_load_mm"].items(), key=lambda kv: float(kv[0]))
    return "; ".join(f"Ø{_tr(float(k))}: {_tr(v, 2)}" for k, v in rows) + (
        "" if not c["pins_missing_mm"] else " (çözülmedi: " + ", ".join(f"Ø{_tr(x)}" for x in c["pins_missing_mm"]) + ")")


def _closed(c):
    if c.get("run") is None:
        return "—"
    sets = [set(v) for v in c["closed_contacts"].values()]
    both, some = set.intersection(*sets), set.union(*sets)
    text = ", ".join(CONTACT_TR.get(k, k) for k in sorted(both)) or "—"
    return text + ("" if some == both else "; bazı pimlerde ayrıca: " + ", ".join(CONTACT_TR.get(k, k) for k in sorted(some - both)))


def _governing(c):
    if c.get("run") is None:
        return "—"
    return f"{c['criterion_label']} {_tr(c['demand_mpa'], 1)} MPa, {c['label']} (%{100.0 * c['utilisation_with_safety_factor']:.0f})"


def _step_table(steps, test, pin_type):
    rows = [c for c in steps if c["test"] == test and c["pin_type"] == pin_type]
    if not rows:
        return ""
    arm = lambda c: "kol yok (yük hattı pimden geçer)" if c["arm_mm"] is None else (            # noqa: E731
        f"{_tr(c['arm_mm'], 1)} mm → {_tr(c['moment_nmm'], 1)} N·mm")
    body = "\n".join(f"| {_num(c['load_n'])} N | {_vector(c)} | {arm(c)} | {_moved(c)} | {_closed(c)} | {_governing(c)} |" for c in rows)
    return f"""
| Adım | Kuvvet vektörü (u; v; w) | Pime dik kol → moment | Model: tırnağın yük yönünde yer değiştirmesi [mm] | Modelde yük taşıyan temaslar | Modelde en yüksek oran ve yeri |
|---|---|---|---|---|---|
{body}
"""


def _curve(steps, test, dia):
    """(force, tab displacement) of the solved printed-pin steps of a test for one pin diameter, by rising force."""
    key = f"{dia:g}"
    return sorted((c["load_n"], c["tab_along_load_mm"][key]) for c in steps if c["test"] == test and c["pin_type"] == "basılı"
                  and c.get("run") is not None and key in c["tab_along_load_mm"])


def _hypothesis(pred, steps, test, low_n):
    """What the model expects between a low step and the largest one with the middle pin, and whether the reading
    can tell: the increment against the uncertainty of the difference of two readings."""
    pins = pred["pin_diameters_mm"]
    mid = pins[len(pins) // 2]
    curve = dict(_curve(steps, test, mid))
    top = max(curve) if curve else None
    sigma = pred["measurement"]["single_reading_uncertainty_mm"] * 2.0 ** 0.5
    if top is None or low_n not in curve or top == low_n:
        return ("Model bu aralık için bir artış vermiyor (ilgili adımların çözümü yok): ölçüm yine istenir, "
                "modelle karşılaştırma yapılmaz.")
    inc = curve[top] - curve[low_n]
    head = (f"Model (Ø{_tr(mid)} basılı pim): {_num(low_n)} N ile {_num(top)} N arasında tırnak {_tr(inc, 2)} mm daha yer değiştirir "
            f"(ortalama {_tr(inc / (top - low_n), 2)} mm/N). ")
    if abs(inc) < 3.0 * sigma:                                # too small to tell: no rejection rule is offered for it
        return (head + "Bu fark iki okumanın farkının belirsizliğinin (±" + _tr(sigma, 2) + " mm) üç katından küçüktür: **bu ölçü aletiyle "
                "modelden ayırt edilemez**. Bu aralıkta ölçüm modeli ne doğrular ne reddeder; yalnız büyüklük mertebesi yazılır.")
    return (head + f"İki okumanın farkının belirsizliği ±{_tr(sigma, 2)} mm alınmıştır; fark bunun üç katından büyüktür ve ölçülebilir. "
            "Ölçülen artış modelin yarısından küçük veya iki katından büyükse (seçilmiş bant) **modelin rijitliği** reddedilir; "
            "mafsal bu ölçüyle reddedilmez.")


def _pin_idle(steps, test):
    """A paragraph for a test in whose solved printed-pin steps no pin contact carries load in the model: the result
    then says nothing about the pin, and the operator should know which parts the reading does show."""
    rows = [c for c in steps if c["test"] == test and c["pin_type"] == "basılı" and c.get("run") is not None]
    if not rows or any(k.startswith("pin_") for c in rows for names in c["closed_contacts"].values() for k in names):
        return ""
    return ("\n\nModelde bu denemenin çözülen adımlarında **pim yük taşımaz**: dil yanak yüzlerine ve stopa dayanır. Bu yüzden modelin "
            "sonucu pimin çapına ve malzemesine bağlı değildir; ölçülen sehim yuva boşluğunu ve yanakların esnemesini gösterir. Bu, modelin "
            "ortalanmış başlangıç durumunun sonucudur: gerçek parçada pim bir deliğe dayanmış başlayabilir ve o zaman pim de yük alır.")


def _play_share(pred, steps):
    """What part of the model's tab displacement at the largest solved printed-pin pull is the take-up of the pin's
    clearance: the pin starts centred in all three holes, so the take-up equals the hole diameter minus the pin's."""
    rows = [c for c in steps if c["test"] == "çekme" and c["pin_type"] == "basılı" and c.get("run") is not None and c["tab_along_load_mm"]]
    if not rows:
        return "Model bu deneme için yer değiştirme vermiyor."
    c = max(rows, key=lambda c: c["load_n"])
    hole = pred["geometry"]["hole_diameter_mm"]
    moved = sorted(((float(k), u) for k, u in c["tab_along_load_mm"].items()))
    share = "çoğu" if all(hole - dia > 0.5 * u for dia, u in moved) else "bir kısmı"
    return (f"Modelde {_num(c['load_n'])} N'daki yer değiştirmenin {share} pim boşluğunun alınmasıdır, esneme değildir ("
            + "; ".join(f"Ø{_tr(dia)} pimle {_tr(u, 2)} mm'nin {_tr(hole - dia, 2)} mm'si" for dia, u in moved)
            + "; pim deliklerin ortasından başladığı için boşluk çap farkı kadardır).")


def _pin_effect(pred, cs):
    rows = cs.get("pin_material_effect") or []
    if not rows:
        return "karşılaştırma çözümü yoktur."
    name = lambda f: ("pim ekseni" if f[2] else "stop" if f[0] else "çekme")                       # noqa: E731
    return "; ".join(f"{name(r['force_n'])} {_num(round(max(abs(x) for x in r['force_n']), 2))} N, Ø{_tr(r['pin_mm'])}: basılı pimle "
                     f"{_tr(r['tab_printed_mm'], 2)} mm, aynı çapta çelik pimle {_tr(r['tab_steel_mm'], 2)} mm" for r in rows) + (
        " (aynı çapta çelik pim bir donanım değildir; yalnız pimin malzemesinin payını ayırır).")


def _retention(pred, steps):
    ret = pred["pin_retention"]
    rows = [c for c in steps if c.get("run") is not None and c.get("pin_axial_force_n") is not None and c["pin_type"] == "basılı"]
    if not rows:
        return "Modelde pimi eksen boyunca tutan kuvvet için çözüm yoktur; klipsin yerinde kalması yalnız gözlemle izlenir."
    F = max(c["pin_axial_force_n"] for c in rows)
    tests = ", ".join(sorted({c["test"] for c in rows}))
    area = 3.141592653589793 * ret["groove_root_mm"] ** 2 / 4.0
    return (f"Modelde pim bir ucundan eksen boyunca tutulur (baş ve klipsin yerine). Basılı pimle **çözülen** adımlarda ({tests}) bu tutucunun "
            f"taşıdığı en büyük eksenel kuvvet {_tr(F, 2)} N'dir. Bu kuvvet pimin en ince kesitinde (klips kanalı dibi, Ø"
            f"{_tr(ret['groove_root_mm'], 1)} mm) katmanlar arası {_tr(F / area, 2)} MPa çekme verir (beyan edilen değer "
            f"{_tr(ret['allowable_across_layers_mpa'], 0)} MPa). Aynı kuvvet klipsi kalınlığı boyunca keser: kanal çevresinin üçte "
            f"ikisi üzerinden {_tr(F / (2.0 / 3.0 * 3.141592653589793 * ret['clip_seat_mm'] * ret['clip_thickness_mm']), 2)} MPa kayma "
            "(elle hesap; kayma için beyan edilmiş değer yoktur, yalnız büyüklük). Klipsin kanaldan yana doğru çıkması ve başın yanağa oturması "
            "**modellenmedi**: her denemeden sonra klipsin kanalda durduğunu ve başın yanağa değdiğini gözle kontrol edip yazın.")


def protocol2(d, spec, pred):
    g, f, tp, acc = pred["geometry"], pred["fold"], pred["test_plan"], pred["acceptance"]
    ref, cs, fx = pred["reference_case"], pred.get("contact_solution") or {}, pred["fixture"]
    steps_fe = cs.get("steps") or []
    steps = lambda xs: " → ".join(_num(x) for x in xs)                         # noqa: E731
    grams = lambda xs: " → ".join(f"{1000.0 * x / 9.81:.0f} g" for x in xs)    # noqa: E731
    lever, pins = g["tab_lever_mm"], pred["pin_diameters_mm"]
    sigma = pred["measurement"]["single_reading_uncertainty_mm"]
    old = pred.get("issued_kit")
    named = lambda c: f"{c['test']} {_num(c['load_n'])} N, {c['pin_type']} pim"   # noqa: E731
    unsolved = [named(c) for c in steps_fe if c.get("run") is None]
    partial = [f"{named(c)} (" + ", ".join(f"Ø{_tr(x)}" for x in c["pins_missing_mm"]) + ")" for c in steps_fe
               if c.get("run") is not None and c["pins_missing_mm"]]
    frames = cs.get("print_frames") or {}
    al = cs.get("allowables_mpa") or {}
    allow = [_tr(al[k], 0) if k in al else "?" for k in ("in_plane", "across_layers")]
    axis ={0: "u (veter)", 1: "v (açıklık)", 2: "w (pim ekseni)"}
    layer = "; ".join(f"{name}: {axis[frames[k]['axis']]}" for k, name in (("clevis", "çatal"), ("tongue", "dil"), ("pin", "pim")) if k in frames)
    table = lambda test, pin: _step_table(steps_fe, test, pin) or "\nBu deneme için modelin temas çözümü pakete eklenmedi.\n"   # noqa: E731
    return f"""# {pred['kit_design_name']} çatal–dil numunesi — deneme protokolü (sürüm {pred['protocol_revision']})

Paket kimliği `{pred['kit_design_sha256'][:12]}`.{"" if not old else f" Parçalar `{old['folder']}` paketinin (kimlik `{old['kit_design_sha256'][:12]}`) parçalarıdır; **geometri değişmedi**, yalnız protokol ve model değerleri güncellendi."}

Deneme dört ayrı işi birbirinden ayırır. Her biri ayrı kaydedilir ve biri diğerinin yerine geçmez:

| İş | Bölüm | Ne öğrenilir |
|---|---|---|
| Uyum gözlemi | Soru 1 ve 2 | hangi pim giriyor, stop oturuyor mu, katlanma, boşluklar |
| Rijitlik ve temas karşılaştırması | 3c ve 3b, yükleme ve boşaltma okumaları | serbest oynama ile esneme ayrımı; modelin rijitliği |
| Kalıcı şekil değişimi | her yük denemesinin sonunda yüksüz okuma, 3a'da kalıcı uzama | yük kalkınca geri geliyor mu |
| Tahribatlı karakterizasyon | **bu protokolde yoktur** | kırılma yükü burada aranmaz; istenirse ayrı, tek kullanımlık bir deneme olarak planlanır |

Hiçbir sonuç çalışma onayı değildir. Yük adımları keşif adımlarıdır: varsayılan malzeme değerleriyle seçilmiştir,
güvenli olduğu **garanti edilmez**. Bir adımın modelde çözülmemiş olması o adımda hasar olacağını göstermez; yalnız
modelin o adım için bir şey söylemediğini gösterir.

Açı işareti: **+ ileri**, **− geri**; θ = 0 açık konum. Kuvvetler N, uzunluklar mm. Yönler menteşe çerçevesindedir:
**u** veter boyunca firar kenarına, **v** açıklık boyunca dışa (uca), **w** pim ekseni boyunca pim başından klipse.
Pim ekseni rotor miline göre {_tr(g['axis_tilt_deg'], 1)}° eğiktir; bu yüzden "kanat düzlemi" yerine aşağıda her
bağlama parçanın görünen yüzleriyle tarif edilir.

## Güvenlik ve durma koşulları

- Yük denemelerinde **koruyucu gözlük** takın. Basılı parça ve basılı pim uyarı vermeden kırılabilir; parça fırlayabilir.
- Kendinize doğru değil, yüzünüzden uzağa çekin. Çatalı mengeneye sıkıca bağlayın; elle tutmayın.
- **Durma koşulları:** ses, beyazlama, çatlak, katman ayrılması, klipsin yerinden oynaması, yükü kaldırınca geri
  gelmeyen şekil veya bir önceki adıma göre beklenmedik büyük sıçrama. Biri görülürse **o denemeyi durdurun**, yükü
  kaldırın, fotoğraf çekin ve yazın. Daha büyük adıma geçmeyin.
- Numuneyi motora bağlamayın, döndürmeyin.

## Gerekli aletler

- Kumpas (0,01 veya 0,02 mm; derinlik çubuğu olan), sentil takımı, açıölçer, gönye veya su terazisi.
- **Bilinen küçük ağırlıklar** ve ip: 3c ve 3b'de kuvvet asılarak uygulanır. 1 N ≈ 102 g; en küçük adım 0,1 N ≈ 10 g.
  1 g çözünürlüklü bir mutfak terazisiyle tartılmış ağırlıklar yeterlidir. **Kanca ve ipin kütlesini tartın**: adımın
  kütlesine dahildir (ör. kanca 3 g ise 10 g'lık adım için 7 g eklenir).
- El kantarı veya yay kantarı (çözünürlüğünü yazın) ve Ø3 mm kanca veya tel: yalnız çekme denemesi için.
- Mengene ve mengene üstüne konabilen düz bir referans blok (okuma için).
- İsteğe bağlı: {_metal(pred)} mm metal pim (silindirik pim veya matkap sapı). 3a'nın metal pimli adımları için gerekir;
  3b ve 3c istenirse metal pimle de tekrarlanabilir (ayrı yapılandırma, ayrı satır). Metal pim yoksa hiçbiri yapılmaz.

Tek okumanın belirsizliği ±{_tr(sigma, 2)} mm **alınmıştır** (seçilmiş değer; ölçülmüş değildir). Kendi
tekrarlarınızın yayılımı bundan büyükse onu yazın: karşılaştırma ona göre yapılır.

## Kayıt: her yük denemesi ayrı bir satırdır

`deneme_kaydi.json` içindeki `load_trials` listesine **her deneme (her tekrar ve her pim) için bir nesne** yazın.

| Alan | Ne yazılır |
|---|---|
| `test` | `çekme` (3a), `stop` (3b) veya `pim ekseni` (3c) |
| `pin_type` | `basılı` veya `metal`. Boş bırakılırsa donanım bilinmiyor sayılır ve basılı pim sınırı uygulanır |
| `pin_nominal_mm`, `pin_measured_mm` | pimin CAD çapı ve taşıma bölgesinde ölçülen çapı |
| `force_n` | o denemede uygulanan **en büyük** kuvvet (kanca ve ip dahil) |
| `lever_mm` | pim ekseninden kuvvetin uygulandığı noktaya, **kuvvete dik** uzaklık. Tırnak deliğinden asıldıysa {_tr(lever, 1)} mm. `stop` ve `pim ekseni` denemelerinde **yazılmalıdır**: değerlendirme kuvvete değil pim çevresindeki momente göre yapılır. `çekme` denemesinde yük hattı pimden geçer; kol yazılmaz |
| `off_axis_deg` | yük yönünün bu protokoldeki yönden sapması (derece; ölçülmediyse boş) |
| `fixture` | bağlama: hangi yüz yukarı bakıyordu, pim başı neredeydi, ağırlık mı kantar mı |
| `readings` | yükleme ve boşaltma noktaları: `[[kuvvet N, okuma mm], …]`, yapıldığı sırayla; ilk ve son satır yüksüz okuma |
| `deflection_mm` | `pim ekseni` denemesinde en büyük adımdaki okuma ile ilk yüksüz okumanın farkı |
| `residual_mm` | çekmeden sonra iki delik arası kalıcı uzama |
| `stop_held` | `stop` denemesinde stop yük altında tuttu mu |
| `damaged_part`, `damage` | hasar varsa hangi parça (`pim`, `dil`, `çatal`, `klips`) ve ne görüldü |

Protokolün dışında yapılmış bir deneme (daha büyük kuvvet, daha uzun kol, başka yön) **silinmez**: kayıtta uyarısıyla
kalır. Basılı pimle yapılan deneme metal pimle yapılmış gibi yazılmaz. Yalnız basılı pimin kırılması pimin sonucudur
(`damaged_part: pim`); dil veya yanak hasarı ayrı yazılır.

## Sıra

Soru 1 (montaj ve katlanma) → Soru 2 (boşluk) → 3c (pim eksenine paralel küçük yükler) → 3b (stopa doğru yük) → 3a
(çekme). Sıra küçük yükten büyüğe gider; çekme en sondadır çünkü pimi ve delikleri en çok o yükler. **Her yük
denemesinden önce ve sonra** aynı açılardan fotoğraf çekin (aşağıda "Fotoğraflar").

## Soru 1: Takılıyor, dönüyor, stopa oturuyor ve katlanıyor mu?

1. `MONTAJ.md` ile takın. Pimin hangi çeşit olduğunu ve geçmesini yazın.
2. Dili geri yönde çevirin: kuyruk duvara oturmalı (`open_stop_seats`). Kuyruk duvara sıfır boşlukla tasarlanmıştır;
   açık konuma gelirken hafif bir direnç olabilir. Zorlamayın, gördüğünüzü yazın.
3. Dili ileri yönde, zorlamadan çevirin. Durduğu açıyı açıölçerle ölçün (`fold_reached_deg`) ve neyin durdurduğunu
   yazın (`fold_limit_contact`).

Model (bu **kısa numunenin** katı taraması): açık konumda örtüşme {_tr(f['open_overlap_mm3'], 3)} mm³; ileri yönde
{_tr(f['clear_to_deg'], 1)}° serbest (yasa {_tr(f['law_travel_deg'], 0)}°), ilk temas {_tr(f['first_contact_deg'], 0)}°
civarında. Bu sayı numuneye aittir: tam rotorun katlanma sınırı ayrı hesaplanır, farklıdır ve numunenin katlanması
rotoru doğrulamaz. Gerçekte neyin sınırladığını siz yazın.

**Varsayım H1:** üç basılı pimden ({_pins(pred)} mm) en az biri üç deliğe elle girer, dil elle döner ve stop oturur.
**Reddeden sonuç:** hiçbir pimin girmemesi, dilin dönmemesi veya stopun oturmaması.

## Soru 2: Uyum ve boşluk ne, çevrimlerle değişiyor mu?

1. Yanak dışından dışına kalınlığı (pim hizasında), yuva genişliğini ve dil kalınlığını ölçün.
2. Toplam eksenel boşluğu sentille ölçün (`end_play_total_mm`).
3. Çatalı 3c'deki gibi bağlayın. Yük tırnağında, pim eksenine paralel serbest oynamayı ölçün (`rocking_at_tab_mm`):
   referans bloğu tırnağın altına koyun; tırnağı parmakla **yalnız dokunarak** önce aşağı, sonra yukarı sınırına alın
   ve iki konumda tırnak ile blok arasını ölçün. Fark toplam serbest oynamadır. Tırnak deliği pimden {_tr(lever, 1)} mm uzaktadır.
4. 50 kez açıp katlayın (`cycle_count`). 2 ve 3'ü tekrar ölçün (`end_play_after_mm`, `rocking_after_mm`).

Model (yalnız yuva boşluğundan): eksenel boşluk {_tr(g['end_play_total_mm'])} mm, tırnakta oynama
{_tr(g['rocking_at_tab_total_mm'])} mm. Pimin deliklerdeki boşluğu (delik Ø{_tr(g['hole_diameter_mm'])} mm; pime göre çapta
{" / ".join(_tr(g['hole_diameter_mm'] - p) for p in pins)} mm) ve yanakların esnemesi bu sayıya dahil değildir; ölçülen
oynama daha büyük çıkabilir.

## Soru 3: Yük altında nasıl davranıyor?

Modelin değerleri bu mafsalın temas çözümlerindendir ({cs.get('source', 'pakete eklenmedi')}): keşif malzeme
değerleri, ölçüm değildir. Her satır **o denemede kullanılan pimle** çözülmüştür; metal pimli çözüm basılı pimli
denemenin yerine konmaz. Modelde başlangıç durumu şudur: pim deliklerin ortasında, dil yuvanın ortasında, stop
kuyruğu duvara değiyor; yerçekimi yoktur. Bu yüzden modelin toplam yer değiştirmesi **serbest oynamanın alınmasını da
içerir** ve gerçek başlangıç konumuna bağlıdır; karşılaştırma için adımlar arasındaki **artış** kullanılır.
Gerilmeler katman yönüne göre verilir (katman yığılma ekseni: {layer or "çözüm dosyasında yok"}): katman düzleminde
çekme {allow[0]} MPa, katmanlar arası çekme {allow[1]} MPa beyan değerine oranlanır
(emniyet katsayısı {_tr(tp['safety_factor'], 0)} ile). Basınç ve katmanlar arası kayma için beyan edilmiş değer yoktur;
onlar yalnız büyüklük olarak raporlanır. Değerler düğüm tepe değerleridir, keskin köşelerde ağa bağlıdır.
{"" if not unsolved else chr(10) + "**Modelde çözümü olmayan adımlar:** " + "; ".join(unsolved) + ". Bu adımlar için model bir şey söylemez; daha dikkatli uygulayın." + chr(10)}{"" if not partial else chr(10) + "**Bazı pim çaplarıyla çözülmemiş adımlar:** " + "; ".join(partial) + "." + chr(10)}
Pimin kendi esnekliğinin ölçüme etkisi: {_pin_effect(pred, cs)}

Pim başı ve klips: {_retention(pred, steps_fe)}

### 3c. Pim eksenine paralel yük (rijitlik ve temas karşılaştırması)

**Bağlama:** {fx['tests']['pim ekseni']['hold']}. Yük tırnağının geniş yüzü yataydır (gönye veya su terazisiyle
kontrol edin). Yerçekimi ve asılan ağırlık **+w** yönündedir (pim başından klipse).

**Kendi ağırlığı:** dil parçası modelde {_tr(fx['tongue_part_mass_g'], 1)} g'dır (dolu kesit; gerçek parça daha
hafiftir) ve ağırlığı tırnak deliğinde {_tr(fx['own_weight_as_tab_force_n'], 2)} N'luk bir yüke eşdeğerdir
({_tr(fx['own_weight_moment_about_pin_nmm'], 1)} N·mm): en küçük adımın ({_num(tp['flap_steps_n'][0])} N)
%{100.0 * fx['own_weight_as_tab_force_n'] / tp['flap_steps_n'][0]:.0f}'i kadardır ve ihmal edilemez. Bu yüzden sıfır okuması
dil **kendi ağırlığıyla dururken** alınır ve ağırlık her adımda aynı yönde kalır.

1. Referans bloğu tırnağın altına koyun. Yüksüz iki okuma alın: tırnak kendi ağırlığıyla dururken (R0) ve parmakla
   yalnız dokunarak yukarı sınırına kaldırılmışken (Rüst). Farkı `note` alanına yazın: yerçekimi yönünde alınmış
   serbest oynamadır.
2. Tırnak deliğinden ağırlık asın: {steps(tp['flap_steps_n'])} N ({grams(tp['flap_steps_n'])}; kanca ve ip dahil).
   Her adımda 10 s bekleyin ve tırnak ile blok arasını okuyun.
3. Aynı adımlardan **geri inin** ve her adımda yine okuyun; en sonda yüksüz okuyun.
4. Tüm noktaları sırasıyla `readings` alanına yazın. Denemeyi üç kez tekrarlayın; her tekrar ayrı bir satırdır.

Okumalardan çıkarılanlar: (a) **serbest oynama** = yüksüz iki sınır arasındaki fark (Soru 2 ve R0 − Rüst); (b)
**esneme** = oynama alındıktan sonra okumanın kuvvetle doğrusal değişen kısmının eğimi; (c) **histerezis** = aynı
kuvvette yükleme ve boşaltma okumaları arasındaki fark; (d) **kalıcı değişim** = son yüksüz okuma eksi ilk yüksüz
okuma. Dilin bir yanağa dayandığı an bu ölçümle tek bir nokta olarak belirlenemez: yalnız eğimin hangi iki adım
arasında değiştiği yazılır.
{table("pim ekseni", "basılı")}
**Varsayım H2:** {_hypothesis(pred, steps_fe, "pim ekseni", 0.25)} En büyük adım pim çevresinde
{_tr(tp['flap_moment_at_max_nmm'], 1)} N·mm'dir; daha uzun bir koldan asılırsa aynı kuvvet bu momenti aşar ve kayıt uyarı alır.{_pin_idle(steps_fe, "pim ekseni")}

Metal pimle aynı yük ayrı bir yapılandırmadır (istenirse, ayrı satır olarak):
{table("pim ekseni", "metal")}
### 3b. Stopa doğru yük

**Bağlama:** {fx['tests']['stop']['hold']}. Yerçekimi ve asılan ağırlık **+u** yönündedir (firar kenarına): dili
stopa bastırır. Dilin kendi ağırlığı da aynı yöndedir ({_tr(fx['own_weight_moment_about_pin_nmm'], 1)} N·mm).

1. Referans bloğu tırnağın altına koyun; yüksüz okuyun (dil kendi ağırlığıyla stopa dayanmışken).
2. Tırnak deliğinden ağırlık asın: {steps(tp['stop_steps_n'])} N ({grams(tp['stop_steps_n'])}; kanca ve ip dahil).
   Her adımda 10 s bekleyin, okuyun; sonra aynı adımlardan geri inip okuyun; en sonda yüksüz okuyun (`readings`).
3. Her adımda dilin yerinde kalıp kalmadığını (`stop_held`) yazın. En büyük adım pim çevresinde
   {_tr(tp['stop_moment_at_max_nmm'], 0)} N·mm'dir; modelde {_tr(ref['rpm'], 0)} dev/dk referans durumunda merkezkaç
   kuvveti kanadı stopa {_tr(ref['seating_moment_nmm'], 0)} N·mm ile bastırır. Daha büyük kuvvet veya daha uzun kol kullanmayın.
{table("stop", "basılı")}
**Varsayım H3:** stop her adımda tutar ve yük kalkınca okuma ilk yüksüz okumaya ±{_tr(2.0 * sigma, 2)} mm içinde döner.
{_hypothesis(pred, steps_fe, "stop", 1.0)} **Reddeden sonuç (mafsal için):** stopun tutmaması, dilin geri yönde
dönmesi veya kalıcı değişim.

Metal pimle aynı yük ayrı bir yapılandırmadır:
{table("stop", "metal")}
### 3a. Açıklık boyunca çekme (en son)

**Bağlama:** {fx['tests']['çekme']['hold']}. Yük tırnak deliğinden, açıklık boyunca (+v) uygulanır; yük hattı pimden
geçer, bu yüzden bu denemede kol ve moment yoktur. Tırnak deliği pimin tam altında değilse (gönyeyle bakın) sapmayı
`off_axis_deg` alanına yazın: sapmış bir çekme pime yan kuvvet ve moment de verir ve kayıtta uyarı alır.

- Bağlamadan önce kıskaç deliği ile tırnak deliği arasını kumpasla ölçün.
- **Basılı pimle (`pin_type: basılı`):** {steps(tp['tension_steps_n'])} N, daha fazlası değil (asılı ağırlıkla
  {" → ".join(_tr(x / 9.81, 1) for x in tp['tension_steps_n'])} kg, veya el kantarıyla).
{table("çekme", "basılı")}
- **Yalnız {_metal(pred)} mm metal pimle (`pin_type: metal`):** {steps(tp['tension_steps_metal_pin_n'])} N. Metal pim
  yoksa bu adımları atlayın.
{table("çekme", "metal")}
- Her pim için en sonda parçayı mengeneden çıkarıp kıskaç deliği ile tırnak deliği arasını yeniden ölçün: ilk ölçümle
  farkı kalıcı uzamadır (`residual_mm`). {_play_share(pred, steps_fe)}
  Bu denemede ölçülen büyüklük esneme değil **kalıcı uzamadır**.
- Karşılaştırma: tam dış kanadın ({_tr(ref['outer_blade_mass_g'])} g) {_tr(ref['rpm'], 0)} dev/dk referans durumundaki
  merkezkaç kuvveti modelde {_tr(ref['cf_force_n'], 0)} N'dir. En büyük çekme adımının buna oranı
  %{100.0 * tp['largest_tension_over_reference']:.0f}: **bu deneme referans yüke ulaşmaz** ve bir devir için kanıt değildir.

**Varsayım H4:** basılı pimle {_num(tp['tension_steps_n'][-1])} N'a kadar kalıcı uzama {_tr(acc['tension_residual_max_mm'])} mm'yi
aşmaz ve ilk hasar belirtisi, modelin en yüksek oranı verdiği yerde görülür (tablonun son sütunu). **Reddeden sonuç:**
daha büyük kalıcı uzama veya çatalda ya da dilde çatlak. Yalnız basılı pimin kırılması pimin sonucudur ve ayrı yazılır.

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
| Ölçülen rijitlik modelin yarısından küçük veya iki katından büyük (yalnız H2 ve H3'te çözülmüş ve ölçülebilir bulunan aralıklarda) | model reddedilir, mafsal değil | seçilmiş bant |

Katlanma ve eksenel boşluk eşikleri modelden ve seçilmiş bir paydan gelir; diğer eşikler seçilmiş değerlerdir
(kumpas çözünürlüğünün birkaç katı). Hiçbiri bir standart değildir.

## Fotoğraflar

Denemelerden önce: açık konum (üstten ve alttan), en büyük katlanma, stop kuyruğu ve duvarı, pim ve klips. **Her yük
denemesinden önce ve sonra, aynı açılardan:** delik çevreleri, yanak kökleri, stop kuyruğu kökü, pim (taşıma bölgesi
ve klips kanalı) ve bağlamanın tamamı (hangi yüzün yukarı baktığı görünecek şekilde).

## Bu deneme neyi göstermez

{_not_evidence(pred)}
"""


def form2(d, spec, pred):
    pm, tp = d.print_model, pred["test_plan"]
    updown = lambda xs: [0.0, *xs, *list(xs)[-2::-1], 0.0]                      # noqa: E731
    grid = lambda xs: "\n".join(f"| {k + 1} | {_num(x)} | " + ("yükleme" if k <= len(xs) else "boşaltma") + " | | | |"   # noqa: E731
                                for k, x in enumerate(updown(xs)))
    blank = "\n".join("| " + " | ".join([str(k)] + [""] * 12) + " |" for k in range(1, 13))
    return f"""# Baskı ve deneme kaydı — {pred['kit_design_name']} çatal–dil numunesi (paket {pred['kit_design_sha256'][:12]}, protokol sürümü {pred['protocol_revision']})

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
| Çatalın ve dilin baskı yönü | kenarı üzerinde, hücum kenarı yüzü tablada | |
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
| Ölçü aleti, terazi ve kuvvet ölçer çözünürlüğü | |
| Kanca ve ipin kütlesi [g] | |
| Fotoğraflar (her yük denemesinden önce ve sonra) | |

## Yük denemeleri (her deneme bir satır; `load_trials`)

Tür: çekme / stop / pim ekseni. Pim: basılı / metal. Pimi değiştirdiğinizde ve her tekrarda yeni satır açın. Kol:
pim ekseninden kuvvetin uygulandığı noktaya, kuvvete dik uzaklık (çekmede boş).

| # | Tür | Pim türü | Pim Ø nominal [mm] | Pim Ø ölçülen [mm] | En büyük kuvvet [N] | Kol [mm] | Yön sapması [°] | Bağlama (yukarı bakan yüz, pim başı) | Sehim veya kalıcı uzama [mm] | Stop tuttu mu | Klips yerinde mi | Hasar (parça ve gözlem) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
{blank}

## Okuma sayfası: 3c, pim eksenine paralel yük (`readings`)

Okuma: tırnak ile referans blok arası [mm]. Yüksüz üst sınır okuması (Rüst): ______ mm.

| Nokta | Kuvvet [N] (kanca ve ip dahil) | Yön | Tekrar 1 | Tekrar 2 | Tekrar 3 |
|---|---|---|---|---|---|
{grid(tp['flap_steps_n'])}

## Okuma sayfası: 3b, stopa doğru yük (`readings`)

| Nokta | Kuvvet [N] (kanca ve ip dahil) | Yön | Tekrar 1 | Tekrar 2 | Tekrar 3 |
|---|---|---|---|---|---|
{grid(tp['stop_steps_n'])}

## Okuma sayfası: 3a, çekme

| Pim (tür ve Ø) | Delikler arası, önce [mm] | Uygulanan adımlar [N] | Delikler arası, sonra [mm] | Kalıcı uzama [mm] | Gözlem |
|---|---|---|---|---|---|
| | | | | | |
| | | | | | |
| | | | | | |
"""
