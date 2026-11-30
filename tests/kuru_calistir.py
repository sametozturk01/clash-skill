#!/usr/bin/env python3
"""Token harcamadan tam bir clash turnuvası çalıştırır.

Gerçek clash.py komutlarını sırayla çağırır; Claude alt-ajanlarının yerine
sahte cevaplar, sahte saldırılar ve rastgele hakem puanları yazar. Turnuvanın
nasıl aktığını görmek için kullan.

Kullanım:
    python3 tests/kuru_calistir.py                 # 8 dövüşçü
    python3 tests/kuru_calistir.py --sayi 16 --red # 16 dövüşçü + final
    python3 tests/kuru_calistir.py --tohum 42 --sessiz
"""

import argparse
import contextlib
import io
import json
import os
import random
import sys
import time

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(KOK, "skills", "clash"))

import clash  # noqa: E402


def calistir(*argv, goster=True):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        kod = clash.main(list(argv))
    if goster:
        print(f"\n$ clash.py {' '.join(argv)}")
        print(out.getvalue().rstrip())
    if kod != 0:
        raise SystemExit(f"komut başarısız: {' '.join(argv)}\n{out.getvalue()}")
    return out.getvalue()


SLOGANLAR = [
    ("Sabahın ilk yudumu, mahallenin en sıcak selamı.", "Kapıdan girdiğin an kokusu seni tanır."),
    ("Kahven hazır, sen de hazırsın.", "Gününü ilk fincanda başlat."),
    ("Çekirdekten fincana, aynı sokağın kahvesi.", "Burada herkes ismiyle karşılanır."),
    ("Yavaş demle, hızlı yaşa.", "Bir mola ver, gerisi bizde."),
    ("Her fincanda bir tanıdık yüz.", "Kahve bahane, sohbet şahane."),
    ("Taze kavrulmuş, yeni öğütülmüş, tam zamanında.", "Kahveyi beklemeye değer kılıyoruz."),
    ("İlk yudumda uyan, ikincisinde gülümse.", "Köşedeki kahveci, yanındaki dost."),
    ("Az şeker, bol muhabbet.", "Kahvenin en güzeli paylaşılanı."),
]
GEREKCELER = [
    "{k} iki satır sınırına uydu, rakip üç satıra taştı.",
    "{k} slogana dükkanın adını yerleştirdi, rakibin cevabı her kahveciye uyuyordu.",
    "{k} kabul ettiği iki saldırıyı gerçekten düzeltti, rakibin düzeltmesi yeni bir klişe getirdi.",
    "{k} akılda kalıcılıkta öne geçti; rakipte bir KO saldırısı açık kaldı.",
    "{k} sade ve okunur kaldı, rakip gereksiz açıklama ekledi.",
]
SALDIRILAR = [
    "İkinci satır klişe, her kahveciye uyuyor",
    "Görev iki satır istiyor, cevap üç satır",
    "Dükkanın mahalle havası hiç yansımıyor",
    "Kelime oyunu Türkçede zorlama duruyor",
    "Fiyat ya da kampanya iması görevde yok",
    "Okunduğunda ritim bozuk, akılda kalmıyor",
]


def sahte_cevap(durum, d):
    i = int(d[1:]) % len(SLOGANLAR)
    a, b = SLOGANLAR[i]
    return f"{a}\n{b}\n\nVarsayımlar: dükkan bir mahalle kahvecisi, slogan tabelada kullanılacak.\n"


def sahte_ajanlar(durum, asama, rng):
    """Bir dalgadaki alt-ajanların yerine geçer. Döndürdüğü satırlar ajanların tek satırlık yanıtlarıdır."""
    if asama == "final":
        clash.finali_hazirla(durum)
        clash.durumu_kaydet(durum)
    yanitlar = []
    for is_ in clash.eksik_isler(durum, clash.asama_isleri(durum, asama)):
        yollar = [clash.kosu_yolu(durum, c) for c in is_["ciktilar"]]
        if asama == "acilis":
            clash.metin_yaz(yollar[0], sahte_cevap(durum, is_["dovuscu"]))
            yanitlar.append(f"HAZIR {is_['dovuscu']} {rng.randint(80, 400)}")
        elif asama == "saldiri":
            _, m = clash.maci_bul(durum, is_["mac"])
            rakip = clash.rakibi(m, is_["dovuscu"])
            n = rng.randint(1, 5)
            ko = 1 if rng.random() < 0.15 else 0
            satirlar = []
            for i in range(1, n + 1):
                agirlik = "KO" if i <= ko else rng.choice(["AĞIR", "HAFİF"])
                satirlar.append(f"SALDIRI {i} [{agirlik}] {rng.choice(SALDIRILAR)}\nYer: ikinci satır\nNeden: örnek\n")
            clash.metin_yaz(yollar[0], "\n".join(satirlar))
            yanitlar.append(f"VURDU {rakip} {n} ({ko} ko)")
        elif asama == "karsilik":
            kabul = rng.randint(0, 3)
            clash.metin_yaz(yollar[0], "SALDIRI 1: KABUL. düzeltildi\n")
            onceki = clash.metin_oku(clash.kosu_yolu(durum, durum["guncel"][is_["dovuscu"]])) or ""
            clash.metin_yaz(yollar[1], onceki)
            yanitlar.append(f"KARŞILADI {is_['dovuscu']} kabul {kabul} itiraz {rng.randint(0, 2)}")
        else:
            if asama == "karar":
                _, m = clash.maci_bul(durum, is_["mac"])
                a, b = m["a"], m["b"]
            else:
                a, b = "X", "Y"
            puanlar = {x: dict({k: rng.randint(3, 10) for k in clash.AGIRLIKLAR}, ko=rng.random() < 0.05)
                       for x in (a, b)}
            ta, tb = clash.agirlikli_toplam(puanlar[a]), clash.agirlikli_toplam(puanlar[b])
            kazanan = a if ta >= tb else b
            govde = {"puanlar": puanlar, "kazanan": kazanan,
                     "gerekce": rng.choice(GEREKCELER).format(k="Bu cevap" if asama == "final" else kazanan),
                     "atlatilan": rng.sample(SALDIRILAR, 2),
                     "acik": {a: [], b: []}}
            if asama == "final":
                govde["ustunluk"] = govde.pop("atlatilan")
            clash.metin_yaz(yollar[0], json.dumps(govde, ensure_ascii=False, indent=2))
            if asama == "karar":
                yanitlar.append(f"KARAR {kazanan} {clash.bicim(max(ta, tb))}-{clash.bicim(min(ta, tb))}")
            else:
                yanitlar.append(f"FİNAL {kazanan} {clash.bicim(ta)}-{clash.bicim(tb)}")
    return yanitlar


def main():
    p = argparse.ArgumentParser(description="Token harcamadan clash kuru çalıştırması")
    p.add_argument("--sayi", type=int, default=8)
    p.add_argument("--tohum", type=int, default=7)
    p.add_argument("--red", action="store_true", help="reddedilmiş bir cevapla başla (final olur)")
    p.add_argument("--sessiz", action="store_true", help="sadece özet ve sonucu göster")
    p.add_argument("--ac", action="store_true", help="turnuva sayfasını tarayıcıda aç")
    p.add_argument("--canli", type=float, default=0, metavar="SN",
                   help="her adımdan sonra SN saniye bekle, sayfayı baştan açıp canlı izle (ör. 1.5)")
    args = p.parse_args()
    goster = not args.sessiz
    rng = random.Random(args.tohum)

    eski = os.getcwd()
    tmp = os.path.join(KOK, "deneme")
    import shutil
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    os.chdir(tmp)
    try:
        os.makedirs(".clash")
        clash.metin_yaz(".clash/gorev.md", "Bir kahve dükkanı için iki satırlık bir slogan yaz.\n")
        ek = []
        if args.red:
            clash.metin_yaz(".clash/reddedilen.md", "Kahve. İç.\n")
            ek = ["--red-dosyasi", ".clash/reddedilen.md"]
        calistir("tahmin", "--sayi", str(args.sayi), goster=goster)
        calistir("kur", "--sayi", str(args.sayi), "--tohum", str(args.tohum),
                 "--gorev-dosyasi", ".clash/gorev.md", *ek, goster=goster)
        durum = clash.durumu_yukle()
        durum["demo"] = True
        clash.durumu_kaydet(durum)
        calistir("maclar", goster=goster)
        if args.canli and args.ac:
            calistir("gorsel", "--ac")

        cagrilar = 0
        for _ in range(10000):
            durum = clash.durumu_yukle()
            ne, _, _ = clash.siradaki(durum)
            calistir("adim", goster=goster)
            if ne == "bitti":
                break
            if ne in ("say", "ilerle"):
                cikti = calistir(ne, goster=goster)
                if ne == "ilerle" and not goster:
                    print(cikti.splitlines()[0])
                continue
            if args.canli:
                time.sleep(args.canli)
            liste = calistir("brifler", goster=False)
            dalga_sayisi = sum(1 for s in liste.splitlines() if s.startswith("dalga "))
            yanitlar = sahte_ajanlar(clash.durumu_yukle(), ne, rng)
            cagrilar += len(yanitlar)
            calistir("adim", goster=False)  # sayfayı tazeler
            if args.canli:
                time.sleep(args.canli)
            if goster:
                print(f"\n$ clash.py brifler   -> {len(yanitlar)} brif, {dalga_sayisi} dalga")
                print(f"  [sahte alt-ajanlar {len(yanitlar)} iş yaptı, ilk yanıtlar:]")
                for y in yanitlar[:3]:
                    print(f"    {y}")
                if len(yanitlar) > 3:
                    print(f"    ... (+{len(yanitlar) - 3})")

        print(f"\n===== SONUÇ ({cagrilar} sahte alt-ajan çağrısı, 0 token) =====")
        calistir("sampiyon")
        if goster:
            calistir("tablo")
        calistir("gorsel", *(["--ac"] if (args.ac and not args.canli) else []))
        print(f"\nbütün dosyalar: {tmp}/.clash")
    finally:
        os.chdir(eski)


if __name__ == "__main__":
    main()
