"""skills/clash/clash.py testleri. Çalıştır: python3 -m unittest discover -s tests -v"""

import collections
import contextlib
import io
import json
import os
import random
import re
import sys
import tempfile
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(KOK, "skills", "clash"))

import clash  # noqa: E402

VERI = clash.donanimlari_yukle()


def oku(yol):
    with open(yol, encoding="utf-8") as fh:
        return fh.read()


def cli(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        kod = clash.main(list(argv))
    return kod, out.getvalue(), err.getvalue()


class GeciciDizinde(unittest.TestCase):
    def setUp(self):
        self._eski = os.getcwd()
        self._tmp = tempfile.TemporaryDirectory()
        os.chdir(self._tmp.name)
        with open("gorev.md", "w", encoding="utf-8") as fh:
            fh.write("Bir bisiklet dükkanı için iki satırlık slogan yaz.\n<<gorev>> ve {süslü} aynen kalsın.\n")
        with open("reddedilen.md", "w", encoding="utf-8") as fh:
            fh.write("Bisiklet. Bizde var.\n")

    def tearDown(self):
        os.chdir(self._eski)
        self._tmp.cleanup()

    def kur(self, *ek):
        kod, _, err = cli("kur", "--gorev-dosyasi", "gorev.md", *ek)
        self.assertEqual(kod, 0, err)
        return clash.durumu_yukle()


def sahte_ajanlar(durum, asama, rng):
    """Bir aşamanın alt-ajanlarının yerine geçer: eksik her çıktıyı yazar."""
    if asama == "final":
        clash.finali_hazirla(durum)
        clash.durumu_kaydet(durum)
    for is_ in clash.eksik_isler(durum, clash.asama_isleri(durum, asama)):
        for goreli in is_["ciktilar"]:
            yol = clash.kosu_yolu(durum, goreli)
            if asama in ("karar", "final"):
                if asama == "karar":
                    _, m = clash.maci_bul(durum, is_["mac"])
                    a, b = m["a"], m["b"]
                else:
                    a, b = "X", "Y"
                govde = {
                    "puanlar": {x: dict({k: rng.randint(0, 10) for k in clash.AGIRLIKLAR}, ko=False)
                                for x in (a, b)},
                    "kazanan": a, "gerekce": "test", "atlatilan": ["s1"], "acik": {a: [], b: []},
                }
                clash.metin_yaz(yol, json.dumps(govde))
            else:
                clash.metin_yaz(yol, f"{is_['id']} çıktısı\n")


def surdur(test, rng, en_fazla=500):
    """Bütün clash'i sahte ajanlarla CLI üzerinden yürütür. Son durumu döner."""
    for _ in range(en_fazla):
        durum = clash.durumu_yukle()
        ne, _, _ = clash.siradaki(durum)
        if ne == "bitti":
            return durum
        if ne in ("say", "ilerle"):
            kod, _, err = cli(ne)
            test.assertEqual(kod, 0, err)
            continue
        kod, _, err = cli("brifler")
        test.assertEqual(kod, 0, err)
        sahte_ajanlar(clash.durumu_yukle(), ne, rng)
    test.fail("clash hiç bitmedi")


class TamClash(GeciciDizinde):
    def boyut_dene(self, n, tohum, red=False):
        ek = ["--sayi", str(n), "--tohum", str(tohum)]
        if red:
            ek += ["--red-dosyasi", "reddedilen.md"]
        self.kur(*ek)
        durum = surdur(self, random.Random(tohum))
        self.assertIsNotNone(durum["sampiyon"])
        self.assertEqual(len(clash.ayaktakiler(durum)), 1)
        self.assertEqual(len(durum["elenenler"]), n - 1)
        gercek = sum(1 for t in durum["turlar"] for m in t["maclar"] if m["b"] is not None)
        self.assertEqual(gercek, n - 1)
        self.assertEqual(len(durum["turlar"]), len(clash.tur_tablosu(n)))
        if red:
            self.assertIn("sampiyon_kazandi", durum["final"]["sonuc"])
        kod, out, err = cli("sampiyon")
        self.assertEqual(kod, 0, err)
        self.assertIn(durum["sampiyon"], out)
        return durum

    def test_64_dovuscu(self):
        self.boyut_dene(64, 1)

    def test_baylar_ve_finalle_100_dovuscu(self):
        durum = self.boyut_dene(100, 7, red=True)
        ilk = durum["turlar"][0]["maclar"]
        self.assertEqual(sum(1 for m in ilk if m["b"] is None), 28)
        self.assertTrue(all(m["b"] is not None for t in durum["turlar"][1:] for m in t["maclar"]))

    def test_tek_ve_kucuk_boyutlar(self):
        for n in (2, 3, 5, 7, 9, 17):
            with self.subTest(n=n):
                self.boyut_dene(n, n)

    def test_tek_dovuscu(self):
        durum = self.boyut_dene(1, 3, red=True)
        self.assertEqual(durum["sampiyon"], "d001")
        self.assertEqual(durum["turlar"], [])


class Dagitici(unittest.TestCase):
    def test_uzay(self):
        self.assertEqual(clash.donanim_uzayi(VERI), 16 * 10 * 12)

    def test_her_yerde_benzersiz_ve_dengeli(self):
        boylar = {"bakis": len(VERI["bakislar"]), "yontem": len(VERI["yontemler"]),
                  "oncelik": len(VERI["oncelikler"])}
        for tohum in (0, 1, 99):
            for n in (1, 2, 7, 8, 16, 31, 64, 100, 128):
                kartlar = clash.dagit(n, tohum, VERI)
                self.assertEqual(len({tuple(c.values()) for c in kartlar}), n)
                for anahtar, boy in boylar.items():
                    sayim = collections.Counter(c[anahtar] for c in kartlar)
                    alt = min(sayim.values()) if len(sayim) == boy else 0
                    self.assertLessEqual(max(sayim.values()) - alt, 1, (tohum, n, anahtar))

    def test_64_her_kaydi_kullanir(self):
        kartlar = clash.dagit(64, 5, VERI)
        for eksen in clash.EKSENLER:
            kullanilan = {c[clash.EKSEN_ANAHTARI[eksen]] for c in kartlar}
            self.assertEqual(kullanilan, {o["id"] for o in VERI[eksen]})

    def test_ayni_tohum_ayni_dagitim(self):
        self.assertEqual(clash.dagit(40, 11, VERI), clash.dagit(40, 11, VERI))
        self.assertNotEqual(clash.dagit(40, 11, VERI), clash.dagit(40, 12, VERI))

    def test_sinirlar(self):
        with self.assertRaises(clash.ClashHatasi):
            clash.dagit(0, 1, VERI)
        with self.assertRaises(clash.ClashHatasi):
            clash.dagit(clash.donanim_uzayi(VERI) + 1, 1, VERI)

    def test_ilk_tur_rakipleri_farkli_bakis_kullanir(self):
        for tohum in range(5):
            kartlar = dict(zip(clash.dovuscu_kimlikleri(64), clash.dagit(64, tohum, VERI)))
            for m in clash.ilk_turu_cek(kartlar, tohum):
                self.assertNotEqual(kartlar[m["a"]]["bakis"], kartlar[m["b"]]["bakis"])


class Plan(unittest.TestCase):
    def test_sayilar(self):
        for n, tur, cagri, dalga in ((128, 7, 763, 88), (64, 6, 379, 49), (16, 4, 91, 16),
                                     (8, 3, 43, 10), (100, 7, 595, 72)):
            p = clash.plan(n, 10)
            self.assertEqual((len(p["turlar"]), p["cagri"], p["dalga"]), (tur, cagri, dalga), n)

    def test_mac_sayisi_her_zaman_n_eksi_bir(self):
        for n in range(1, 129):
            self.assertEqual(sum(m for _, m, _ in clash.tur_tablosu(n)), max(0, n - 1))


class Puanlama(unittest.TestCase):
    def puan(self, **kw):
        taban = {k: 5 for k in clash.AGIRLIKLAR}
        taban["ko"] = False
        taban.update(kw)
        return taban

    def test_agirliklar_puan_kartiyla_ayni(self):
        metin = oku(clash.PUAN_KARTI_YOLU)
        satirlar = dict((k, int(w)) for k, w in re.findall(r"^\| \S+ \| (\w+) \| (\d+) \|", metin, re.M))
        self.assertEqual(satirlar, clash.AGIRLIKLAR)
        self.assertEqual(sum(clash.AGIRLIKLAR.values()), 100)

    def test_toplam(self):
        self.assertEqual(clash.agirlikli_toplam(self.puan()), 50.0)
        self.assertEqual(clash.agirlikli_toplam({k: 10 for k in clash.AGIRLIKLAR}), 100.0)

    def test_puanlar_hakem_secimini_gecersiz_kilar(self):
        k = {"puanlar": {"d001": self.puan(dogruluk=9), "d002": self.puan()}, "kazanan": "d002"}
        self.assertEqual(clash.hukum(k, "d001", "d002")[0], "d001")

    def test_ko_kurali(self):
        k = {"puanlar": {"d001": self.puan(dogruluk=10, uygunluk=10, ko=True), "d002": self.puan()}}
        self.assertEqual(clash.hukum(k, "d001", "d002")[:2], ("d002", "ko kuralı"))

    def test_esitlik_bozma(self):
        k = {"puanlar": {"d001": self.puan(), "d002": self.puan()},
             "acik": {"d001": ["x", "y"], "d002": ["x"]}}
        self.assertEqual(clash.hukum(k, "d001", "d002")[0], "d002")
        # aynı toplam (50), farklı doğruluk: 6*30 + 5*25 + 5*20 + 3*15 + 5*10 = 500
        k = {"puanlar": {"d001": self.puan(dogruluk=6, uygulanabilirlik=3), "d002": self.puan()}}
        self.assertEqual(clash.agirlikli_toplam(k["puanlar"]["d001"]), 50.0)
        self.assertEqual(clash.hukum(k, "d001", "d002")[:2], ("d001", "eşitlik: daha yüksek doğruluk"))

    def test_eksik_puanlarda_hakem_secimi(self):
        k = {"puanlar": {"d001": {"dogruluk": 9}}, "kazanan": "d002"}
        self.assertEqual(clash.hukum(k, "d001", "d002")[0], "d002")
        self.assertIsNone(clash.hukum({"puanlar": {}}, "d001", "d002"))
        self.assertIsNone(clash.hukum({"kazanan": "d001 ya da d002"}, "d001", "d002"))

    def test_gevsek_json(self):
        metin = 'Buyrun:\n```json\n{"kazanan": "d001"}\n```\n'
        self.assertEqual(clash.gevsek_json(metin), {"kazanan": "d001"})
        self.assertIsNone(clash.gevsek_json("burada json yok"))


class Brifler(GeciciDizinde):
    def test_her_acilis_brifi_ayni_gorevi_ve_kendi_donanimini_tasir(self):
        durum = self.kur("--sayi", "16", "--tohum", "4")
        cli("brifler")
        gorev = oku(clash.kosu_yolu(durum, "gorev.md")).rstrip()
        bas_isareti = "----- GÖREV (her dövüşçü için aynı) -----\n"
        gorulen = set()
        for d in durum["donanimlar"]:
            brif = oku(clash.kosu_yolu(durum, clash.yol_brif(f"acilis-{d}")))
            bas = brif.index(bas_isareti) + len(bas_isareti)
            son = brif.index("\n----- GÖREVİN SONU -----")
            self.assertEqual(brif[bas:son], gorev)
            self.assertNotRegex(brif.replace(gorev, ""), r"<<[a-z_]+>>")
            gorulen.add(brif[brif.index("----- DONANIMIN -----"):])
        self.assertEqual(len(gorulen), 16)

    def test_dovusculerin_benzersiz_adlari_var_ve_briflerde_gorunur(self):
        durum = self.kur("--sayi", "128", "--tohum", "3")
        adlar = list(durum["adlar"].values())
        self.assertEqual(len(set(adlar)), 128)
        cli("brifler")
        d = "d001"
        brif = oku(clash.kosu_yolu(durum, clash.yol_brif(f"acilis-{d}")))
        self.assertIn(f"Adın: {durum['adlar'][d]}.", brif)
        self.assertIn(f"HAZIR {durum['adlar'][d]} ", brif)
        self.assertEqual(clash.adlari_yerlestir(durum, "d001 kazandı"), f"{durum['adlar'][d]} kazandı")

    def test_ek_uyumu(self):
        durum = {"adlar": {"d001": "Sessiz Kurt", "d002": "Ak Boğa", "d003": "Gece Tilki", "d004": "Demir Şahin"}}
        metin = "d001'in sloganı, d002'nin satırı, d003'e karşı, d004'ten iyi, d001'i yendi, d002'yi geçti"
        self.assertEqual(clash.adlari_yerlestir(durum, metin),
                         "Sessiz Kurt'un sloganı, Ak Boğa'nın satırı, Gece Tilki'ye karşı, "
                         "Demir Şahin'den iyi, Sessiz Kurt'u yendi, Ak Boğa'yı geçti")

    def test_sablonlar_yuklenir(self):
        self.assertEqual(set(clash.sablonlari_yukle()), set(clash.SABLONLAR))

    def test_asama_sirasi_korunur(self):
        self.kur("--sayi", "4", "--tohum", "1")
        _, out, _ = cli("adim")
        self.assertIn("AÇILIŞ", out)
        kod, _, err = cli("ilerle")
        self.assertEqual(kod, 1)
        self.assertIn("karara bağlanmadı", err)

    def test_final_kordur(self):
        self.kur("--sayi", "2", "--tohum", "8", "--red-dosyasi", "reddedilen.md")
        rng = random.Random(1)
        for _ in range(20):
            durum = clash.durumu_yukle()
            ne, _, _ = clash.siradaki(durum)
            if ne == "final":
                break
            if ne in ("say", "ilerle"):
                cli(ne)
            else:
                cli("brifler")
                sahte_ajanlar(clash.durumu_yukle(), ne, rng)
        cli("brifler")
        durum = clash.durumu_yukle()
        brif = oku(clash.kosu_yolu(durum, clash.yol_brif("final")))
        yollar = brif.split("Cevap X:")[1].split("Nasıl hakemlik")[0]
        self.assertNotIn("reddedilen", yollar)
        self.assertNotIn("yeni-", yollar)
        taraf = durum["final"]["sampiyon_tarafi"]
        diger = "Y" if taraf == "X" else "X"
        self.assertEqual(oku(clash.kosu_yolu(durum, f"final/{diger}.md")), "Bisiklet. Bizde var.\n")


class Kurtarma(GeciciDizinde):
    def test_okunamayan_karar_kenara_konur_ve_tekrar_calisir(self):
        self.kur("--sayi", "2", "--tohum", "2")
        rng = random.Random(0)
        for asama in ("acilis", "saldiri", "karsilik"):
            cli("brifler")
            sahte_ajanlar(clash.durumu_yukle(), asama, rng)
        durum = clash.durumu_yukle()
        clash.metin_yaz(clash.kosu_yolu(durum, clash.yol_karar(1, "t1-m01")), "hakem lafı dolandırdı")
        _, out, _ = cli("say")
        self.assertIn("okunamadı", out)
        self.assertEqual(clash.siradaki(clash.durumu_yukle())[0], "karar")

    def test_cekilme_ve_hukmen_galibiyet(self):
        durum = self.kur("--sayi", "2", "--tohum", "2")
        d1, d2 = list(durum["donanimlar"])
        clash.metin_yaz(clash.kosu_yolu(durum, clash.yol_cevap(d1)), "gerçek bir cevap\n")
        kod, _, err = cli("cekil")
        self.assertEqual(kod, 0, err)
        rng = random.Random(0)
        cli("brifler")
        sahte_ajanlar(clash.durumu_yukle(), "saldiri", rng)
        # d2'nin karşılığı iki kez başarısız: ÇIKTI YOK cevabını korur ve hükmen kaybeder
        durum = clash.durumu_yukle()
        m = durum["turlar"][0]["maclar"][0]
        clash.metin_yaz(clash.kosu_yolu(durum, clash.yol_karsilik(1, m["id"], d1)), "tamam\n")
        clash.metin_yaz(clash.kosu_yolu(durum, clash.yol_yeni(1, m["id"], d1)), "daha iyi cevap\n")
        cli("cekil")
        self.assertEqual(clash.siradaki(clash.durumu_yukle())[0], "say")
        cli("say")
        m = clash.durumu_yukle()["turlar"][0]["maclar"][0]
        self.assertEqual((m["kazanan"], m["kaynak"]), (d1, "hükmen"))

    def test_hakemler_cekilemez(self):
        self.kur("--sayi", "2", "--tohum", "2")
        rng = random.Random(0)
        for asama in ("acilis", "saldiri", "karsilik"):
            cli("brifler")
            sahte_ajanlar(clash.durumu_yukle(), asama, rng)
        kod, _, err = cli("cekil")
        self.assertEqual(kod, 1)
        self.assertIn("asla", err)

    def test_elle_sadece_gercek_yarismacilar(self):
        durum = self.kur("--sayi", "4", "--tohum", "2")
        m = durum["turlar"][0]["maclar"][0]
        self.assertEqual(cli("elle", m["id"], "d999")[0], 1)
        kod, _, err = cli("elle", m["id"], m["a"], "--gerekce", "kullanıcı istedi")
        self.assertEqual(kod, 0, err)

    def test_kur_hatali_girdiyi_reddeder(self):
        self.assertEqual(cli("kur", "--gorev-dosyasi", "yok.md")[0], 1)
        self.assertEqual(cli("kur", "--gorev-dosyasi", "gorev.md", "--sayi", "0")[0], 1)
        self.assertEqual(cli("kur", "--gorev-dosyasi", "gorev.md", "--sayi", "129")[0], 1)
        self.assertEqual(cli("kur", "--gorev-dosyasi", "gorev.md", "--hizli", "--tohum", "1")[0], 0)
        self.assertEqual(len(clash.durumu_yukle()["donanimlar"]), 16)


if __name__ == "__main__":
    unittest.main()
