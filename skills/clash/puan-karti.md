# Clash puan kartı

Her hakem, bir maçtaki iki cevabı bu sayfaya göre puanlar. `clash.py` puanları toplama çevirir ve
toplamı yüksek olan bir üst tura geçer. Beraberlik yoktur.

## Ölçütler

Her ölçüt 0 ile 10 arasında puanlanır. Ağırlık, ölçütün 100 puanlık toplamdaki payıdır.

| ölçüt | anahtar | ağırlık | hakemin sorusu |
| --- | --- | --- | --- |
| Doğruluk | dogruluk | 30 | İçindeki her şey doğru ve çalışır mı? Yanlış iddia, bozuk mantık, hata yok mu? |
| Uygunluk | uygunluk | 25 | Görevin istediği her şeyi yapıyor mu? Sadece görev metnine göre ölçülür. |
| Dayanıklılık | dayaniklilik | 20 | Bu maçtaki saldırılarla nasıl başa çıktı? Çözüldü mü, haklı olarak savuşturuldu mu, hâlâ açık mı? |
| Uygulanabilirlik | uygulanabilirlik | 15 | Kişi boşlukları kendisi doldurmadan hemen harekete geçebilir mi? |
| Sadelik | sadelik | 10 | Her parça yerini hak ediyor mu? Uzunluğu doğru ve içinde yol bulmak kolay mı? |

Toplam = (dogruluk x 30 + uygunluk x 25 + dayaniklilik x 20 + uygulanabilirlik x 15 + sadelik x 10) / 10,
yani 0 ile 100 arasında bir sayı.

## Çapalar

Puanları yay. 7 güvenli varsayılan değildir; çapasında ne yazıyorsa onu ifade eder.

**Doğruluk**
- 10: kendin kontrol ettin ve yanlış bir şey bulamadın.
- 7: kişinin yapacağı şeyi değiştirmeyecek küçük kaymalar.
- 4: kişinin karşılaşacağı en az bir gerçek hata.
- 0-2: özünde yanlış ya da uygulanırsa zararlı.

**Uygunluk**
- 10: görevdeki her gereksinim tam olarak karşılanmış.
- 7: her gereksinime değinilmiş, biri zayıf kalmış.
- 4: görevde yazan bir gereksinim eksik.
- 0-2: başka bir soruyu cevaplıyor.

**Dayanıklılık**
- 10: bu maçtaki her saldırı çözülmüş ya da doğru şekilde savuşturulmuş ve düzeltmeler hiçbir şeyi bozmamış.
- 7: bir HAFİF saldırı hâlâ açık.
- 4: bir AĞIR saldırı hâlâ açık ya da bir düzeltme başka bir şeyi bozmuş.
- 0-2: bir KO saldırısı hâlâ açık.

Saldırı dosyası yoksa ya da ÇIKTI YOK diyorsa rakip hiçbir şey öne sürmemiştir: dayanıklılığı kendi
bulduğun sorunlara göre puanla.

**Uygulanabilirlik**
- 10: her kısmı hemen uygulanabilir.
- 7: neredeyse her yerde somut, bir iki yerde tahmin gerekiyor.
- 4: gerçek cevabın yerinde bolca "düşünülebilir", "emin olun", "duruma bağlı".
- 0-2: her göreve uyacak genel tavsiye.

**Sadelik**
- 10: dolgu yok, yapı nasıl kullanılacağını apaçık gösteriyor.
- 7: biraz dolgu ya da takip etmesi zor bir bölüm.
- 4: kişinin cevabı bulmak için kazması gerekiyor.
- 0-2: takip etmesi baştan sona zor.

## KO kuralı

`ko` alanını yalnızca kendin doğruladığın ve cevabı görev için yanlış ya da kullanılamaz kılan bir
kusur için işaretle: çalışamayacak kod, yanlış bir ana iddia, çiğnenmiş kesin bir kısıt, yanlış
sorunun cevaplanması. KO'lu bir cevap, toplamlar ne derse desin KO'suz bir cevabı asla yenemez. İkisi
de KO'luysa toplamlar karar verir.

## Eşitlik

Toplamlar tam eşitse açık saldırısı daha az olan kazanır. O da eşitse doğruluğu yüksek olan kazanır.
O da eşitse hakemin kendi seçimi geçerlidir ve gerekçesi yazılır.

## Ödüllendirilmeyenler

- **Uzunluk.** Her gereksinimi karşılayan sıkı bir cevap, aynı gereksinimleri karşılayan uzun bir
  cevabı yener.
- **Kendisi hakkındaki iddialar.** "Bu sağlam ve eksiksiz çözüm" puan getirmez. Gerçekten öyle mi,
  kontrol et.
- **"Düzeltildi" diyen bir karşılık.** Yeni cevaba bak ve gör.
- **Yöntem.** Hakemlere dövüşçülerin donanımı söylenmez ve tahmin etmeye çalışmamalıdırlar.
- **Hakemin kendi zevki**, görevin istemediği her yerde.
