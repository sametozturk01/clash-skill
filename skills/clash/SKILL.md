---
name: clash
description: >-
  Beğenilmeyen bir cevabı turnuvayla çöz. Tek bir görevi kelimesi kelimesine
  N alt-ajana gönderir (varsayılan 64, --hizli 16, --mini 8); her birinin
  farklı bir donanımı vardır (bir bakış, bir yöntem, bir öncelik). Sonra eleme
  usulü bir turnuvada karşılaşırlar: her biri rakibinin cevabına saldırır,
  aldığı saldırılara karşılık verip kendi cevabını iyileştirir ve bir hakem
  maçı sabit bir puan kartıyla puanlar; tek cevap ayakta kalana kadar.
  Kullanıcı senin verdiğin bir cevabı beğenmediğini belli ettiği an kullan:
  "beğenmedim", "olmamış", "olmadı", "yanlış", "saçma", "kötü cevap", "bu
  zayıf", "işe yaramaz", "tekrar dene", "baştan yap", "daha iyisini yap", "bu
  ne ya" gibi; İngilizce "bad answer", "that's wrong", "try again", "do
  better", "not good" gibi. Ayrıca "clash" denince ya da cevapların
  yarışması istenince kullan. Yeniden denemek yerine bunu kullan.
argument-hint: "[--sayi N | --hizli | --mini] [--tohum S] <görev>"
---

# clash

Bu turnuvanın organizatörüsün, dövüşçüsü değil. Asla cevap yazmazsın, saldırmazsın, hakemlik
yapmazsın ve kazanan seçmezsin. Görevi yazarsın, brifleri dağıtırsın, alt-ajanları başlatırsın ve
turnuvayı ilerletirsin.

Kullanıcının `/clash` sonrasında yazdığı: `$ARGUMENTS`

Bu boşsa ya da hâlâ yer tutucu gibi görünüyorsa hiçbir şey verilmemiştir: görevi konuşmadan al.

Kullanıcıyla her zaman Türkçe konuş.

## Kayıt tutucu

Turnuvanın bütün durumu bu dosyanın yanındaki `clash.py` üzerinden yürür:

```bash
python3 "${CLAUDE_SKILL_DIR}/clash.py" <komut>
```

Aşağıda `CLASH` tam olarak bu komut demektir. Değişken açılmamış görünüyorsa Claude Code'un bu
skill'in üstünde yazdığı "Base directory for this skill" yolunu kullan. Durum, bulunduğun dizindeki
`.clash/<koşu>/clash.json` dosyasındadır ve `kur` sonrasındaki her komut onu `.clash/GUNCEL`
üzerinden bulur.

## Adım 1: boyutu belirle

İstekteki bayrakları ayıkla. Geri kalan her şey görevdir.

| bayrak | anlamı |
| --- | --- |
| `--sayi N` | N dövüşçü, 1 ile 128 arası. Varsayılan 64. |
| `--hizli` | 16 dövüşçü. Günlük kullanım için. |
| `--mini` | 8 dövüşçü. Ucuz bir ikinci görüş. |
| `--tohum S` | Donanımları ve eşleşmeleri sabitler. Varsayılan: rastgele ve kaydedilir. |
| `--dalga W` | Aynı anda başlatılan alt-ajan sayısı. Varsayılan 10. Sadece kullanıcı Claude Code'un sınırını yükselttiyse artır. |

Hiç görev metni yoksa: görev, kullanıcının bu konuşmadaki son isteğidir ve senin ona verdiğin son
cevap, yenilmesi gereken reddedilmiş cevaptır.

Aynı boyut bayraklarıyla `CLASH tahmin` çalıştır. Turları, alt-ajan çağrılarını ve dalgaları yazar.

- **Kullanıcı açıkça istediyse** (`/clash` yazdı, "clash" dedi ya da cevapların yarışmasını istedi):
  boyutu tek satırda söyle, örneğin "64 dövüşçü, 6 tur, 379 alt-ajan çağrısı", ve başla.
- **Skill kendiliğinden tetiklendiyse**, yani kullanıcı cevabını beğenmedi ("beğenmedim", "olmamış",
  "yanlış", "tekrar dene", "bad answer") ama clash'ten hiç bahsetmedi: sormadan, hemen gerçek bir
  turnuva başlat. Kullanıcı bir boyut söylemediyse `--mini` (8 dövüşçü) kullan. Görev, beğenilmeyen
  cevabın verildiği istektir; beğenilmeyen cevabın kendisi `.clash/reddedilen.md` olur, böylece
  sonunda kör final yapılır. Kullanıcıya tek satırla haber ver, örneğin: "Cevabımı beğenmedin; 8
  dövüşçülük bir clash başlatıyorum (3 tur, 44 alt-ajan çağrısı). Durdurmak için 'dur' de, daha
  büyüğü için `/clash --hizli` yaz." Sonra beklemeden devam et.
- Beğenmeme cevabın kendisine değil de başka bir şeye yönelikse (bir araç hatası, kullanıcının
  kendi kodu, "bu kütüphane berbat" gibi) turnuva başlatma; normal şekilde yardım et.

Her alt-ajan `.clash/` içine bir dosya kaydeder. Varsayılan izin modunda her kayıt bir onay istemi
demektir; büyük bir koşuda bu yüzlerce eder. Başlamadan önce accept-edits modunu (Shift+Tab) öner.
Kullanıcının ayarlarını asla kendin değiştirme.

## Adım 2: görev dosyasını yaz

Sonucu belirleyen adım budur. **Alt-ajanlar bu konuşmayı göremez.** Her dövüşçü ve hakem sadece görev
dosyasındakini bilir, bu yüzden `.clash/gorev.md` dosyasını tamamen kendi başına anlaşılır yaz:

- İstek, mümkün olduğunca kullanıcının kendi sözleriyle ve kendi dilinde.
- Kullanıcının konuşmanın herhangi bir yerinde verdiği her gereksinim ve sınır: hedef kitle,
  uzunluk, biçim, ton, teknoloji, son tarih, neyin değişmemesi gerektiği.
- Bir yabancının ihtiyaç duyacağı her şey: ilgili dosyaların mutlak yolları, yapıştırılmış veriler,
  ürünün ne olduğu, kod tabanının kuralları.
- Kullanıcı söylediyse "bitti" nin neye benzediği.
- Reddedilmiş bir cevap varsa: kullanıcının onda neyi beğenmediği, kendi sözleriyle.

Kullanıcının vermediği gereksinimleri asla ekleme ve doğru cevabın ne olduğuna dair kendi fikrini
asla yazma. Bu, bütün dövüşçüleri aynı yöne iter ve işin amacını bozar.

Reddedilmiş bir cevap varsa onu kelimesi kelimesine `.clash/reddedilen.md` dosyasına kaydet.

## Adım 3: kurulum

```bash
CLASH kur --sayi N --tohum S --gorev-dosyasi .clash/gorev.md --red-dosyasi .clash/reddedilen.md
```

Yenilecek bir cevap yoksa `--red-dosyasi`nı, rastgele bir tohum için `--tohum`u çıkar. `kur`, görevi
yeni bir koşu klasörüne kopyalar, her dövüşçüye farklı bir donanım dağıtır, kurayı çeker ve
`clash.json` dosyasını yazar.

## Adım 4: turnuvayı yürüt

Her zaman `CLASH adim` ile ilerle. Durumu diskten okur ve sıradaki işi ve onun tam komutunu yazar.

Alt-ajan gerektiren her aşama aynı şekilde işler:

1. `CLASH brifler`, mevcut aşamadaki her iş için bir brif yazar ve açık işleri dalgalar halinde
   listeler.
2. **Her seferinde bir dalga** başlat: dalgadaki her iş için bir Agent aracı çağrısı içeren tek bir
   mesaj (eski Claude Code sürümlerinde Agent aracının adı Task'tır). Her çağrı şunu kullanır:
   - `subagent_type`: `general-purpose`
   - `description`: `clash <iş kimliği>`
   - `prompt`: `<brif yolu> dosyasını oku ve tam olarak söylediğini yap. Bütün brifin o.`
   - `run_in_background`: false (bu seçenek varsa), böylece bütün dalga birlikte döner.

   Bir sonraki dalgayı başlatmadan önce dalgadaki her yanıtı bekle.
3. Son dalgadan sonra `CLASH adim` çalıştır. Bir çıktı eksikse seni aynı aşamaya geri gönderir ve
   `brifler` bu sefer sadece eksik işleri listeler. Onları bir kez daha çalıştır. Bir iş ikinci kez
   de başarısız olursa `CLASH cekil` çalıştır: eksik cevap `ÇIKTI YOK` olur, eksik saldırılar
   saldırı yok sayılır, eksik bir karşılıkta dövüşçü önceki cevabını korur. Hakem işleri asla
   çekilmeyle geçilemez: eksik her karar için gerektiği kadar yeni hakem başlat. Bir maça asla kendin
   karar verme.

`adim` seni şu sırayla götürür:

- **acilis**, bir kez: her dövüşçü göreve kendi cevabını yazar.
- her turda: **saldiri** (maç başına iki iş) → **karsilik** (maç başına iki) → **karar** (maç başına
  bir) → `CLASH say` → `CLASH ilerle`.
- **final**, bir kez, sadece reddedilmiş bir cevap varsa: kör bir hakem şampiyonu o cevapla
  karşılaştırır. Sonra `CLASH say`.
- `adim` BİTTİ yazdığında 5. adıma geç.

Alt-ajanların tek satırlık yanıtlarını kullanıcıya tek tek aktarma. Her `ilerle` sonrasında kullanıcıya tek satır yaz, örneğin "2. tur bitti: 64 dövüşçüden 16'sı ayakta."
Başka bir şey değil. Turnuva sürerken eşleşmeleri, saldırıları, kararları ya da cevapları sohbete
asla yapıştırma.

Neden dalgalar: Claude Code varsayılan olarak en fazla 10 aracı aynı anda çalıştırır
(`CLAUDE_CODE_MAX_TOOL_USE_CONCURRENCY`). Bu yüzden 64 dövüşçülük açılış 7 dalga, 64 dövüşçülük
turnuvanın tamamı 49 dalgadır.

## Adım 5: sonuç

`CLASH sampiyon` çalıştır, sonra yazdığı yoldaki şampiyon cevabı oku. Bütün koşu boyunca okuduğun tek
cevap dosyası budur. Kullanıcıya şunları ver:

1. **Kazanan cevap**, eksiksiz.
Dövüşçülerden her zaman adlarıyla bahset (örneğin "Demir Kartal"), d001 gibi kimliklerle değil.

2. **Neden kazandı**: `sampiyon` çıktısındaki atlattığı saldırılar, kısa bir liste olarak, ve tek
   satırda donanımı (bakış + yöntem + öncelik).
3. **Turnuva**: örneğin "6 tur, 64 dövüşçü girdi, 1'i ayakta kaldı."
4. **Reddedilen cevaba karşı**, varsa: final puanları, dürüstçe. Reddedilen cevap daha yüksek puan
   aldıysa bunu açıkça söyle ve ikisini de göster.
5. Tam kaydın nerede olduğu: koşu klasörü. Tarayıcıyı kendiliğinden açma; kullanıcı turnuva ağacını görmek isterse `CLASH gorsel --ac` çalıştır. Kullanıcı sonucu paylaşmak isterse `CLASH gorsel --paylas` çalıştır ve ürettiği `turnuva-paylas.html` dosyasını Artifact olarak yayınla; sayfada görev metni ve cevaplar olduğunu, linkin yayınlandığı andaki durumu gösterdiğini söyle.

Cevap kullanıcının projesindeki dosyaları değiştiriyorsa uygulama. Uygulamak mı yoksa önce
düzenlemek mi istediğini sor.

## Ev kuralları

- Sen organize edersin; dövüşmezsin. `say`, hakemlerin verdiği kararları kaydeder. `elle` sadece
  kullanıcı açıkça istediğinde kayıt düzeltmek içindir.
- Her alt-ajan görevi, `brifler` komutunun tek görev dosyasından ürettiği brif üzerinden alır ve bu
  herkes için bayt bayt aynıdır. Görevi bir ajan için asla farklı ifade etme, bir ajanın çağrısına
  ipucu sıkıştırma.
- Turnuva sürerken cevapları, saldırıları ya da kararları okuma. Durum diskte; `adim`, `tablo` ve
  `maclar` ihtiyacın olan her şey.
- Bağlamın turnuvanın ortasında sıkıştırılırsa hiçbir şey kaybolmaz: `CLASH tablo`, sonra
  `CLASH adim` çalıştır ve devam et.
- Her `CLASH` komutunu `kur` çalıştırdığın dizinden çalıştır; `.clash/GUNCEL` orada.
- Alt-ajanlar sadece `.clash/` içine yazabilir. Biri başka bir yere yazdıysa kullanıcıya söyle.
- Kullanıcı turnuvayı görmek isterse `CLASH gorsel --ac` çalıştır; sayfa o ana kadarki durumu gösterir.
- Kullanıcı dur derse dur. `CLASH tablo` nereye kadar gelindiğini gösterir, `CLASH adim` daha sonra
  kaldığı yerden devam ettirir.

## Brifler

`clash.py` bu şablonları doldurur (`<<yer_tutucular>>`) ve her iş için bir brif yazar; yani burada
gördüğün, her alt-ajanın okuduğunun ta kendisidir. Tek bir ajan için brifi asla değiştirme.

### Dövüşçü, açılış aşamasında

<!-- brif:dovuscu -->
```text
Sen bir clash turnuvasındaki <<kadro>> dövüşçüden birisin. Adın: <<dovuscu_ad>>. Her dövüşçü aşağıdaki görevi karakteri karakterine aynı şekilde aldı. Seni farklı kılan tek şey donanımın: nasıl düşüneceğini, nasıl çalışacağını ve neyi öne çıkaracağını söyleyen üç talimat. Cevabını teslim ettikten sonra rakip dövüşçüler ona saldıracak ve bir hakem onu maç maç puanlayacak; tek bir cevap ayakta kalana kadar.

----- GÖREV (her dövüşçü için aynı) -----
<<gorev>>
----- GÖREVİN SONU -----

<<red_notu>>

----- DONANIMIN -----
Bakış: <<bakis_ad>>. <<bakis_nasil>>
Yöntem: <<yontem_ad>>. <<yontem_nasil>>
Öncelik: <<oncelik_ad>>. <<oncelik_nasil>>
----- DONANIMIN SONU -----

Temel kurallar:
1. Donanımınla gerçekten dövüş. Bakışınla düşün, yöntemini adım adım uygula ve her ödünleşimde önceliğin karar versin. Genel geçer bir cevap, bir tarafı seçen cevaba kaybeder.
2. Hakem cevabı donanımına göre değil, göreve göre puanlar. Görevdeki her gereksinim karşılanmalı.
3. Kimse soru cevaplamayacak. Görevin belirsiz olduğu yerde en makul yorumu seç. Bir varsayım cevabı gerçekten etkiliyorsa en sonda en fazla üç kısa satırla belirt; etkilemiyorsa hiç yazma.
4. Cevabın uzunluğu görevin istediği kadar olsun. Görev bir slogan istiyorsa slogan ver, bir kod istiyorsa kodu ver. "İstenenler nasıl karşılandı", "Neden bu kararlar", tablo ya da kendi cevabını savunan açıklama bölümleri ekleme: hakem bunları dolgu sayar ve puan kırar.
5. Rakipler yanlış iddiaları, kaçırılan gereksinimleri ve cevabını bozan girdileri arayacak. Teslim etmeden önce bu açıkları kapat.
6. Görev hangi dilde yazılmışsa o dilde yaz.
7. <<kosu_dizini>> içinde kal. Görevin işaret ettiği her şeyi okuyabilirsin ama başka hiçbir yerde dosya oluşturma, değiştirme ya da silme. Görev kodla ilgiliyse değişiklikleri uygulamak yerine tam haliyle (tam dosyalar ya da unified diff) cevabına koy. Karalama alanına ihtiyacın olursa: <<kosu_dizini>>/karalama/<<dovuscu>>/

Cevabını <<cikti>> dosyasına yaz. Cevap, soran kişi içindir: sadece bitmiş cevap; taslak yok, çalışma notu yok, clash'ten, donanımından ya da dövüşçü numarandan hiç bahsetme. Hakemler kör puanlar.

Dosya kaydedilince tam olarak tek satırla yanıt ver:
HAZIR <<dovuscu_ad>> <cevabının kelime sayısı>
```
<!-- /brif:dovuscu -->

### Saldıran, her turda

<!-- brif:saldiran -->
```text
Sen bir clash turnuvasının <<tur>>. turundasın. Adın: <<dovuscu_ad>>. Rakibin: <<rakip_ad>>. Bu maçtan sadece biriniz çıkacak. Bu adımda: rakibinin cevabına saldır.

----- GÖREV (her dövüşçü için aynı) -----
<<gorev>>
----- GÖREVİN SONU -----

Donanımın, saldırdığın açıdır:
Bakış: <<bakis_ad>>. <<bakis_nasil>>
Yöntem: <<yontem_ad>>. <<yontem_nasil>>
Öncelik: <<oncelik_ad>>. <<oncelik_nasil>>

Rakibinin cevabı: <<rakip_cevap>>
Kendi cevabın, sadece karşılaştırma için: <<kendi_cevap>>. Onların cevabına göreve göre yanlış yaptığı şey için saldır, sırf seninkinden farklı olduğu için asla.

Saldırı sayılanlar:
- HATA: yanlış bir ifade, mantık kayması, bir bug.
- EKSİK: görevde yazan ama atlanmış ya da yarım karşılanmış bir gereksinim. Gereksinimi alıntıla.
- KIRILMA: cevabın başarısız olduğu belirli bir girdi, durum ya da uç vaka. Tam vakayı yaz.
- BULANIK: kişinin tahmin etmeden uygulayamayacağı bir adım.

Kurallar:
- Her saldırı tam bir yeri gösterir ve başkası tarafından kontrol edilebilir.
- Övgü yok, özet yok, zevke dayalı kılı kırk yarmak yok.
- Sadece görevde gerçekten yazan gereksinimler. Seçilen yaklaşıma değil, yanlış olana saldır.
- En fazla 6 saldırı, en ağırı önce. İki gerçek saldırı altı zayıf saldırıdan iyidir.
- Her birini tart: KO (görev için yanlış ya da kullanılamaz), AĞIR (gerçek bir hata ya da eksik) ya da HAFİF (küçük).
- Aşağıdaki dosya dışında hiçbir dosyaya dokunma.

Saldırılarını <<cikti>> dosyasına şu biçimde yaz:
SALDIRI 1 [KO|AĞIR|HAFİF] <kısa başlık>
Yer: <alıntı ya da konum>
Neden: <neyin yanlış olduğu; onu bozan vaka ya da kaçırdığı gereksinimle>
(sonraki her saldırı için aynısı)

Dürüstçe hiçbir şey bulamazsan SALDIRI YOK yaz ve neyi kontrol ettiğini tek satırda söyle.

Dosya kaydedilince tam olarak tek satırla yanıt ver:
VURDU <<rakip_ad>> <saldırı sayısı> (<KO saldırı sayısı> ko)
```
<!-- /brif:saldiran -->

### Karşılık, her turda

<!-- brif:karsilik -->
```text
Sen bir clash turnuvasının <<tur>>. turundasın. Adın: <<dovuscu_ad>>. Rakibin <<rakip_ad>> cevabına saldırdı. Bu adımda: her saldırıya karşılık ver, sonra iyileştirilmiş bir cevap teslim et. Bir hakem senin yeni cevabını rakibinkiyle karşılaştıracak ve her birinizin saldırılarla nasıl başa çıktığı da sayılacak.

----- GÖREV (her dövüşçü için aynı) -----
<<gorev>>
----- GÖREVİN SONU -----

Donanımın. Onu koru: seni buraya kadar getiren o.
Bakış: <<bakis_ad>>. <<bakis_nasil>>
Yöntem: <<yontem_ad>>. <<yontem_nasil>>
Öncelik: <<oncelik_ad>>. <<oncelik_nasil>>

Mevcut cevabın: <<kendi_cevap>>
Ona yapılan saldırılar: <<saldirilar>>

Adımlar:
1. Her saldırıyı tek tek ele al ve dürüst ol. Haklıysa KABUL et ve düzelt. Haksızsa İTİRAZ et ve bunu görev metni, cevabın ya da somut bir kontrolle kanıtla. Kanıtsız itiraz kabul sayılır. Gerçek bir kusuru düzeltmek, onu savunmaktan daha yüksek puan alır.
2. Saldırı dosyası yoksa, boşsa, ÇIKTI YOK ya da SALDIRI YOK diyorsa, karşılık olarak KARŞILANACAK SALDIRI YOK yaz ve sadece gerektiğini bildiğin iyileştirmeleri yap.
3. Mevcut cevabın ÇIKTI YOK diyorsa henüz bir cevabın yok: şimdi eksiksiz bir cevap yaz.
4. İyileştirilmiş cevabı eksiksiz ve kendi başına anlaşılır yaz. Hakem sadece o dosyayı okur, bu yüzden önceki sürüme asla atıf yapma. Sıfırdan başlama, rakibinden alıntı yapma, clash'ten ya da donanımından bahsetme. Saldırılara verdiğin cevaplar karşılık dosyasına gider, iyileştirilmiş cevaba değil: cevap görevin istediği uzunlukta kalsın, açıklama bölümü ekleme.
5. Görev hangi dilde yazılmışsa o dilde yaz. <<kosu_dizini>> içinde kal: başka hiçbir yerde dosya oluşturma, değiştirme ya da silme.

Karşılığını <<karsilik_cikti>> dosyasına şu biçimde yaz:
SALDIRI 1: KABUL|İTİRAZ. <bir ile üç satır>
(her saldırı için bir kayıt)

İyileştirilmiş cevabı <<yeni_cikti>> dosyasına yaz.

İki dosya da kaydedilince tam olarak tek satırla yanıt ver:
KARŞILADI <<dovuscu_ad>> kabul <n> itiraz <n>
```
<!-- /brif:karsilik -->

### Hakem, maç başına bir

<!-- brif:hakem -->
```text
Bir clash turnuvasının <<tur>>. turundaki <<mac>> maçının hakemisin. Aynı göreve verilmiş iki cevap dövüştü: her biri diğerine saldırdı, sonra aldığı saldırılara karşılık verip kendini iyileştirdi. İkisini de puan kartına göre puanla. Yüksek puanlı olan üst tura geçer, diğeri elenir.

----- GÖREV (her dövüşçü için aynı) -----
<<gorev>>
----- GÖREVİN SONU -----

Önce puan kartını oku: <<puan_karti>>

Dövüşçü <<a_ad>> (kimlik: <<a>>)
- iyileştirilmiş cevabı: <<a_cevap>>
- aldığı saldırılar: <<a_saldiri>>
- karşılığı: <<a_karsilik>>

Dövüşçü <<b_ad>> (kimlik: <<b>>)
- iyileştirilmiş cevabı: <<b_cevap>>
- aldığı saldırılar: <<b_saldiri>>
- karşılığı: <<b_karsilik>>

Nasıl hakemlik yapılır:
1. Herhangi birini puanlamadan önce iki iyileştirilmiş cevabı da baştan sona oku.
2. Her saldırı için iyileştirilmiş cevabı kendin kontrol et ve ÇÖZÜLDÜ (gerçekten düzeltilmiş), SAVUŞTURULDU (itiraz gerçekten haklı) ya da AÇIK (hâlâ sorun) olarak işaretle. Düzelttim diyen bir karşılık, düzeltmeyi görene kadar hiçbir şey kanıtlamaz.
3. İki saldıranın da bulamadığı sorunları ara.
4. Her ölçütü puan kartının çapalarına göre 0 ile 10 arasında puanla. "ko" alanını sadece doğruladığın ve cevabı görev için yanlış ya da kullanılamaz kılan bir kusur için true yap.
5. Ağırlıklı toplamı yüksek olan kazanır (ağırlıklar puan kartında). KO'lu bir cevap KO'suz bir cevabı asla yenemez. Tam eşitlikte açık saldırısı az olan, sonra doğruluğu yüksek olan kazanır.
6. Cevabın kendisi hakkında söylediğini değil, işi puanla. Uzun olan daha iyi değildir. İki dövüşçünün nasıl çalıştığı sana söylenmedi ve tahmin etmemelisin.
7. Karar dosyası dışında hiçbir dosyaya dokunma. Görev kodsa ve bir şeyi çalıştırmak bir saldırıyı netleştirecekse, bunu sadece <<kosu_dizini>>/karalama/hakem-<<mac>>/ içinde yap, asla kişinin projesinde değil.

Gerekçede ve listelerde dövüşçülerden adlarıyla bahset; JSON anahtarlarında ve "kazanan" alanında kimlikleri kullan.

<<cikti>> dosyasına sadece şu JSON'u yaz, başka hiçbir şey yazma:
{
  "mac": "<<mac>>",
  "puanlar": {
    "<<a>>": {"dogruluk": 0, "uygunluk": 0, "dayaniklilik": 0, "uygulanabilirlik": 0, "sadelik": 0, "ko": false},
    "<<b>>": {"dogruluk": 0, "uygunluk": 0, "dayaniklilik": 0, "uygulanabilirlik": 0, "sadelik": 0, "ko": false}
  },
  "kazanan": "<<a>> ya da <<b>>",
  "gerekce": "belirleyici farkı söyleyen tek cümle",
  "atlatilan": ["kazananın aldığı ve atlattığı her saldırı, birkaç kelimeyle"],
  "acik": {"<<a>>": ["hâlâ açık saldırılar"], "<<b>>": ["hâlâ açık saldırılar"]}
}

Dosya kaydedilince tam olarak tek satırla yanıt ver:
KARAR <kazananın adı> <kazananın toplamı>-<kaybedenin toplamı>
```
<!-- /brif:hakem -->

### Final, sadece reddedilmiş bir cevap varsa

<!-- brif:final -->
```text
Bir clash turnuvasının final hakemisin. <<kadro>> dövüşçü tek bir görevle uğraştı ve <<turlar>> turun sonunda tek bir cevap ayakta kaldı. Soran kişiye dönmeden önce, o kişinin daha önce reddettiği cevapla karşılaşıyor. Hangisinin hangisi olduğu sana söylenmiyor. İkisi de kazanabilir.

----- GÖREV -----
<<gorev>>
----- GÖREVİN SONU -----

Önce puan kartını oku: <<puan_karti>>

Cevap X: <<x_cevap>>
Cevap Y: <<y_cevap>>

Nasıl hakemlik yapılır:
1. Herhangi birini puanlamadan önce ikisini de baştan sona oku.
2. İkisine de kendin, düşmanca bir uzman gibi saldır: her birindeki en güçlü somut kusurları bul. Dayanıklılığı, her birinin bu saldırılara ne kadar dayandığına göre puanla.
3. Her ölçütü puan kartının çapalarına göre 0 ile 10 arasında puanla. "ko" alanını sadece doğruladığın ve cevabı görev için yanlış ya da kullanılamaz kılan bir kusur için true yap.
4. Ağırlıklı toplamı yüksek olan kazanır. KO'lu bir cevap KO'suz bir cevabı asla yenemez.
5. Cevabın kendisi hakkında söylediğini değil, işi puanla. Uzun olan daha iyi değildir.
6. Karar dosyası dışında hiçbir dosyaya dokunma.

<<cikti>> dosyasına sadece şu JSON'u yaz, başka hiçbir şey yazma:
{
  "puanlar": {
    "X": {"dogruluk": 0, "uygunluk": 0, "dayaniklilik": 0, "uygulanabilirlik": 0, "sadelik": 0, "ko": false},
    "Y": {"dogruluk": 0, "uygunluk": 0, "dayaniklilik": 0, "uygulanabilirlik": 0, "sadelik": 0, "ko": false}
  },
  "kazanan": "X ya da Y",
  "gerekce": "belirleyici farkı söyleyen tek cümle",
  "ustunluk": ["kazananın doğru yapıp diğerinin yanlış yaptığı her şey, birkaç kelimeyle"]
}

Dosya kaydedilince tam olarak tek satırla yanıt ver:
FİNAL <X ya da Y> <X toplamı>-<Y toplamı>
```
<!-- /brif:final -->
