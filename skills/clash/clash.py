#!/usr/bin/env python3
"""clash.py: /clash skill'inin kayıt tutucusu.

Eleme usulü bir turnuvanın tamamını tek bir JSON dosyasında tutar: donanımları
dağıtır, kurayı çeker, her alt-ajan brifini yazar, hakem kararlarını okur ve
turnuvayı ilerletir. Turnuvayı yöneten Claude oturumu sadece bu komutları
çalıştırır; turnuvayı aklında tutmak zorunda kalmaz.

Sadece standart kütüphane. Python 3.8 ya da üstü.
"""

import argparse
import itertools
import json
import math
import os
import random
import re
import sys
import time

BURASI = os.path.dirname(os.path.abspath(__file__))
DONANIM_YOLU = os.path.join(BURASI, "donanimlar.json")
SKILL_YOLU = os.path.join(BURASI, "SKILL.md")
PUAN_KARTI_YOLU = os.path.join(BURASI, "puan-karti.md")

KOK = ".clash"
ISARETCI = "GUNCEL"
DURUM_DOSYASI = "clash.json"

VARSAYILAN_SAYI = 64
HIZLI_SAYI = 16
MINI_SAYI = 8
EN_FAZLA = 128
VARSAYILAN_DALGA = 10

EKSENLER = ("bakislar", "yontemler", "oncelikler")
EKSEN_ANAHTARI = {"bakislar": "bakis", "yontemler": "yontem", "oncelikler": "oncelik"}
EKSEN_ETIKETI = {"bakis": "Bakış", "yontem": "Yöntem", "oncelik": "Öncelik"}
AGIRLIKLAR = {"dogruluk": 30, "uygunluk": 25, "dayaniklilik": 20, "uygulanabilirlik": 15, "sadelik": 10}
CIKTI_YOK = "ÇIKTI YOK"
TUR_ASAMALARI = ("saldiri", "karsilik", "karar")
SABLONLAR = ("dovuscu", "saldiran", "karsilik", "hakem", "final")
MAC_BASINA_CAGRI = 5  # iki saldırı, iki karşılık, bir hakem


class ClashHatasi(Exception):
    """Kullanıcının ya da organizatörün düzeltebileceği bir sorun. İz dökümü olmadan yazılır."""


# ----------------------------------------------------------------------------
# donanımlar ve dağıtıcı
# ----------------------------------------------------------------------------

def donanimlari_yukle(yol=DONANIM_YOLU):
    with open(yol, encoding="utf-8") as fh:
        veri = json.load(fh)
    for eksen in EKSENLER:
        ogeler = veri.get(eksen)
        if not isinstance(ogeler, list) or not ogeler:
            raise ClashHatasi(f"donanimlar.json: '{eksen}' boş olmayan bir liste olmalı")
        gorulen = set()
        for oge in ogeler:
            for anahtar in ("id", "ad", "nasil"):
                if not isinstance(oge.get(anahtar), str) or not oge[anahtar].strip():
                    raise ClashHatasi(f"donanimlar.json: '{eksen}' içindeki her kaydın boş olmayan bir '{anahtar}' alanı olmalı")
            if oge["id"] in gorulen:
                raise ClashHatasi(f"donanimlar.json: '{eksen}' içinde tekrarlanan id '{oge['id']}'")
            gorulen.add(oge["id"])
    return veri


def donanim_uzayi(veri):
    toplam = 1
    for eksen in EKSENLER:
        toplam *= len(veri[eksen])
    return toplam


def bul(veri, eksen, oge_id):
    for oge in veri[eksen]:
        if oge["id"] == oge_id:
            return oge
    raise ClashHatasi(f"donanimlar.json içinde artık '{oge_id}' adlı bir {EKSEN_ANAHTARI[eksen]} yok")


def dagit(n, tohum, veri):
    """n donanım dağıtır: hiçbiri aynı değil, her liste olabildiğince eşit kullanılır.

    Açgözlü seçim: her seçim en az kullanılan bakış, yöntem ve öncelikten
    yapılır; bunlar arasında daha önce dağıtılmış donanımlarla en az parça
    çifti paylaşan kombinasyon tercih edilir. Eşitlikleri tohum bozar.
    """
    uzay = donanim_uzayi(veri)
    if not 1 <= n <= uzay:
        raise ClashHatasi(f"1 ile {uzay} arasında donanım dağıtılabilir, {n} değil")
    rng = random.Random(f"clash-dagit:{tohum}")
    kimlikler = []
    for eksen in EKSENLER:
        liste = [oge["id"] for oge in veri[eksen]]
        rng.shuffle(liste)
        kimlikler.append(liste)
    kullanim = [dict.fromkeys(liste, 0) for liste in kimlikler]
    ciftler = ((0, 1), (0, 2), (1, 2))
    cift_kullanim = [dict() for _ in ciftler]
    alinan = set()
    kartlar = []
    for _ in range(n):
        en_az = []
        for k in range(3):
            alt = min(kullanim[k].values())
            en_az.append([x for x in kimlikler[k] if kullanim[k][x] == alt])
        adaylar = [c for c in itertools.product(*en_az) if c not in alinan]
        gevsek = not adaylar
        if gevsek:
            adaylar = [c for c in itertools.product(*kimlikler) if c not in alinan]
        en_iyi, en_iyi_anahtar = None, None
        for c in adaylar:
            sapma = sum(1 for k in range(3) if c[k] not in en_az[k]) if gevsek else 0
            ortusme = sum(cift_kullanim[p].get((c[i], c[j]), 0) for p, (i, j) in enumerate(ciftler))
            anahtar = (sapma, ortusme, rng.random())
            if en_iyi_anahtar is None or anahtar < en_iyi_anahtar:
                en_iyi, en_iyi_anahtar = c, anahtar
        alinan.add(en_iyi)
        for k in range(3):
            kullanim[k][en_iyi[k]] += 1
        for p, (i, j) in enumerate(ciftler):
            cift_kullanim[p][(en_iyi[i], en_iyi[j])] = cift_kullanim[p].get((en_iyi[i], en_iyi[j]), 0) + 1
        kartlar.append({"bakis": en_iyi[0], "yontem": en_iyi[1], "oncelik": en_iyi[2]})
    return kartlar


SIFATLAR = ("Demir", "Çelik", "Kara", "Ak", "Kızıl", "Gök", "Sessiz", "Deli",
            "Yaman", "Çevik", "Bilge", "Kurnaz", "Yıldız", "Fırtına", "Gece", "Ateş")
HAYVANLAR = ("Kartal", "Kurt", "Aslan", "Şahin", "Pars", "Boğa", "Tilki", "Doğan")


def dovuscu_adlari(kimlikler, tohum):
    """Her dövüşçüye akılda kalan, benzersiz bir ad verir (16 x 8 = 128 ad)."""
    adlar = [f"{s} {h}" for s in SIFATLAR for h in HAYVANLAR]
    if len(kimlikler) > len(adlar):
        raise ClashHatasi(f"en fazla {len(adlar)} dövüşçüye ad verilebilir")
    random.Random(f"clash-ad:{tohum}").shuffle(adlar)
    return dict(zip(kimlikler, adlar))


def ad(durum, d):
    """Kullanıcıya gösterilen ad; ad yoksa (eski koşular) kimliğin kendisi."""
    return (durum.get("adlar") or {}).get(d, d)


KALIN, INCE, YUVARLAK = set("aıou"), set("eiöü"), set("ouöü")
SERT = set("çfhkpsşt")


def ek_uydur(isim, ek):
    """Bir ismin arkasına gelen hâl ekini Türkçe ünlü ve ünsüz uyumuna göre düzeltir."""
    unluler = [c for c in isim.lower() if c in KALIN | INCE]
    son = unluler[-1] if unluler else "e"
    kalin, yuvarlak = son in KALIN, son in YUVARLAK
    unluyle_biter = isim[-1].lower() in KALIN | INCE
    dort = ("u" if yuvarlak else "ı") if kalin else ("ü" if yuvarlak else "i")
    iki = "a" if kalin else "e"
    d = "t" if isim[-1].lower() in SERT else "d"
    govde = ek.lower().lstrip("ny")
    if govde in ("in", "ın", "un", "ün"):
        return ("n" if unluyle_biter else "") + dort + "n"
    if govde in ("i", "ı", "u", "ü"):
        return ("y" if unluyle_biter else "") + dort
    if govde in ("e", "a"):
        return ("y" if unluyle_biter else "") + iki
    if govde in ("de", "da", "te", "ta"):
        return d + iki
    if govde in ("den", "dan", "ten", "tan"):
        return d + iki + "n"
    if govde in ("le", "la"):
        return ("y" if unluyle_biter else "") + "l" + iki
    return ek


def adlari_yerlestir(durum, metin):
    """Hakem metinlerindeki d003 gibi kimlikleri adlarla değiştirir, ekleri de uydurur."""
    if not metin:
        return metin

    def degistir(m):
        isim = ad(durum, m.group(1))
        return isim + ("'" + ek_uydur(isim, m.group(2)) if m.group(2) else "")

    return re.sub(r"\b(d\d{3,})\b(?:['’](\w+))?", degistir, str(metin))


def dovuscu_kimlikleri(n):
    genislik = max(3, len(str(n)))
    return [f"d{i:0{genislik}d}" for i in range(1, n + 1)]


# ----------------------------------------------------------------------------
# turnuva ağacı
# ----------------------------------------------------------------------------

def agac_boyu(n):
    return 1 if n <= 1 else 1 << (n - 1).bit_length()


def tur_tablosu(n):
    """n dövüşçülük bir clash'in her turu için [(giren, maç, bay)]."""
    if n <= 1:
        return []
    boy = agac_boyu(n)
    satirlar = [(n, n - boy // 2, boy - n)]
    ayakta = boy // 2
    while ayakta > 1:
        satirlar.append((ayakta, ayakta // 2, 0))
        ayakta //= 2
    return satirlar


def maclar_olustur(tur, birimler):
    genislik = max(2, len(str(len(birimler))))
    cikti = []
    for i, (a, b) in enumerate(birimler, 1):
        m = {"id": f"t{tur}-m{i:0{genislik}d}", "a": a, "b": b, "kazanan": None, "kaynak": None}
        if b is None:
            m["kazanan"], m["kaynak"] = a, "bay"
        cikti.append(m)
    return cikti


def ilk_turu_cek(donanimlar, tohum):
    """Bay'ler sadece 1. turda olur, böylece sonraki her tur temiz bir 2'nin kuvvetidir.

    1. turdaki rakipler mümkünse donanımlarının hiçbir parçasını paylaşmaz,
    en azından farklı bakışlar kullanır.
    """
    rng = random.Random(f"clash-kura:{tohum}")
    kimlikler = list(donanimlar)
    n = len(kimlikler)
    if n < 2:
        return []
    bay_sayisi = agac_boyu(n) - n
    sira = kimlikler[:]
    rng.shuffle(sira)
    baylar, havuz = sira[:bay_sayisi], sira[bay_sayisi:]

    def hic_ortak_yok(x, y):
        return all(donanimlar[x][k] != donanimlar[y][k] for k in ("bakis", "yontem", "oncelik"))

    def baska_bakis(x, y):
        return donanimlar[x]["bakis"] != donanimlar[y]["bakis"]

    birimler = []
    while havuz:
        a = havuz.pop(0)
        secim = 0
        for sinama in (hic_ortak_yok, baska_bakis):
            isabet = next((k for k, b in enumerate(havuz) if sinama(a, b)), None)
            if isabet is not None:
                secim = isabet
                break
        birimler.append((a, havuz.pop(secim)))
    birimler += [(x, None) for x in baylar]
    rng.shuffle(birimler)
    return maclar_olustur(1, birimler)


# ----------------------------------------------------------------------------
# dosya düzeni (koşu klasörüne göre)
# ----------------------------------------------------------------------------

def yol_cevap(d):
    return f"dovusculer/{d}/cevap.md"


def yol_saldiri(tur, mac, yapan):
    return f"tur{tur}/{mac}/saldiri-{yapan}.md"


def yol_karsilik(tur, mac, d):
    return f"tur{tur}/{mac}/karsilik-{d}.md"


def yol_yeni(tur, mac, d):
    return f"tur{tur}/{mac}/yeni-{d}.md"


def yol_karar(tur, mac):
    return f"tur{tur}/{mac}/karar.json"


YOL_FINAL = "final/karar.json"


def yol_brif(is_id):
    return f"brifler/{is_id}.md"


def kosu_yolu(durum, goreli):
    return os.path.join(durum["_dizin"], goreli)


def metin_oku(yol):
    try:
        with open(yol, encoding="utf-8") as fh:
            return fh.read()
    except (OSError, UnicodeDecodeError):
        return None


def metin_yaz(yol, metin):
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    with open(yol, "w", encoding="utf-8") as fh:
        fh.write(metin)


def cikti_var(yol):
    metin = metin_oku(yol)
    return metin is not None and metin.strip() != ""


def olu_mu(yol):
    """Var olmayan, boş ya da ÇIKTI YOK yer tutucusu olan bir cevap."""
    metin = metin_oku(yol)
    return metin is None or metin.strip() == "" or metin.strip() == CIKTI_YOK


# ----------------------------------------------------------------------------
# durum
# ----------------------------------------------------------------------------

def kosu_dizinini_bul(kosu=None):
    if kosu:
        yol = kosu
    else:
        isaretci = os.path.join(KOK, ISARETCI)
        ad = (metin_oku(isaretci) or "").strip()
        if not ad:
            raise ClashHatasi(f"burada bir clash yok: {isaretci} bulunamadı. Önce bu dizinden `kur` çalıştır")
        yol = os.path.join(KOK, ad)
    if not os.path.isfile(os.path.join(yol, DURUM_DOSYASI)):
        raise ClashHatasi(f"{yol} içinde {DURUM_DOSYASI} yok")
    return yol


def durumu_yukle(kosu=None):
    yol = kosu_dizinini_bul(kosu)
    with open(os.path.join(yol, DURUM_DOSYASI), encoding="utf-8") as fh:
        durum = json.load(fh)
    durum["_dizin"] = os.path.abspath(yol)
    return durum


def durumu_kaydet(durum):
    temiz = {k: v for k, v in durum.items() if not k.startswith("_")}
    hedef = os.path.join(durum["_dizin"], DURUM_DOSYASI)
    gecici = hedef + ".tmp"
    with open(gecici, "w", encoding="utf-8") as fh:
        json.dump(temiz, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.replace(gecici, hedef)


def guncel_tur(durum):
    return durum["turlar"][-1] if durum["turlar"] else None


def maci_bul(durum, mac_id):
    tur = guncel_tur(durum)
    if tur is None:
        raise ClashHatasi("bu clash'te hiç maç yok")
    for m in tur["maclar"]:
        if m["id"] == mac_id:
            return tur, m
    for eski in durum["turlar"][:-1]:
        if any(m["id"] == mac_id for m in eski["maclar"]):
            raise ClashHatasi(f"{mac_id} {eski['numara']}. turdan ve o tur zaten kapandı")
    raise ClashHatasi(f"{tur['numara']}. turda {mac_id} diye bir maç yok")


def ayaktakiler(durum):
    return [d for d in durum["donanimlar"] if d not in durum["elenenler"]]


def rakibi(m, d):
    return m["b"] if m["a"] == d else m["a"]


def acik_maclar(tur):
    return [m for m in tur["maclar"] if m["kazanan"] is None]


# ----------------------------------------------------------------------------
# işler
# ----------------------------------------------------------------------------

def hukmen_kazanan(durum, tur, m):
    """İyileştirilmiş cevabı ölü olan dövüşçü hakemsiz kaybeder."""
    no = tur["numara"]
    ya = kosu_yolu(durum, yol_yeni(no, m["id"], m["a"]))
    yb = kosu_yolu(durum, yol_yeni(no, m["id"], m["b"]))
    if not (cikti_var(ya) and cikti_var(yb)):
        return None
    oa, ob = olu_mu(ya), olu_mu(yb)
    if oa and ob:
        return random.Random(f"clash-hukmen:{durum['tohum']}:{m['id']}").choice([m["a"], m["b"]])
    if oa:
        return m["b"]
    if ob:
        return m["a"]
    return None


def asama_isleri(durum, asama):
    if asama == "acilis":
        return [{"id": f"acilis-{d}", "asama": asama, "dovuscu": d, "ciktilar": [yol_cevap(d)]}
                for d in durum["donanimlar"]]
    if asama == "final":
        return [{"id": "final", "asama": asama, "ciktilar": [YOL_FINAL]}]
    if asama not in TUR_ASAMALARI:
        raise ClashHatasi(f"bilinmeyen aşama '{asama}'")
    tur = guncel_tur(durum)
    if tur is None or durum.get("sampiyon"):
        return []
    no, isler = tur["numara"], []
    for m in acik_maclar(tur):
        mid = m["id"]
        if asama == "karar":
            if hukmen_kazanan(durum, tur, m) is None:
                isler.append({"id": f"{mid}-karar", "asama": asama, "mac": mid,
                              "ciktilar": [yol_karar(no, mid)]})
            continue
        for ben in (m["a"], m["b"]):
            if asama == "saldiri":
                ciktilar = [yol_saldiri(no, mid, ben)]
            else:
                ciktilar = [yol_karsilik(no, mid, ben), yol_yeni(no, mid, ben)]
            isler.append({"id": f"{mid}-{asama}-{ben}", "asama": asama, "mac": mid,
                          "dovuscu": ben, "ciktilar": ciktilar})
    return isler


def eksik_isler(durum, isler):
    return [i for i in isler if not all(cikti_var(kosu_yolu(durum, c)) for c in i["ciktilar"])]


def siradaki(durum):
    """(ne, tur numarası ya da None, açıklama)."""
    if eksik_isler(durum, asama_isleri(durum, "acilis")):
        return "acilis", None, "her dövüşçü ilk cevabını yazar"
    if not durum.get("sampiyon"):
        tur = guncel_tur(durum)
        for asama in TUR_ASAMALARI:
            if eksik_isler(durum, asama_isleri(durum, asama)):
                return asama, tur["numara"], {
                    "saldiri": "her dövüşçü rakibinin cevabına saldırır",
                    "karsilik": "her dövüşçü saldırılara karşılık verir ve cevabını iyileştirir",
                    "karar": "her maç için bir hakem iki cevabı puanlar",
                }[asama]
        if acik_maclar(tur):
            return "say", tur["numara"], "kararları oku ve kazananları kaydet"
        return "ilerle", tur["numara"], "kaybedenleri ele ve sonraki turun kurasını çek"
    if durum.get("red_var") and not durum.get("final", {}).get("sonuc"):
        if eksik_isler(durum, asama_isleri(durum, "final")):
            return "final", None, "kör bir hakem şampiyonu reddedilen cevapla karşılaştırır"
        return "say", None, "final kararını oku"
    return "bitti", None, "clash bitti"


# ----------------------------------------------------------------------------
# brifler
# ----------------------------------------------------------------------------

def sablonlari_yukle(yol=SKILL_YOLU):
    metin = metin_oku(yol)
    if metin is None:
        raise ClashHatasi(f"{yol} okunamıyor")
    cikti = {}
    for ad in SABLONLAR:
        m = re.search(r"<!-- brif:%s -->\s*```text\n(.*?)\n```\s*<!-- /brif:%s -->" % (ad, ad), metin, re.S)
        if not m:
            raise ClashHatasi(f"SKILL.md içinde '{ad}' brifi eksik")
        cikti[ad] = m.group(1)
    return cikti


YER_TUTUCU = re.compile(r"<<([a-z_]+)>>")


def doldur(sablon, degerler):
    istenen = set(YER_TUTUCU.findall(sablon))
    eksik = sorted(istenen - set(degerler))
    if eksik:
        raise ClashHatasi(f"brif için değer eksik: {', '.join(eksik)}")
    # tek geçiş: bir değerin içindeki metin (örneğin görev) asla yeniden taranmaz
    return YER_TUTUCU.sub(lambda m: str(degerler[m.group(1)]), sablon)


def donanim_degerleri(durum, d, veri):
    kart = durum["donanimlar"][d]
    degerler = {}
    for eksen in EKSENLER:
        anahtar = EKSEN_ANAHTARI[eksen]
        oge = bul(veri, eksen, kart[anahtar])
        degerler[f"{anahtar}_ad"] = oge["ad"]
        degerler[f"{anahtar}_nasil"] = oge["nasil"]
    return degerler


def finali_hazirla(durum):
    """İki cevabı tarafsız adlarla kopyalar, böylece hakem hangisinin hangisi olduğunu bilemez."""
    fn = durum.setdefault("final", {})
    if "sampiyon_tarafi" not in fn:
        fn["sampiyon_tarafi"] = random.Random(f"clash-final:{durum['tohum']}").choice(["X", "Y"])
    s_taraf = fn["sampiyon_tarafi"]
    r_taraf = "Y" if s_taraf == "X" else "X"
    s_metin = metin_oku(kosu_yolu(durum, durum["guncel"][durum["sampiyon"]])) or CIKTI_YOK
    r_metin = metin_oku(kosu_yolu(durum, "reddedilen.md")) or CIKTI_YOK
    metin_yaz(kosu_yolu(durum, f"final/{s_taraf}.md"), s_metin)
    metin_yaz(kosu_yolu(durum, f"final/{r_taraf}.md"), r_metin)


def brif_olustur(durum, is_, sablonlar, gorev, veri):
    taban = {"gorev": gorev, "kosu_dizini": durum["_dizin"], "puan_karti": PUAN_KARTI_YOLU}
    asama = is_["asama"]
    if asama == "acilis":
        d = is_["dovuscu"]
        not_, sablon = "", sablonlar["dovuscu"]
        if durum.get("red_var"):
            not_ = ("Soran kişi bu göreve verilmiş bir cevabı daha önce gördü ve reddetti. "
                    f"Cevap şurada: {kosu_yolu(durum, 'reddedilen.md')}. Nerede yetersiz kaldığını görmek "
                    "için okuyabilirsin. Kopyalama: senin cevabın onu geçmek zorunda.")
        else:
            sablon = sablon.replace("<<red_notu>>\n\n", "")
        return doldur(sablon, dict(taban, **donanim_degerleri(durum, d, veri), dovuscu=d, dovuscu_ad=ad(durum, d),
                                   kadro=len(durum["donanimlar"]), red_notu=not_,
                                   cikti=kosu_yolu(durum, is_["ciktilar"][0])))
    if asama == "final":
        return doldur(sablonlar["final"], dict(
            taban, kadro=len(durum["donanimlar"]), turlar=len(durum["turlar"]),
            x_cevap=kosu_yolu(durum, "final/X.md"), y_cevap=kosu_yolu(durum, "final/Y.md"),
            cikti=kosu_yolu(durum, YOL_FINAL)))
    tur, m = maci_bul(durum, is_["mac"])
    no, mid = tur["numara"], m["id"]
    if asama == "karar":
        a, b = m["a"], m["b"]
        return doldur(sablonlar["hakem"], dict(
            taban, mac=mid, tur=no, a=a, b=b, a_ad=ad(durum, a), b_ad=ad(durum, b),
            a_cevap=kosu_yolu(durum, yol_yeni(no, mid, a)),
            a_saldiri=kosu_yolu(durum, yol_saldiri(no, mid, b)),
            a_karsilik=kosu_yolu(durum, yol_karsilik(no, mid, a)),
            b_cevap=kosu_yolu(durum, yol_yeni(no, mid, b)),
            b_saldiri=kosu_yolu(durum, yol_saldiri(no, mid, a)),
            b_karsilik=kosu_yolu(durum, yol_karsilik(no, mid, b)),
            cikti=kosu_yolu(durum, yol_karar(no, mid))))
    d = is_["dovuscu"]
    rakip = rakibi(m, d)
    degerler = dict(taban, **donanim_degerleri(durum, d, veri), dovuscu=d, rakip=rakip, mac=mid, tur=no,
                    dovuscu_ad=ad(durum, d), rakip_ad=ad(durum, rakip),
                    kendi_cevap=kosu_yolu(durum, durum["guncel"][d]))
    if asama == "saldiri":
        degerler.update(rakip_cevap=kosu_yolu(durum, durum["guncel"][rakip]),
                        cikti=kosu_yolu(durum, is_["ciktilar"][0]))
        return doldur(sablonlar["saldiran"], degerler)
    degerler.update(saldirilar=kosu_yolu(durum, yol_saldiri(no, mid, rakip)),
                    karsilik_cikti=kosu_yolu(durum, is_["ciktilar"][0]),
                    yeni_cikti=kosu_yolu(durum, is_["ciktilar"][1]))
    return doldur(sablonlar["karsilik"], degerler)


def dalgalar(ogeler, boy):
    return [ogeler[i:i + boy] for i in range(0, len(ogeler), boy)]


# ----------------------------------------------------------------------------
# kararlar
# ----------------------------------------------------------------------------

def gevsek_json(metin):
    if metin is None:
        return None
    metin = metin.strip()
    for aday in (metin, re.sub(r"^```[a-zA-Z]*\s*|\s*```$", "", metin)):
        try:
            deger = json.loads(aday)
            if isinstance(deger, dict):
                return deger
        except ValueError:
            pass
    bas, son = metin.find("{"), metin.rfind("}")
    if 0 <= bas < son:
        try:
            deger = json.loads(metin[bas:son + 1])
            if isinstance(deger, dict):
                return deger
        except ValueError:
            pass
    return None


def dogru_mu(v):
    if isinstance(v, str):
        return v.strip().lower() in ("true", "evet", "yes", "1", "ko")
    return bool(v)


def puanlari_temizle(ham):
    if not isinstance(ham, dict):
        return None
    cikti = {}
    for anahtar in AGIRLIKLAR:
        v = ham.get(anahtar)
        if isinstance(v, bool):
            return None
        try:
            v = float(v)
        except (TypeError, ValueError):
            return None
        if math.isnan(v):
            return None
        cikti[anahtar] = min(10.0, max(0.0, v))
    cikti["ko"] = dogru_mu(ham.get("ko", False))
    return cikti


def agirlikli_toplam(puanlar):
    return round(sum(puanlar[k] * w for k, w in AGIRLIKLAR.items()) / 10.0, 1)


def hakem_secimi(karar, a, b):
    secim = karar.get("kazanan")
    if not isinstance(secim, str):
        return None
    isabetler = [x for x in (a, b) if re.search(r"\b%s\b" % re.escape(x), secim)]
    return isabetler[0] if len(isabetler) == 1 else None


def hukum(karar, a, b):
    """Puan kartının aritmetiğine göre kazanan; karar kullanılamazsa None.

    (kazanan, kural, toplamlar) döner; sadece hakemin seçimi kullanılabildiyse
    toplamlar None olur.
    """
    if not isinstance(karar, dict):
        return None
    puanlar = karar.get("puanlar") if isinstance(karar.get("puanlar"), dict) else {}
    pa, pb = puanlari_temizle(puanlar.get(a)), puanlari_temizle(puanlar.get(b))
    secim = hakem_secimi(karar, a, b)
    if pa is None or pb is None:
        return (secim, "hakemin seçimi (puanlar eksik)", None) if secim else None
    ta, tb = agirlikli_toplam(pa), agirlikli_toplam(pb)
    toplamlar = {a: ta, b: tb}
    if pa["ko"] != pb["ko"]:
        return (b if pa["ko"] else a), "ko kuralı", toplamlar
    if ta != tb:
        return (a if ta > tb else b), "yüksek toplam", toplamlar
    aciklar = karar.get("acik") if isinstance(karar.get("acik"), dict) else {}
    aa = aciklar.get(a) or []
    ab = aciklar.get(b) or []
    aa = len(aa) if isinstance(aa, list) else 0
    ab = len(ab) if isinstance(ab, list) else 0
    if aa != ab:
        return (a if aa < ab else b), "eşitlik: daha az açık saldırı", toplamlar
    if pa["dogruluk"] != pb["dogruluk"]:
        return (a if pa["dogruluk"] > pb["dogruluk"] else b), "eşitlik: daha yüksek doğruluk", toplamlar
    return (secim or a), "eşitlik: hakemin seçimi", toplamlar


def metin_listesi(v):
    return [str(x) for x in v] if isinstance(v, list) else []


def kenara_koy(yol):
    k = 1
    while os.path.exists(f"{yol}.okunamadi-{k}"):
        k += 1
    os.replace(yol, f"{yol}.okunamadi-{k}")
    return f"{yol}.okunamadi-{k}"


def kaydet(m, kazanan, kaynak, gerekce=None, toplamlar=None, atlatilan=None, kural=None):
    m.update(kazanan=kazanan, kaynak=kaynak, gerekce=gerekce, toplamlar=toplamlar,
             atlatilan=atlatilan or [], kural=kural)


def turu_say(durum):
    tur = guncel_tur(durum)
    no = tur["numara"]
    karara_baglanan, kenarda, bekleyen = [], [], []
    for m in acik_maclar(tur):
        hk = hukmen_kazanan(durum, tur, m)
        if hk:
            kaydet(m, hk, "hükmen", gerekce="diğer tarafın cevabı yoktu")
            karara_baglanan.append(m["id"])
            continue
        yol = kosu_yolu(durum, yol_karar(no, m["id"]))
        if not cikti_var(yol):
            bekleyen.append(m["id"])
            continue
        karar = gevsek_json(metin_oku(yol))
        sonuc = hukum(karar, m["a"], m["b"])
        if sonuc is None:
            kenara_koy(yol)
            kenarda.append(m["id"])
            continue
        kazanan, kural, toplamlar = sonuc
        kaydet(m, kazanan, "hakem", gerekce=str(karar.get("gerekce") or ""), toplamlar=toplamlar,
               atlatilan=metin_listesi(karar.get("atlatilan")), kural=kural)
        karara_baglanan.append(m["id"])
    return karara_baglanan, kenarda, bekleyen


def finali_say(durum):
    yol = kosu_yolu(durum, YOL_FINAL)
    if not cikti_var(yol):
        return None, "final kararı henüz yazılmadı"
    karar = gevsek_json(metin_oku(yol))
    sonuc = hukum(karar, "X", "Y")
    if sonuc is None:
        kenara_koy(yol)
        return None, "final kararı okunamadı ve kenara kondu: finali tekrar çalıştır"
    kazanan, kural, toplamlar = sonuc
    taraf = durum["final"]["sampiyon_tarafi"]
    diger = "Y" if taraf == "X" else "X"
    def taraf_adi(metin):
        # hakem X/Y diye yazar; kullanıcıya hangisinin hangisi olduğunu göster
        adlar = {taraf: "şampiyonun cevabı", diger: "reddedilen cevap"}
        return re.sub(r"\b([XY])\b", lambda m: adlar[m.group(1)], metin)

    durum["final"]["sonuc"] = {
        "sampiyon_kazandi": kazanan == taraf,
        "sampiyon_toplami": toplamlar[taraf] if toplamlar else None,
        "reddedilen_toplami": toplamlar[diger] if toplamlar else None,
        "kural": kural,
        "gerekce": taraf_adi(str(karar.get("gerekce") or "")),
        "ustunluk": [taraf_adi(u) for u in metin_listesi(karar.get("ustunluk"))],
    }
    return durum["final"]["sonuc"], None


def turu_kapat(durum):
    tur = guncel_tur(durum)
    if tur is None or tur.get("kapandi"):
        raise ClashHatasi("kapatılacak açık bir tur yok")
    bekleyen = [m["id"] for m in acik_maclar(tur)]
    if bekleyen:
        raise ClashHatasi(f"{len(bekleyen)} maç hâlâ karara bağlanmadı, örneğin {bekleyen[0]}. Önce `say` çalıştır")
    no = tur["numara"]
    kazananlar = []
    for m in tur["maclar"]:
        k = m["kazanan"]
        if m["b"] is not None:
            kaybeden = rakibi(m, k)
            durum["elenenler"][kaybeden] = {"tur": no, "mac": m["id"], "yenen": k}
            yeni = yol_yeni(no, m["id"], k)
            if cikti_var(kosu_yolu(durum, yeni)):
                durum["guncel"][k] = yeni
        kazananlar.append(k)
    tur["kapandi"] = True
    if len(kazananlar) == 1:
        durum["sampiyon"] = kazananlar[0]
    else:
        birimler = [(kazananlar[i], kazananlar[i + 1]) for i in range(0, len(kazananlar), 2)]
        durum["turlar"].append({"numara": no + 1, "maclar": maclar_olustur(no + 1, birimler)})
    return kazananlar


# ----------------------------------------------------------------------------
# raporlar
# ----------------------------------------------------------------------------

def plan(n, dalga):
    satirlar = []
    for i, (giren, mac, bay) in enumerate(tur_tablosu(n), 1):
        w = 2 * math.ceil(2 * mac / dalga) + math.ceil(mac / dalga)
        satirlar.append({"tur": i, "giren": giren, "mac": mac, "bay": bay,
                         "cagri": MAC_BASINA_CAGRI * mac, "dalga": w})
    acilis_dalga = math.ceil(n / dalga)
    return {
        "acilis_cagri": n, "acilis_dalga": acilis_dalga, "turlar": satirlar,
        "cagri": n + sum(r["cagri"] for r in satirlar),
        "dalga": acilis_dalga + sum(r["dalga"] for r in satirlar),
    }


def donanim_satiri(durum, d, veri):
    kart = durum["donanimlar"][d]
    parcalar = []
    for eksen in EKSENLER:
        anahtar = EKSEN_ANAHTARI[eksen]
        try:
            ad = bul(veri, eksen, kart[anahtar])["ad"]
        except ClashHatasi:
            ad = kart[anahtar]
        parcalar.append(f"{EKSEN_ETIKETI[anahtar]}: {ad}")
    return " | ".join(parcalar)


def bicim(x):
    if x is None:
        return "?"
    return str(int(x)) if float(x).is_integer() else f"{x:.1f}"


def sampiyon_yolu(durum):
    s = durum["sampiyon"]
    adimlar = []
    for tur in durum["turlar"]:
        for m in tur["maclar"]:
            if s in (m["a"], m["b"]):
                adimlar.append((tur["numara"], m))
    return adimlar


# ----------------------------------------------------------------------------
# komutlar
# ----------------------------------------------------------------------------

def boyut(args):
    if getattr(args, "mini", False):
        return MINI_SAYI
    if getattr(args, "hizli", False):
        return HIZLI_SAYI
    n = args.sayi if args.sayi is not None else VARSAYILAN_SAYI
    if not 1 <= n <= EN_FAZLA:
        raise ClashHatasi(f"--sayi 1 ile {EN_FAZLA} arasında olmalı")
    return n


def komut(*parcalar):
    return "clash.py " + " ".join(parcalar)


def k_tahmin(args):
    n = boyut(args)
    if args.dalga < 1:
        raise ClashHatasi("--dalga en az 1 olmalı")
    p = plan(n, args.dalga)
    print(f"{n} dövüşçü, {len(p['turlar'])} tur, {p['cagri']} alt-ajan çağrısı, "
          f"en fazla {args.dalga}'luk {p['dalga']} dalga")
    print()
    print(f"  {'tur':>6}  {'giren':>5}  {'maç':>4}  {'bay':>4}  {'çağrı':>5}  {'dalga':>5}")
    print(f"  {'açılış':>6}  {n:>5}  {'-':>4}  {'-':>4}  {p['acilis_cagri']:>5}  {p['acilis_dalga']:>5}")
    for r in p["turlar"]:
        print(f"  {r['tur']:>6}  {r['giren']:>5}  {r['mac']:>4}  {r['bay'] or '-':>4}  "
              f"{r['cagri']:>5}  {r['dalga']:>5}")
    print(f"  {'toplam':>6}  {'':>5}  {'':>4}  {'':>4}  {p['cagri']:>5}  {p['dalga']:>5}")
    print()
    ayakta = [n] + [r["giren"] - r["mac"] for r in p["turlar"]]
    print("  her turdan sonra ayakta kalan: " + " -> ".join(str(x) for x in ayakta))
    print("  yenilecek reddedilmiş bir cevap varsa: +1 çağrı, +1 dalga (final)")


def k_kur(args):
    n = boyut(args)
    if args.dalga < 1:
        raise ClashHatasi("--dalga en az 1 olmalı")
    gorev = metin_oku(args.gorev_dosyasi)
    if gorev is None or not gorev.strip():
        raise ClashHatasi(f"görev dosyası {args.gorev_dosyasi} yok ya da boş")
    reddedilen = None
    if args.red_dosyasi:
        reddedilen = metin_oku(args.red_dosyasi)
        if reddedilen is None or not reddedilen.strip():
            raise ClashHatasi(f"reddedilen cevap dosyası {args.red_dosyasi} yok ya da boş")
    veri = donanimlari_yukle()
    tohum = args.tohum if args.tohum is not None else random.SystemRandom().randint(1, 999999)
    kartlar = dagit(n, tohum, veri)
    kimlikler = dovuscu_kimlikleri(n)
    donanimlar = dict(zip(kimlikler, kartlar))

    os.makedirs(KOK, exist_ok=True)
    ad = time.strftime("%Y%m%d-%H%M%S") + f"-t{tohum}"
    taban, k = ad, 2
    while os.path.exists(os.path.join(KOK, ad)):
        ad, k = f"{taban}-{k}", k + 1
    kosu_dizini = os.path.join(KOK, ad)
    os.makedirs(os.path.join(kosu_dizini, "brifler"))
    metin_yaz(os.path.join(kosu_dizini, "gorev.md"), gorev)
    if reddedilen is not None:
        metin_yaz(os.path.join(kosu_dizini, "reddedilen.md"), reddedilen)

    durum = {
        "surum": 1,
        "kosu": ad,
        "olusturma": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "tohum": tohum,
        "dalga": args.dalga,
        "red_var": reddedilen is not None,
        "donanimlar": donanimlar,
        "adlar": dovuscu_adlari(kimlikler, tohum),
        "guncel": {d: yol_cevap(d) for d in kimlikler},
        "elenenler": {},
        "turlar": [],
        "sampiyon": kimlikler[0] if n == 1 else None,
    }
    ilk = ilk_turu_cek(donanimlar, tohum)
    if ilk:
        durum["turlar"].append({"numara": 1, "maclar": ilk})
    durum["_dizin"] = os.path.abspath(kosu_dizini)
    durumu_kaydet(durum)
    metin_yaz(os.path.join(KOK, ISARETCI), ad + "\n")

    p = plan(n, args.dalga)
    print(f"clash hazır: {kosu_dizini}")
    print(f"  {n} dövüşçü, tohum {tohum}, {len(p['turlar'])} tur, {p['cagri']} alt-ajan çağrısı"
          + (" + 1 final" if reddedilen is not None else ""))
    print(f"  sıradaki: {komut('adim')}")


ASAMA_ADI = {"acilis": "AÇILIŞ", "saldiri": "SALDIRI", "karsilik": "KARŞILIK", "karar": "KARAR",
             "final": "FİNAL", "say": "SAY", "ilerle": "İLERLE"}


def k_adim(args):
    durum = durumu_yukle(args.kosu)
    ne, no, neden = siradaki(durum)
    nerede = f" ({no}. tur)" if no else ""
    if ne == "bitti":
        print(f"BİTTİ. {neden}. Sıradaki: {komut('sampiyon')}")
    elif ne in ("say", "ilerle"):
        print(f"{ASAMA_ADI[ne]}{nerede}: {neden}. Çalıştır: {komut(ne)}")
    else:
        kalan = len(eksik_isler(durum, asama_isleri(durum, ne)))
        print(f"{ASAMA_ADI[ne]}{nerede}: {neden}. Çalıştırılacak {kalan} iş var. Çalıştır: {komut('brifler')}")


def k_brifler(args):
    durum = durumu_yukle(args.kosu)
    ne, no, _ = siradaki(durum)
    if ne not in ("acilis", "final") + TUR_ASAMALARI:
        raise ClashHatasi(f"şu an alt-ajana gerek yok; `adim` diyor ki: {ne}")
    if ne == "final":
        finali_hazirla(durum)
        durumu_kaydet(durum)
    isler = eksik_isler(durum, asama_isleri(durum, ne))
    sablonlar = sablonlari_yukle()
    veri = donanimlari_yukle()
    gorev = metin_oku(kosu_yolu(durum, "gorev.md"))
    if gorev is None:
        raise ClashHatasi("koşunun gorev.md dosyası eksik")
    gorev = gorev.rstrip()
    for is_ in isler:
        metin_yaz(kosu_yolu(durum, yol_brif(is_["id"])), brif_olustur(durum, is_, sablonlar, gorev, veri))
    gruplar = dalgalar(isler, durum["dalga"])
    nerede = f", {no}. tur" if no else ""
    print(f"aşama {ne}{nerede}: {len(isler)} iş, en fazla {durum['dalga']}'luk {len(gruplar)} dalga")
    for i, grup in enumerate(gruplar, 1):
        print(f"dalga {i}/{len(gruplar)}")
        for is_ in grup:
            print(f"  {is_['id']}  {kosu_yolu(durum, yol_brif(is_['id']))}")
    print("her seferinde bir dalga başlat; hepsi dönünce çalıştır: " + komut("adim"))


def k_cekil(args):
    durum = durumu_yukle(args.kosu)
    ne, _, _ = siradaki(durum)
    if ne in ("karar", "final"):
        raise ClashHatasi("hakem işleri asla çekilmeyle geçilemez: eksik her karar için yeni bir hakem başlat")
    if ne not in ("acilis", "saldiri", "karsilik"):
        raise ClashHatasi(f"çekilecek bir şey yok; `adim` diyor ki: {ne}")
    isler = eksik_isler(durum, asama_isleri(durum, ne))
    for is_ in isler:
        if ne == "karsilik":
            karsilik_y = kosu_yolu(durum, is_["ciktilar"][0])
            yeni_y = kosu_yolu(durum, is_["ciktilar"][1])
            if not cikti_var(karsilik_y):
                metin_yaz(karsilik_y, CIKTI_YOK + "\n")
            if not cikti_var(yeni_y):
                onceki = metin_oku(kosu_yolu(durum, durum["guncel"][is_["dovuscu"]]))
                metin_yaz(yeni_y, onceki if onceki and onceki.strip() else CIKTI_YOK + "\n")
        else:
            for goreli in is_["ciktilar"]:
                if not cikti_var(kosu_yolu(durum, goreli)):
                    metin_yaz(kosu_yolu(durum, goreli), CIKTI_YOK + "\n")
        print(f"çekildi: {is_['id']}")
    print(f"{len(isler)} iş çekildi. Sıradaki: {komut('adim')}")


def k_maclar(args):
    durum = durumu_yukle(args.kosu)
    tur = guncel_tur(durum)
    if tur is None:
        print("maç yok: tek dövüşçü kendiliğinden şampiyon")
        return
    print(f"{tur['numara']}. tur" + (" (kapandı)" if tur.get("kapandi") else ""))
    for m in tur["maclar"]:
        if m["b"] is None:
            print(f"  {m['id']}  {ad(durum, m['a'])}  bay")
            continue
        durum_metni = "açık"
        if m["kazanan"]:
            durum_metni = f"kazanan {ad(durum, m['kazanan'])} ({m['kaynak']})"
            if m.get("toplamlar"):
                durum_metni += f" {bicim(m['toplamlar'][m['a']])}-{bicim(m['toplamlar'][m['b']])}"
        print(f"  {m['id']}  {ad(durum, m['a'])} - {ad(durum, m['b'])}  {durum_metni}")


def k_say(args):
    durum = durumu_yukle(args.kosu)
    if durum.get("sampiyon"):
        if not durum.get("red_var"):
            raise ClashHatasi("sayılacak bir şey yok: clash bitti")
        sonuc, sorun = finali_say(durum)
        durumu_kaydet(durum)
        if sorun:
            raise ClashHatasi(sorun)
        hukum_metni = "şampiyon kazandı" if sonuc["sampiyon_kazandi"] else "REDDEDİLEN cevap daha yüksek puan aldı"
        print(f"final: {hukum_metni} ({bicim(sonuc['sampiyon_toplami'])} - {bicim(sonuc['reddedilen_toplami'])})")
        print(f"sıradaki: {komut('adim')}")
        return
    karara_baglanan, kenarda, bekleyen = turu_say(durum)
    durumu_kaydet(durum)
    print(f"{len(karara_baglanan)} sonuç kaydedildi")
    if kenarda:
        print(f"{len(kenarda)} karar okunamadı ve kenara kondu, hakem tekrar çalışmalı: " + ", ".join(kenarda))
    if bekleyen:
        print(f"{len(bekleyen)} karar henüz yazılmadı: " + ", ".join(bekleyen))
    print(f"sıradaki: {komut('adim')}")


def k_ilerle(args):
    durum = durumu_yukle(args.kosu)
    tur_no = guncel_tur(durum)["numara"] if guncel_tur(durum) else None
    kazananlar = turu_kapat(durum)
    durumu_kaydet(durum)
    toplam = len(durum["donanimlar"])
    if durum.get("sampiyon"):
        print(f"{tur_no}. tur kapandı: {toplam} dövüşçüden ayakta kalan son dövüşçü {ad(durum, durum['sampiyon'])}")
    else:
        print(f"{tur_no}. tur kapandı: {toplam} dövüşçüden {len(kazananlar)} tanesi ayakta")
    print(f"sıradaki: {komut('adim')}")


def k_elle(args):
    durum = durumu_yukle(args.kosu)
    tur, m = maci_bul(durum, args.mac)
    if tur.get("kapandi"):
        raise ClashHatasi(f"{tur['numara']}. tur zaten kapandı")
    if m["b"] is None:
        raise ClashHatasi(f"{m['id']} bir bay")
    if args.kazanan not in (m["a"], m["b"]):
        raise ClashHatasi(f"{args.kazanan}, {m['id']} maçında değil ({m['a']} - {m['b']})")
    kaydet(m, args.kazanan, "elle", gerekce=args.gerekce or "elle belirlendi")
    durumu_kaydet(durum)
    print(f"{m['id']}: {ad(durum, args.kazanan)} elle kaydedildi")


def k_tablo(args):
    durum = durumu_yukle(args.kosu)
    toplam = len(durum["donanimlar"])
    print(f"koşu {durum['kosu']}  tohum {durum['tohum']}  {toplam} dövüşçü"
          + ("  (yenilecek reddedilmiş bir cevapla)" if durum.get("red_var") else ""))
    acilis_kalan = len(eksik_isler(durum, asama_isleri(durum, "acilis")))
    print(f"  açılış: {toplam - acilis_kalan}/{toplam} cevap yazıldı")
    for tur in durum["turlar"]:
        gercek = [m for m in tur["maclar"] if m["b"] is not None]
        baylar = len(tur["maclar"]) - len(gercek)
        biten = sum(1 for m in gercek if m["kazanan"])
        satir = f"  {tur['numara']}. tur: {len(gercek)} maç"
        if baylar:
            satir += f", {baylar} bay"
        satir += f", {biten}/{len(gercek)} karara bağlandı" + (", kapandı" if tur.get("kapandi") else "")
        print(satir)
    print(f"  ayakta: {toplam} dövüşçüden {len(ayaktakiler(durum))}")
    if durum.get("sampiyon"):
        print(f"  şampiyon: {ad(durum, durum['sampiyon'])}")
    ne, no, neden = siradaki(durum)
    print(f"  sıradaki: {ne}" + (f" ({no}. tur)" if no else "") + f": {neden}")


def k_sampiyon(args):
    durum = durumu_yukle(args.kosu)
    ne, _, _ = siradaki(durum)
    if ne != "bitti":
        raise ClashHatasi(f"clash henüz bitmedi; `adim` diyor ki: {ne}")
    veri = donanimlari_yukle()
    s = durum["sampiyon"]
    toplam = len(durum["donanimlar"])
    print(f"şampiyon  {ad(durum, s)}")
    print(f"donanım   {donanim_satiri(durum, s, veri)}")
    print(f"cevap     {kosu_yolu(durum, durum['guncel'][s])}")
    print(f"turnuva   {len(durum['turlar'])} tur, {toplam} dövüşçü girdi, 1'i ayakta kaldı")
    for no, m in sampiyon_yolu(durum):
        if m["b"] is None:
            print(f"  {no}. tur  bay geçti")
            continue
        rakip = rakibi(m, s)
        skor = ""
        if m.get("toplamlar"):
            skor = f"  {bicim(m['toplamlar'][s])}-{bicim(m['toplamlar'][rakip])}"
        print(f"  {no}. tur  {ad(durum, rakip)} yenildi{skor}  ({m['kaynak']}"
              + (f", {m['kural']}" if m.get("kural") else "") + ")")
        if m.get("gerekce"):
            print(f"      neden: {adlari_yerlestir(durum, m['gerekce'])}")
        for a in m.get("atlatilan") or []:
            print(f"      atlattı: {adlari_yerlestir(durum, a)}")
    fs = (durum.get("final") or {}).get("sonuc")
    if fs:
        print()
        if fs["sampiyon_kazandi"]:
            print(f"final     şampiyon reddedilen cevabı yendi "
                  f"{bicim(fs['sampiyon_toplami'])}-{bicim(fs['reddedilen_toplami'])}")
        else:
            print(f"final     REDDEDİLEN cevap daha yüksek puan aldı: "
                  f"{bicim(fs['reddedilen_toplami'])}, şampiyon {bicim(fs['sampiyon_toplami'])}")
        if fs.get("gerekce"):
            print(f"      neden: {fs['gerekce']}")
        for u in fs.get("ustunluk") or []:
            print(f"      üstünlük: {u}")
    print()
    print(f"tam kayıt: {durum['_dizin']}")


def k_donanim(args):
    durum = durumu_yukle(args.kosu)
    d = args.dovuscu
    if d not in durum["donanimlar"]:
        eslesen = [k for k in durum["donanimlar"] if ad(durum, k).lower() == d.lower()]
        if not eslesen:
            raise ClashHatasi(f"{d} diye bir dövüşçü yok")
        d = eslesen[0]
    veri = donanimlari_yukle()
    print(f"{ad(durum, d)}: {donanim_satiri(durum, d, veri)}")
    el = durum["elenenler"].get(d)
    print(f"  {el['tur']}. turda {ad(durum, el['yenen'])} tarafından elendi" if el else "  hâlâ ayakta")
    print(f"  son cevabı: {kosu_yolu(durum, durum['guncel'][d])}")


GORSEL_SABLON = r"""<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Clash turnuvası</title>
<style>
  :root { --bg:#f6f5f2; --kart:#fff; --cizgi:#d9d6cf; --yazi:#1d1c1a; --soluk:#77736b;
          --vurgu:#c2410c; --kazan:#15803d; --kazan-bg:#ecfdf3; }
  @media (prefers-color-scheme: dark) {
    :root { --bg:#161513; --kart:#211f1c; --cizgi:#3a3732; --yazi:#ece9e3; --soluk:#9a958c;
            --vurgu:#fb923c; --kazan:#4ade80; --kazan-bg:#13261a; } }
  :root[data-theme=dark] { --bg:#161513; --kart:#211f1c; --cizgi:#3a3732; --yazi:#ece9e3; --soluk:#9a958c;
            --vurgu:#fb923c; --kazan:#4ade80; --kazan-bg:#13261a; }
  :root[data-theme=light] { --bg:#f6f5f2; --kart:#fff; --cizgi:#d9d6cf; --yazi:#1d1c1a; --soluk:#77736b;
            --vurgu:#c2410c; --kazan:#15803d; --kazan-bg:#ecfdf3; }
  * { box-sizing:border-box; min-width:0; }
  header, .gorev, .sampiyon, .canli, #detay { overflow-wrap:anywhere; }
  body { margin:0; font:14px/1.45 -apple-system, system-ui, "Segoe UI", sans-serif; background:var(--bg); color:var(--yazi); }
  header { padding:20px 24px 8px; }
  h1 { margin:0 0 4px; font-size:22px; }
  .alt { color:var(--soluk); }
  .gorev { margin:12px 24px; padding:10px 14px; background:var(--kart); border:1px solid var(--cizgi); border-radius:8px; white-space:pre-wrap; }
  .sampiyon { margin:12px 24px; padding:14px 16px; border-radius:10px; background:var(--kazan-bg); border:1px solid var(--kazan); }
  .sampiyon b { color:var(--kazan); }
  .agac { display:flex; gap:28px; padding:12px 24px 32px; overflow-x:auto; align-items:stretch; }
  .tur { display:flex; flex-direction:column; min-width:210px; }
  .ic { flex:1; display:flex; flex-direction:column; justify-content:space-around; gap:10px; }
  .tur h2 { font-size:12px; text-transform:uppercase; letter-spacing:.06em; color:var(--soluk); margin:0 0 4px; }
  .mac { background:var(--kart); border:1px solid var(--cizgi); border-radius:8px; overflow:hidden; cursor:pointer; }
  .mac:hover, .mac.secili { border-color:var(--vurgu); }
  .satir { display:flex; justify-content:space-between; gap:8px; padding:5px 10px; }
  .satir + .satir { border-top:1px solid var(--cizgi); }
  .satir.kazanan { background:var(--kazan-bg); font-weight:600; }
  .satir.kazanan .puan { color:var(--kazan); }
  .satir.kaybeden { color:var(--soluk); text-decoration:line-through; }
  .puan { font-variant-numeric:tabular-nums; }
  .bay { color:var(--soluk); font-style:italic; }
  #detay { margin:0 24px 32px; padding:14px 16px; background:var(--kart); border:1px solid var(--cizgi); border-radius:10px; }
  #detay h3 { margin:0 0 6px; }
  #detay pre { white-space:pre-wrap; background:var(--bg); padding:10px; border-radius:6px; max-height:320px; overflow:auto; }
  .canli { margin:8px 24px 0; padding:10px 14px; border-radius:8px; border:1px solid var(--vurgu); background:var(--kart); }
  .canli .nokta { display:inline-block; width:9px; height:9px; border-radius:50%; background:var(--vurgu); margin-right:8px; animation:atis 1.2s infinite; }
  @keyframes atis { 50% { opacity:.25; } }
  .bar { height:6px; background:var(--cizgi); border-radius:99px; margin-top:8px; overflow:hidden; }
  .bar > div { height:100%; background:var(--vurgu); }
  .etiket { display:inline-block; font-size:12px; padding:1px 8px; border-radius:99px; border:1px solid var(--cizgi); margin-right:4px; }
</style>
</head>
<body>
<header>
  <h1>Clash turnuvası <span class="etiket" id="demo" hidden>demo · sahte veriler</span></h1>
  <div class="alt" id="ozet"></div>
</header>
<div class="canli" id="canli" hidden></div>
<div class="gorev" id="gorev"></div>
<div class="sampiyon" id="sampiyon" hidden></div>
<div class="agac" id="agac"></div>
<div id="detay"><span class="alt">Ayrıntıları görmek için bir maça tıkla.</span></div>
<script>
const V = __VERI__;
const $ = (s) => document.querySelector(s);
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const AD = (f) => (V.adlar && V.adlar[f]) || f;
const bicim = (x) => x == null ? "" : (Number.isInteger(x) ? String(x) : x.toFixed(1));

$("#ozet").textContent = `${V.kadro} dövüşçü · ${V.turlar.length} tur · tohum ${V.tohum} · son güncelleme ${V.guncelleme}`;
if (V.demo) $("#demo").hidden = false;
if (V.canli && V.canli.ne !== "bitti") {
  const c = $("#canli"); c.hidden = false;
  const n = el("span", "nokta"); const t = el("b", null, "Canlı: ");
  const yer = (V.canli.tur ? `${V.canli.tur}. tur · ` : "") + V.canli.etiket;
  const sayi = V.canli.toplam ? ` · ${V.canli.biten}/${V.canli.toplam} iş bitti` : "";
  c.append(n, t, document.createTextNode(`${yer}${sayi} · ${V.canli.ayakta} dövüşçü ayakta`));
  if (V.canli.toplam) { const b = el("div", "bar"); const i = el("div"); i.style.width = (100 * V.canli.biten / V.canli.toplam) + "%"; b.append(i); c.append(b); }
  setTimeout(() => location.reload(), 3000);
}
$("#gorev").textContent = V.gorev;

if (V.sampiyon) {
  const s = $("#sampiyon"); s.hidden = false;
  const b = el("b", null, `Şampiyon: ${AD(V.sampiyon)}`); s.append(b, el("div", "alt", V.donanim[V.sampiyon]));
  if (V.final) {
    const f = V.final;
    s.append(el("div", null, f.sampiyon_kazandi
      ? `Final: şampiyon reddedilen cevabı yendi (${bicim(f.sampiyon_toplami)} - ${bicim(f.reddedilen_toplami)})`
      : `Final: REDDEDİLEN cevap daha yüksek puan aldı (${bicim(f.reddedilen_toplami)} - şampiyon ${bicim(f.sampiyon_toplami)})`));
  }
}

function detay(m, turNo) {
  history.replaceState(null, "", "#" + m.id);
  document.querySelectorAll(".mac").forEach((x) => x.classList.toggle("secili", x.dataset.id === m.id));
  const d = $("#detay"); d.replaceChildren();
  d.append(el("h3", null, m.b ? `${turNo}. tur · ${AD(m.a)} - ${AD(m.b)}` : `${turNo}. tur`));
  if (!m.b) { d.append(el("div", null, `${AD(m.a)} bay geçti.`)); }
  for (const f of [m.a, m.b].filter(Boolean)) {
    const p = el("div"); p.style.margin = "8px 0";
    p.append(el("b", null, AD(f) + (m.kazanan === f ? "  ✓ kazandı" : (m.kazanan ? "  ✗ elendi" : ""))));
    p.append(el("div", "alt", V.donanim[f]));
    d.append(p);
  }
  if (m.kaynak && m.kaynak !== "bay") d.append(el("span", "etiket", m.kaynak), el("span", "etiket", m.kural || ""));
  if (m.gerekce) d.append(el("p", null, "Neden: " + m.gerekce));
  if (m.atlatilan && m.atlatilan.length) {
    d.append(el("div", null, "Kazananın atlattığı saldırılar:"));
    const ul = el("ul"); m.atlatilan.forEach((a) => ul.append(el("li", null, a))); d.append(ul);
  }
  const cevap = V.cevaplar[m.id];
  if (cevap) { d.append(el("div", "alt", `${AD(m.kazanan)} için bu maç sonrasındaki cevap:`), el("pre", null, cevap)); }
}

V.turlar.forEach((t) => {
  const kol = el("div", "tur");
  kol.append(el("h2", null, `${t.numara}. tur` + (t.kapandi ? "" : " · sürüyor")));
  const ic = el("div", "ic"); kol.append(ic);
  t.maclar.forEach((m) => {
    const k = el("div", "mac"); k.dataset.id = m.id;
    if (!m.b) {
      const s = el("div", "satir kazanan"); s.append(el("span", null, AD(m.a)), el("span", "bay", "bay")); k.append(s);
    } else {
      for (const f of [m.a, m.b]) {
        const s = el("div", "satir" + (m.kazanan ? (m.kazanan === f ? " kazanan" : " kaybeden") : ""));
        s.title = V.donanim[f];
        s.append(el("span", null, AD(f)), el("span", "puan", m.toplamlar ? bicim(m.toplamlar[f]) : ""));
        k.append(s);
      }
    }
    k.onclick = () => detay(m, t.numara);
    ic.append(k);
  });
  $("#agac").append(kol);
});
const secili = decodeURIComponent(location.hash.slice(1));
V.turlar.forEach((t) => t.maclar.forEach((m) => { if (m.id === secili) detay(m, t.numara); }));
if (V.sampiyon) {
  const kol = el("div", "tur"); kol.append(el("h2", null, "Şampiyon"));
  const ic = el("div", "ic"); kol.append(ic);
  const k = el("div", "mac"); const s = el("div", "satir kazanan"); s.append(el("span", null, "🏆 " + AD(V.sampiyon))); k.append(s);
  ic.append(k); $("#agac").append(kol);
}
</script>
</body>
</html>
"""


ASAMA_ETIKETI = {"acilis": "açılış", "saldiri": "saldırı", "karsilik": "karşılık", "karar": "hakem kararı",
                 "final": "final", "say": "kararlar sayılıyor", "ilerle": "tur kapanıyor", "bitti": "bitti"}


def canli_durum(durum):
    ne, no, neden = siradaki(durum)
    bilgi = {"ne": ne, "etiket": ASAMA_ETIKETI.get(ne, ne), "tur": no, "neden": neden,
             "ayakta": len(ayaktakiler(durum)), "biten": None, "toplam": None}
    if ne in ("acilis", "final") + TUR_ASAMALARI:
        isler = asama_isleri(durum, ne)
        bilgi["toplam"] = len(isler)
        bilgi["biten"] = len(isler) - len(eksik_isler(durum, isler))
    return bilgi


def gorsel_yaz(durum):
    """Turnuva ağacını kendi başına açılan tek bir HTML dosyasına yazar."""
    veri = donanimlari_yukle()
    cevaplar = {}
    for tur in durum["turlar"]:
        for m in tur["maclar"]:
            if m["b"] is not None and m.get("kazanan"):
                metin = metin_oku(kosu_yolu(durum, yol_yeni(tur["numara"], m["id"], m["kazanan"])))
                if metin:
                    cevaplar[m["id"]] = metin[:20000]
    paket = {
        "kosu": durum["kosu"], "tohum": durum["tohum"], "kadro": len(durum["donanimlar"]),
        "gorev": (metin_oku(kosu_yolu(durum, "gorev.md")) or "").strip(),
        "donanim": {d: donanim_satiri(durum, d, veri) for d in durum["donanimlar"]},
        "adlar": {d: ad(durum, d) for d in durum["donanimlar"]},
        "turlar": [dict(t, maclar=[dict(m, gerekce=adlari_yerlestir(durum, m.get("gerekce")),
                                          atlatilan=[adlari_yerlestir(durum, a) for a in m.get("atlatilan") or []])
                                   for m in t["maclar"]]) for t in durum["turlar"]], "sampiyon": durum.get("sampiyon"),
        "final": (durum.get("final") or {}).get("sonuc"), "cevaplar": cevaplar,
        "canli": canli_durum(durum), "demo": bool(durum.get("demo")),
        "guncelleme": time.strftime("%H:%M:%S"),
    }
    gomulu = json.dumps(paket, ensure_ascii=False).replace("</", "<\\/")
    yol = kosu_yolu(durum, "turnuva.html")
    metin_yaz(yol, GORSEL_SABLON.replace("__VERI__", gomulu))
    return yol


def paylasim_yaz(tam_yol):
    """Tam sayfadan, artifact iskeletine gömülecek içerik parçasını üretir (otomatik yenileme yok)."""
    html = metin_oku(tam_yol)
    bas = re.search(r"<head>(.*?)</head>", html, re.S).group(1)
    bas = re.sub(r'<meta charset="utf-8">\s*|<meta name="viewport"[^>]*>\s*', "", bas)
    govde = re.search(r"<body>(.*?)</body>", html, re.S).group(1)
    govde = govde.replace("setTimeout(() => location.reload(), 3000);", "")
    yol = tam_yol.replace("turnuva.html", "turnuva-paylas.html")
    metin_yaz(yol, bas.strip() + "\n" + govde.strip() + "\n")
    return yol


def k_gorsel(args):
    durum = durumu_yukle(args.kosu)
    yol = gorsel_yaz(durum)
    print(f"turnuva sayfası: {yol}")
    if args.paylas:
        print(f"paylaşım sürümü: {paylasim_yaz(yol)}")
    if args.ac:
        import webbrowser
        webbrowser.open("file://" + yol)


def ayristirici():
    p = argparse.ArgumentParser(prog="clash.py", description="/clash skill'inin kayıt tutucusu.")
    alt = p.add_subparsers(dest="komut", required=True)

    kosu_sec = argparse.ArgumentParser(add_help=False)
    kosu_sec.add_argument("--kosu", help="koşu klasörü (varsayılan: .clash/GUNCEL içinde yazan)")

    boy = argparse.ArgumentParser(add_help=False)
    g = boy.add_mutually_exclusive_group()
    g.add_argument("--sayi", type=int, help=f"dövüşçü sayısı (varsayılan {VARSAYILAN_SAYI})")
    g.add_argument("--hizli", action="store_true", help=f"{HIZLI_SAYI} dövüşçü")
    g.add_argument("--mini", action="store_true", help=f"{MINI_SAYI} dövüşçü")
    boy.add_argument("--dalga", type=int, default=VARSAYILAN_DALGA, help="dalga başına alt-ajan")

    s = alt.add_parser("tahmin", parents=[boy], help="tur, çağrı ve dalga sayısı; hiçbir şey yazmaz")
    s.set_defaults(fn=k_tahmin)
    s = alt.add_parser("kur", parents=[boy], help="donanımları dağıt, kurayı çek, clash.json yaz")
    s.add_argument("--tohum", type=int)
    s.add_argument("--gorev-dosyasi", required=True)
    s.add_argument("--red-dosyasi", help="kullanıcının reddettiği cevap")
    s.set_defaults(fn=k_kur)
    for ad, fn, yardim in (
        ("adim", k_adim, "sırada ne var"),
        ("brifler", k_brifler, "mevcut aşamanın briflerini yaz ve dalgalar halinde listele"),
        ("cekil", k_cekil, "iki kez başarısız olan işleri doldur (hakemler hariç)"),
        ("maclar", k_maclar, "mevcut turun maçları"),
        ("say", k_say, "hakem kararlarını kaydet"),
        ("ilerle", k_ilerle, "kaybedenleri ele ve sonraki turun kurasını çek"),
        ("tablo", k_tablo, "şu ana kadarki durum"),
        ("sampiyon", k_sampiyon, "ayakta kalan son cevap ve oraya nasıl geldiği"),
    ):
        s = alt.add_parser(ad, parents=[kosu_sec], help=yardim)
        s.set_defaults(fn=fn)
    s = alt.add_parser("elle", parents=[kosu_sec], help="bir maç sonucunu elle kaydet")
    s.add_argument("mac")
    s.add_argument("kazanan")
    s.add_argument("--gerekce")
    s.set_defaults(fn=k_elle)
    s = alt.add_parser("gorsel", parents=[kosu_sec], help="turnuva ağacını HTML sayfası olarak yaz")
    s.add_argument("--ac", action="store_true", help="sayfayı tarayıcıda aç")
    s.add_argument("--paylas", action="store_true", help="paylaşılabilir artifact sürümünü de yaz")
    s.set_defaults(fn=k_gorsel)
    s = alt.add_parser("donanim", parents=[kosu_sec], help="bir dövüşçünün donanımı ve durumu")
    s.add_argument("dovuscu")
    s.set_defaults(fn=k_donanim)
    return p


def main(argv=None):
    args = ayristirici().parse_args(argv)
    if not hasattr(args, "kosu"):
        args.kosu = None
    try:
        args.fn(args)
    except ClashHatasi as hata:
        print(f"clash: {hata}", file=sys.stderr)
        return 1
    if args.komut not in ("tahmin", "gorsel"):
        try:
            gorsel_yaz(durumu_yukle(args.kosu))  # canlı sayfa her komuttan sonra tazelenir
        except Exception:  # sayfa yazılamazsa turnuva yine de sürer
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
