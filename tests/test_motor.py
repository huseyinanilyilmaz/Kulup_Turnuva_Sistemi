
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

PROJE_KOKU = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJE_KOKU))

from disa_aktar import eslesmeler_csv, oyuncu_listesi_csv, puan_durumu_csv
from modeller import DogrulamaHata, Eslesme, Oyuncu, PuanTablosu, Turnuva
from motor import EslesmeMotoru
from tests.sahte_veritabani import SahteVeritabani


class ModelDogrulamaTestleri(unittest.TestCase):
    def test_bos_ad_ve_gecersiz_seviye(self):
        with self.assertRaises(DogrulamaHata):
            Oyuncu(" ", "KLP-1")
        with self.assertRaises(DogrulamaHata):
            Oyuncu("Deniz Aksoy", "KLP-1", seviye=5000)

    def test_gecersiz_tarih_ve_durum(self):
        with self.assertRaises(DogrulamaHata):
            Oyuncu("Deniz Aksoy", "KLP-1", kayit_tarihi="2026-02-31")
        with self.assertRaises(DogrulamaHata):
            Oyuncu("Deniz Aksoy", "KLP-1", durum="Bilinmiyor")

    def test_turnuva_kurallari(self):
        t = Turnuva("Kulüp Şampiyonası", tur_sayisi=3)
        self.assertTrue(t.tur_olusturulabilir_mi(1)[0])
        self.assertFalse(t.tur_olusturulabilir_mi(4)[0])
        t.durum = "Tamamlandı"
        self.assertFalse(t.tur_olusturulabilir_mi(1)[0])

    def test_eslesme_puan_ve_dogrulama(self):
        e = Eslesme("t1", 1, "o1", "o2", skor1=2, skor2=1, durum="Tamamlandı")
        self.assertEqual(e.puanlari(), (3, 0))
        beraberlik = Eslesme("t1", 1, "o1", "o2", skor1=1, skor2=1, durum="Tamamlandı")
        self.assertEqual(beraberlik.puanlari(), (1, 1))
        with self.assertRaises(DogrulamaHata):
            Eslesme("t1", 1, "o1", "o1", skor1=1, skor2=0, durum="Tamamlandı")
        with self.assertRaises(DogrulamaHata):
            Eslesme("t1", 1, "o1", None, durum="Tamamlandı")
        bay = Eslesme("t1", 1, "o1", None, durum="Bay")
        self.assertEqual(bay.puanlari(), (1, 0))

    def test_model_donusum_dongusu(self):
        o = Oyuncu("Deniz Aksoy", "KLP-1", seviye=1500, id="abc")
        self.assertEqual(Oyuncu.from_dict(o.to_dict() | {"id": "abc"}).seviye, 1500)
        t = Turnuva("Bahar Kupası", tur_sayisi=4, id="t1")
        self.assertEqual(Turnuva.from_dict(t.to_dict() | {"id": "t1"}).tur_sayisi, 4)


class PuanTablosuTestleri(unittest.TestCase):
    def setUp(self):
        self.oyuncular = [
            Oyuncu("Ali Yılmaz", "KLP-1", seviye=1500, id="o1"),
            Oyuncu("Ayşe Demir", "KLP-2", seviye=1400, id="o2"),
            Oyuncu("Bora Kaya", "KLP-3", seviye=1300, id="o3"),
        ]
        self.eslesmeler = [
            Eslesme("t1", 1, "o1", "o2", skor1=2, skor2=0, durum="Tamamlandı"),
            Eslesme("t1", 1, "o3", None, durum="Bay"),
            Eslesme("t1", 2, "o1", "o3", skor1=1, skor2=1, durum="Tamamlandı"),
            Eslesme("t1", 2, "o2", "o3", durum="Planlandı"),
        ]

    def test_siralama_ve_istatistik(self):
        tablo = PuanTablosu(self.oyuncular, self.eslesmeler)
        sirali = tablo.sirali_liste()
        self.assertEqual([s.oyuncu.id for s in sirali[:2]], ["o1", "o3"])
        self.assertEqual(sirali[0].puan, 4)
        self.assertEqual(sirali[0].galibiyet, 1)
        self.assertEqual(sirali[0].beraberlik, 1)
        self.assertEqual(sirali[1].puan, 2)
        self.assertEqual(sirali[1].oynanan, 1)
        self.assertEqual(sirali[2].puan, 0)
        self.assertEqual(tablo.ozet()["oynanan_mac"], 2)


class EslesmeMotoruTestleri(unittest.TestCase):
    def setUp(self):
        self.oyuncular = [
            Oyuncu(f"Oyuncu {i}", f"KLP-{i}", "Kulüp A" if i % 2 else "Kulüp B", 1200 + 50 * i, id=f"o{i}")
            for i in range(1, 9)
        ]

    def test_ilk_tur_eslesmeleri(self):
        motor = EslesmeMotoru(self.oyuncular, [], "t1", 1, "Puan")
        eslesmeler, uyarilar = motor.eslesme_uret()
        self.assertEqual(len(eslesmeler), 4)
        katilanlar = [e.oyuncu1_id for e in eslesmeler] + [e.oyuncu2_id for e in eslesmeler]
        self.assertEqual(sorted(katilanlar), sorted(o.id for o in self.oyuncular))
        self.assertTrue(all(e.durum == "Planlandı" for e in eslesmeler))
        self.assertEqual(sorted(e.masa_no for e in eslesmeler), [1, 2, 3, 4])

    def test_tekrar_eslesme_onlenir(self):
        onceki = [
            Eslesme("t1", 1, "o1", "o2", skor1=1, skor2=0, durum="Tamamlandı"),
            Eslesme("t1", 1, "o3", "o4", skor1=1, skor2=0, durum="Tamamlandı"),
            Eslesme("t1", 1, "o5", "o6", skor1=1, skor2=0, durum="Tamamlandı"),
            Eslesme("t1", 1, "o7", "o8", skor1=1, skor2=0, durum="Tamamlandı"),
        ]
        eslesmeler, _ = EslesmeMotoru(self.oyuncular, onceki, "t1", 2, "Puan").eslesme_uret()
        eski_ciftler = {frozenset((e.oyuncu1_id, e.oyuncu2_id)) for e in onceki}
        yeni_ciftler = [frozenset((e.oyuncu1_id, e.oyuncu2_id)) for e in eslesmeler]
        self.assertEqual(len(set(yeni_ciftler)), 4)
        self.assertFalse(any(c in eski_ciftler for c in yeni_ciftler))

    def test_tek_sayida_oyuncu_bay_verilir(self):
        tek = self.oyuncular[:5]
        eslesmeler, uyarilar = EslesmeMotoru(tek, [], "t1", 1, "Puan").eslesme_uret()
        self.assertEqual(len(eslesmeler), 3)  # 2 maç + 1 bay
        baylar = [e for e in eslesmeler if e.durum == "Bay"]
        self.assertEqual(len(baylar), 1)
        self.assertEqual(baylar[0].oyuncu1_id, "o1")  # en düşük seviyeli (1250)
        self.assertTrue(any("Bay" in u for u in uyarilar))

    def test_az_oyuncu_uyarisi(self):
        eslesmeler, uyarilar = EslesmeMotoru(self.oyuncular[:1], [], "t1", 1).eslesme_uret()
        self.assertEqual(eslesmeler, [])
        self.assertIn("en az 2 aktif oyuncu", uyarilar[0])

    def test_yontem_secenekleri(self):
        for yontem in ("Puan", "Seviye", "Rastgele"):
            eslesmeler, _ = EslesmeMotoru(self.oyuncular, [], "t1", 1, yontem).eslesme_uret()
            self.assertEqual(len(eslesmeler), 4)


class VeritabaniCrudTestleri(unittest.TestCase):
    def setUp(self):
        self.db = SahteVeritabani()

    def test_oyuncu_crud_ve_filtreleme(self):
        o1 = Oyuncu("Deniz Aksoy", "KLP-101", "Kütahya Satranç", 1800)
        o2 = Oyuncu("Ece Yılmaz", "KLP-102", "Dumlupınar Kulübü", 1400, durum="Pasif")
        id1 = self.db.oyuncu_ekle(o1)
        self.db.oyuncu_ekle(o2)
        self.assertEqual(len(self.db.oyunculari_getir()), 2)
        self.assertEqual(len(self.db.oyunculari_getir(arama="deniz")), 1)
        self.assertEqual(len(self.db.oyunculari_getir(kulup="Kütahya Satranç")), 1)
        self.assertEqual(len(self.db.oyunculari_getir(durum="Aktif")), 1)
        self.assertEqual(len(self.db.oyunculari_getir(min_seviye=1600)), 1)
        with self.assertRaises(DogrulamaHata):
            self.db.oyuncu_ekle(Oyuncu("Başka Bir Ad", "KLP-101"))
        self.assertTrue(self.db.oyuncu_guncelle(id1, Oyuncu("Deniz Aksoy", "KLP-101", seviye=1900)))
        self.assertEqual(self.db.oyuncu_getir(id1)["seviye"], 1900)
        silindi, _ = self.db.oyuncu_sil(id1)
        self.assertTrue(silindi)
        self.assertIsNone(self.db.oyuncu_getir(id1))

    def test_turnuva_ve_eslesme_crud_ve_cascade(self):
        self.db.ornek_veri_yukle()
        t = self.db.turnuvalari_getir()[0]
        oyuncular = self.db.oyunculari_getir()
        e = Eslesme(t["id"], 2, oyuncular[0]["id"], oyuncular[1]["id"], masa_no=1, durum="Planlandı")
        eid = self.db.eslesme_ekle(e)
        self.assertEqual(len(self.db.eslesmeleri_getir(turnuva_id=t["id"], tur_no=2)), 1)
        self.assertTrue(
            self.db.eslesme_guncelle(
                eid, Eslesme(t["id"], 2, oyuncular[0]["id"], oyuncular[1]["id"], 1, 2, 1, "Tamamlandı")
            )
        )
        self.assertEqual(self.db.eslesme_getir(eid)["skor1"], 2)
        self.assertEqual(self.db.tur_eslesmelerini_sil(t["id"], 2), 1)
        self.assertTrue(self.db.turnuva_guncelle(t["id"], Turnuva.from_dict(t | {"durum": "Tamamlandı"})))
        silindi, mac = self.db.turnuva_sil(t["id"])
        self.assertTrue(silindi)
        self.assertGreater(mac, 0)
        self.assertEqual(self.db.eslesmeleri_getir(), [])

    def test_csv_disa_aktar(self):
        self.db.ornek_veri_yukle()
        oyuncular = [Oyuncu.from_dict(o) for o in self.db.oyunculari_getir()]
        eslesmeler = [Eslesme.from_dict(e) for e in self.db.eslesmeleri_getir()]
        tablo = PuanTablosu(oyuncular, eslesmeler)
        with tempfile.TemporaryDirectory() as klasor:
            k = Path(klasor)
            p1 = puan_durumu_csv(tablo, k / "puan.csv", "Test Turnuvası")
            p2 = eslesmeler_csv(self.db.eslesmeleri_getir(), {o.id: o.ad_soyad for o in oyuncular}, k / "fikstur.csv")
            p3 = oyuncu_listesi_csv(self.db.oyunculari_getir(), tablo, k / "oyuncu.csv")
            self.assertIn("Deniz Aksoy", p1.read_text(encoding="utf-8-sig"))
            self.assertIn("Masa", p2.read_text(encoding="utf-8-sig"))
            self.assertIn("KLP-101", p3.read_text(encoding="utf-8-sig"))


if __name__ == "__main__":
    unittest.main()
