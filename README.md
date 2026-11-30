# Clash

**Claude aynı kötü cevabı verip duruyorsa, 64 kopyasını ringe çıkar. Tek cevap ayakta kalır.**

Tek bir Claude Code skill'i. Ücretsiz, MIT lisanslı, üyelik yok, API anahtarı yok, bağlanacak bir şey
yok. Tamamen Türkçe.

Bir cevaptan memnun kalmadığında kullanırsın. Aynı şeyi tekrar tekrar sormak yerine `/clash` 64
alt-ajan başlatır ve hepsine kelimesi kelimesine aynı görevi verir. Her birinin farklı bir
**donanımı** vardır: bir bakış (nasıl düşüneceği), bir yöntem (nasıl çalışacağı) ve bir öncelik (neyi
öne çıkaracağı). Böylece her biri göreve başka bir yerden girer. Sonra eşleşirler: her biri
rakibinin cevabına saldırır, aldığı saldırılara karşılık verip kendi cevabını düzeltir, bağımsız bir
hakem de maçı yazılı bir puan kartıyla puanlar. Kaybeden elenir. 64 → 32 → 16 → 8 → 4 → 2 → 1.

Sonunda ayakta kalan tek cevabı, yol boyunca atlattığı saldırıları ve kaç tur sürdüğünü alırsın.
Turnuvayı da tarayıcıda canlı izlersin:

![Clash turnuva ağacı](docs/turnuva.png)

**Projene dokunmaz.** Bütün alt-ajanlar `.clash/` içinde çalışır. Kazanan cevap sana gelir, onu
kullanıp kullanmamak senin kararın.

## Kurulum

Bunu Claude'a yapıştır:

```
https://github.com/sametozturk01/clash-skill

Bu skill'i kur, sonra /clash'in çalıştığını kontrol et.
```

Ya da klasörü kendin kopyala:

```bash
git clone https://github.com/sametozturk01/clash-skill.git
cp -r clash-skill/skills/clash ~/.claude/skills/
```

Ya da plugin olarak:

```
/plugin marketplace add sametozturk01/clash-skill
/plugin install clash-skill@clash-skill
```

Plugin olarak kurulunca Claude Code komutu `/clash-skill:clash` diye adlandırır. Düz `/clash`
istiyorsan klasörü kopyala. Sadece tek bir proje için: aynı klasörü o projenin `.claude/skills/`
dizinine kopyala.

Gerekenler: Claude Code (alt-ajanları Agent aracıyla başlatır) ve Python 3.8 ya da üstü. pip ile
kurulacak bir şey yok.

## Kullanım

```
/clash
/clash --hizli açılış sayfamız için ana başlığı yaz
/clash --mini bu SQL migration canlı tabloda güvenle çalışır mı?
/clash --sayi 32 --tohum 7 tests/test_api.py içindeki kararsız testi düzelt
```

Tek başına `/clash`, son isteğini görev, beğenmediğin cevabı da yenilmesi gereken cevap olarak alır.

**Komut yazmana bile gerek yok.** Claude'un bir cevabını beğenmediğini söylediğin an ("beğenmedim",
"olmamış", "yanlış", "tekrar dene", "bad answer"...) Clash kendiliğinden devreye girer ve sormadan
8 dövüşçülük bir turnuva başlatır (`--mini`, 44 alt-ajan çağrısı). Beğenmediğin cevap finalde kör
olarak şampiyonla karşılaştırılır. Durdurmak için "dur" de; daha büyük bir turnuva için
`/clash --hizli` ya da `/clash --sayi 64` yaz.

| bayrak | ne yapar |
| --- | --- |
| `--sayi N` | N dövüşçü, 1 ile 128 arası. Varsayılan 64. |
| `--hizli` | 16 dövüşçü. Günlük kullanım için. |
| `--mini` | 8 dövüşçü. Ucuz bir ikinci görüş. |
| `--tohum S` | Aynı tohum, aynı donanımlar ve aynı eşleşmeler. Varsayılan rastgele, ve kaydedilir. |
| `--dalga W` | Aynı anda başlatılan alt-ajan sayısı. Varsayılan 10. Sadece Claude Code'un sınırını yükselttiysen artır. |

Görev hangi dilde yazılmışsa dövüşçüler o dilde cevap verir.

## Nasıl çalışır

1. **Açılış.** Her alt-ajan bayt bayt aynı görev metnini (bunu bir test kontrol eder) ve bir donanım
   alır. 16 bakış (ölüm öncesi analiz, yabancı göz, darboğaz, beş neden, kuşkucu, toleranslar,
   itiraz...), 10 yöntem (önce şartname, yürüyen iskelet, kırmızı kalem, stres tablosu, süre
   merdiveni...) ve 12 öncelik (yalın, kurşun geçirmez, acemi dostu, bugün teslim, dürüst
   sınırlar...) var: 1.920 farklı donanım. Kimseye aynısı düşmez.
2. **Kura.** Turnuva gerçek bir ağaçtır. Dövüşçü sayısı 2'nin kuvveti değilse bay'lerin hepsi 1.
   turda olur, sonraki turlar temizdir. 1. turdaki rakipler asla aynı bakışı kullanmaz.
3. **Saldırı.** Her taraf rakibinin cevabına kendi donanımının açısından saldırır: yanlış olan, kaçan
   gereksinim, cevabı bozan girdi, tahmin gerektiren adım. En fazla 6 saldırı; her biri **KO**,
   **AĞIR** ya da **HAFİF**.
4. **Karşılık.** Her taraf aldığı her saldırıyı kabul eder ya da kanıtla itiraz eder, sonra kabul
   ettiği her şeyi düzelterek cevabını yeniden yazar.
5. **Karar.** Ayrı bir hakem iki yeni cevabı okur, her saldırıyı kendisi kontrol eder ve
   [puan kartına](skills/clash/puan-karti.md) göre puanlar: doğruluk 30, uygunluk 25, dayanıklılık
   20, uygulanabilirlik 15, sadelik 10. Hakem donanımları hiç görmez. Hesabı `clash.py` yapar:
   toplamı yüksek olan geçer, doğrulanmış KO'su olan cevap KO'suz bir cevabı asla yenemez.
6. **Tekrar.** Kazananlar düzeltilmiş cevaplarıyla bir sonraki tura geçer.
7. **Sonuç.** Tek cevap kalır. Onu, atlattığı saldırıları, donanımını ve tur sayısını alırsın.
   Beğenmediğin bir cevaptan başladıysan, ikisi `X` ve `Y` diye kopyalanır ve son bir hakem hangisinin
   hangisi olduğunu bilmeden puanlar. Eski cevap kazansa bile sonucu sana olduğu gibi söyler.

Varsayılan 64 dövüşçü, `python3 skills/clash/clash.py tahmin` çıktısı:

```
     tur  giren   maç   bay  çağrı  dalga
  açılış     64     -     -     64      7
       1     64    32     -    160     18
       2     32    16     -     80     10
       3     16     8     -     40      5
       4      8     4     -     20      3
       5      4     2     -     10      3
       6      2     1     -      5      3
  toplam                       379     49

  her turdan sonra ayakta kalan: 64 -> 32 -> 16 -> 8 -> 4 -> 2 -> 1
```

Bütün turnuva tek bir JSON dosyasında yaşar ve onu `clash.py` yönetir. Ana Claude oturumu sadece
döngüyü yürütür, yüzlerce cevap dosyasını hiç okumaz: her alt-ajan işini diske yazıp tek satırlık bir
makbuzla döner. Konuşma yarıda sıkıştırılırsa `clash.py adim` dosyadan kaldığı yerden devam eder.

## Canlı izle, paylaş

`clash.py gorsel --ac` turnuva ağacını tarayıcıda açar. Turnuva sürerken sayfa birkaç saniyede bir
kendini yeniler; üstteki şerit hangi turda, hangi aşamada olunduğunu ve kaç işin bittiğini gösterir.
Bir maça tıklayınca iki tarafın donanımını, hakemin gerekçesini, atlatılan saldırıları ve kazananın
cevabını görürsün.

Bitince `clash.py gorsel --paylas` sayfanın paylaşılabilir sürümünü yazar. Claude'a "paylaş" demen
yeter; onu yayınlayıp linkini verir.

Token harcamadan görmek istersen, sahte alt-ajanlarla tam bir turnuva çalıştıran bir deneme var.
`--ac` ile sayfayı açar, maçlar oynandıkça dolduğunu izlersin:

```bash
python3 tests/kuru_calistir.py --sayi 16 --red --canli 1.5 --ac
```

## Maliyeti

Skill ücretsiz. Token'lar senin, ve 64 alt-ajan azımsanacak bir miktar değil. N dövüşçülük bir eleme
her zaman N - 1 maçtır ve her maç 5 alt-ajan çağrısıdır.

| dövüşçü | tur | alt-ajan çağrısı | 10'luk dalga |
| --- | --- | --- | --- |
| 128 | 7 | 763 | 88 |
| 64, varsayılan | 6 | 379 | 49 |
| 32 | 5 | 187 | 28 |
| 16, `--hizli` | 4 | 91 | 16 |
| 8, `--mini` | 3 | 43 | 10 |

Yenilecek bir eski cevap varsa bir çağrı daha ekle. Her çağrı görevi ve bir ya da iki cevabı okur,
yani görev büyüdükçe fatura da büyür. Günlük işler için `--hizli` ya da `--mini`, tam kadroyu gerçekten
önemli cevaplar için sakla. Skill başlamadan önce bu rakamları yazar;
`python3 skills/clash/clash.py tahmin --sayi N` her an yazdırır.

## Araç

`clash.py` sadece standart kütüphane kullanan bir Python betiği. Organizatörün hiçbir şeyi
kaçırmamasının sebebi o.

```bash
python3 clash.py tahmin --sayi 64                  # tur, çağrı, dalga. Hiçbir şey yazmaz
python3 clash.py kur --sayi 64 --tohum 7 --gorev-dosyasi gorev.md [--red-dosyasi eski.md]
python3 clash.py adim                              # şimdi ne yapılacak, tam komutuyla
python3 clash.py brifler                           # bu aşamanın briflerini yaz, işleri dalgalara böl
python3 clash.py cekil                             # iki kez düşen işleri doldur (hakemler hariç)
python3 clash.py maclar                            # bu turun maçları ve bay'leri
python3 clash.py say                               # hakem kararlarını kaydet
python3 clash.py ilerle                            # kaybedenleri ele, kazananları eşleştir
python3 clash.py tablo                             # tur tur ayakta kalanlar ve elenenler
python3 clash.py sampiyon                          # kazanan, atlattığı saldırılar, turlar
python3 clash.py gorsel --ac [--paylas]            # turnuva ağacını tarayıcıda aç / paylaşım sürümü
python3 clash.py donanim "Demir Kartal"            # bir dövüşçünün donanımı ve durumu
python3 clash.py elle t2-m03 d017 --gerekce "..."  # sonucu elle düzelt, sadece sen istersen
```

Testler, komut satırı üzerinden sahte alt-ajanlarla tam turnuvalar yürütür (64, bay'li ve finalli
100, tek sayılar, tek dövüşçü) ve hepsinin tam olarak bir şampiyonla bittiğini kontrol eder. Ayrıca
dağıtıcının garantilerini, puanlama kurallarını ve düşen işlerden kurtarmayı test eder:

```bash
python3 -m unittest discover -s tests -v
```

## İnce ayrıntılar

**"64 Claude" kullandığın modelin 64 alt-ajanı demek.** 64 farklı model değil. Onları farklı yapan
donanım. Dağıtıcı, kimsenin aynı donanımı almamasını ve her bakışın, yöntemin ve önceliğin
olabildiğince eşit dağıtılmasını garanti eder.

**Bir dövüşçü, donanımı artı cevap dosyasıdır.** Alt-ajanlar çağrılar arasında hiçbir şey hatırlamaz.
d017 3. turda saldırdığında bu, d017'nin donanımı ve son cevabı verilmiş yepyeni bir alt-ajandır.

**"En iyi cevap", her maçtan sağ çıkan cevap demek.** Hakemler de Claude ve bu repoda okuyup
değiştirebileceğin yazılı bir puan kartıyla puanlıyorlar. Elindeki, bu turnuvanın bulduğu en güçlü
cevap; doğru olduğunun ispatı değil. Atlattığı saldırıları bu yüzden gösteriyor, reddettiğin cevap
daha yüksek puan alırsa bunu bu yüzden açıkça söylüyor.

**64 alt-ajan aynı anda çalışmaz.** Claude Code varsayılan olarak en fazla 10 aracı birlikte
çalıştırır (`CLAUDE_CODE_MAX_TOOL_USE_CONCURRENCY`). Bu yüzden clash 10'luk dalgalarla ilerler:
açılış 7 dalga, 64 dövüşçülük turnuvanın tamamı 49 dalga, ve biraz sürer. Sınırı yükseltirsen
`--dalga` ile eşle.

**Dosya düzenlemeye izin vermezsen onay istemleri gelir.** Her alt-ajan `.clash/` içine dosya yazar
ve varsayılan izin modunda bu, dosya başına bir onay demek. Accept-edits modunda çalıştır
(Shift+Tab).

**Alt-ajanlar sohbetini göremez.** Skill kendi başına anlaşılır bir görev dosyası yazar ve 64 ajanın
bildiği tek şey odur. Bir gereksinim o dosyaya girmediyse 64'ü de kaçırır. Kontrol etmek istersen
`.clash/<koşu>/gorev.md`.

**Projeni asla düzenlemez.** Kod değişiklikleri kazanan cevabın içinde diff ya da tam dosya olarak
gelir. Uygulamak senin kararın, skill sana sorar.

**Aynı tohum, aynı donanımlar ve aynı eşleşmeler.** Aynı cevaplar değil: model deterministik değil.

**Kötü bir görevi düzeltmez.** Belirsiz görev girerse 64 farklı tonda belirsizlik çıkar.

## Dosyalar

```
skills/clash/SKILL.md          turnuvanın adımları ve her alt-ajana giden brif
skills/clash/clash.py          turnuva kayıt tutucusu, sadece standart kütüphane
skills/clash/donanimlar.json   16 bakış, 10 yöntem, 12 öncelik. İstediğin gibi düzenle
skills/clash/puan-karti.md     her hakemin puanladığı beş ölçüt
tests/test_clash.py            testler
tests/kuru_calistir.py         token harcamadan deneme turnuvası
docs/turnuva.png               README'deki görsel
```

## Yapan

Samet Öztürk, [github.com/sametozturk01](https://github.com/sametozturk01).

## Lisans

MIT. Al, değiştir, yayınla. Bkz. [LICENSE](LICENSE).
