
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import mongomock
from pymongo.errors import ServerSelectionTimeoutError

PROJE_KOKU = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJE_KOKU))

from modeller import Eslesme, Oyuncu, Turnuva
from veritabani import MongoBaglantiHatası, MongoVeritabani


class MongoKatmaniTestleri(unittest.TestCase):
    def setUp(self):
        with patch("veritabani.MongoClient", mongomock.MongoClient):
            self.db = MongoVeritabani("mongodb://localhost:27017/", "test_kulup_db")

    def test_baglanti_ve_index(self):
        self.assertIsNotNone(self.db.db)
        self.assertIn("oyuncular", self.db.db.list_collection_names())

    def test_baglanti_hatasi(self):
        with patch("veritabani.MongoClient", side_effect=ServerSelectionTimeoutError("timeout")):
            with self.assertRaises(MongoBaglantiHatası) as bağlam:
                MongoVeritabani("mongodb://localhost:27017/", "test")
        self.assertIn("MongoDB sunucusuna bağlanılamadı", str(bağlam.exception))

    def test_oyuncu_crud_arama_ve_tekil_uye_no(self):
        o1 = Oyuncu("Deniz Aksoy", "KLP-101", "Kütahya Satranç", 1800)
        o2 = Oyuncu("Ece Yılmaz", "KLP-102", "Dumlupınar Kulübü", 1400, durum="Pasif")
        id1 = self.db.oyuncu_ekle(o1)
        id2 = self.db.oyuncu_ekle(o2)
        self.assertEqual(len(self.db.oyunculari_getir()), 2)
        self.assertEqual(self.db.oyuncu_getir(id1)["ad_soyad"], "Deniz Aksoy")
        self.assertEqual(len(self.db.oyunculari_getir(arama="aksoy")), 1)
        self.assertEqual(len(self.db.oyunculari_getir(arama="KLP-102")), 1)
        self.assertEqual(len(self.db.oyunculari_getir(arama="a.b*")), 0)  # regex escape
        self.assertEqual(len(self.db.oyunculari_getir(kulup="Kütahya Satranç")), 1)
        self.assertEqual(len(self.db.oyunculari_getir(durum="Pasif")), 1)
        self.assertEqual(len(self.db.oyunculari_getir(min_seviye=1500)), 1)
        self.assertEqual(self.db.kulup_listesi(), ["Dumlupınar Kulübü", "Kütahya Satranç"])

        self.assertTrue(self.db.oyuncu_guncelle(id2, Oyuncu("Ece Yılmaz", "KLP-102", seviye=1550, durum="Aktif")))
        self.assertEqual(self.db.oyuncu_getir(id2)["seviye"], 1550)
        with self.assertRaises(Exception):
            self.db.oyuncu_ekle(Oyuncu("Tekrar Eden", "KLP-101"))
        self.assertFalse(self.db.oyuncu_guncelle("gecersiz-id", o1))
        silindi, _ = self.db.oyuncu_sil(id1)
        self.assertTrue(silindi)
        self.assertIsNone(self.db.oyuncu_getir(id1))

    def test_turnuva_eslesme_crud_ve_cascade(self):
        tid = self.db.turnuva_ekle(Turnuva("Bahar Kupası", tur_sayisi=3))
        o1 = self.db.oyuncu_ekle(Oyuncu("Ali Yılmaz", "KLP-1"))
        o2 = self.db.oyuncu_ekle(Oyuncu("Ayşe Demir", "KLP-2"))
        eid = self.db.eslesme_ekle(
            Eslesme(tid, 1, o1, o2, masa_no=1, skor1=2, skor2=1, durum="Tamamlandı")
        )
        maclar = self.db.eslesmeleri_getir(turnuva_id=tid, tur_no=1)
        self.assertEqual(len(maclar), 1)
        self.assertEqual(maclar[0]["turnuva_id"], tid)  # ObjectId -> str dönüşümü
        self.assertEqual(maclar[0]["id"], eid)
        self.assertTrue(
            self.db.eslesme_guncelle(
                eid, Eslesme(tid, 1, o1, o2, masa_no=1, skor1=1, skor2=1, durum="Tamamlandı")
            )
        )
        self.assertEqual(self.db.eslesme_getir(eid)["skor1"], 1)
        self.assertEqual(self.db.tur_eslesmelerini_sil(tid, 1), 1)
        self.assertTrue(self.db.turnuva_guncelle(tid, Turnuva("Bahar Kupası", tur_sayisi=4)))
        self.assertEqual(self.db.turnuva_getir(tid)["tur_sayisi"], 4)
        silindi, _ = self.db.turnuva_sil(tid)
        self.assertTrue(silindi)

        eid2 = self.db.eslesme_ekle(Eslesme("yok", 1, o1, o2, durum="Planlandı"))
        self.db.eslesme_sil(eid2)
        self.assertEqual(self.db.eslesmeleri_getir(), [])

    def test_oyuncu_sil_cascade(self):
        o1 = self.db.oyuncu_ekle(Oyuncu("Ali Yılmaz", "KLP-1"))
        o2 = self.db.oyuncu_ekle(Oyuncu("Ayşe Demir", "KLP-2"))
        tid = self.db.turnuva_ekle(Turnuva("Test"))
        self.db.eslesme_ekle(Eslesme(tid, 1, o1, o2, durum="Planlandı"))
        silindi, mac = self.db.oyuncu_sil(o1)
        self.assertTrue(silindi)
        self.assertEqual(mac, 1)
        self.assertEqual(self.db.eslesmeleri_getir(), [])

    def test_ornek_veri_ve_temizleme(self):
        o, t, m = self.db.ornek_veri_yukle()
        self.assertEqual((o, t, m), (10, 1, 5))
        # İkinci çağrı mevcut kayıtları tekrar eklemez
        self.assertEqual(self.db.ornek_veri_yukle(), (0, 0, 0))
        self.db.tum_verileri_temizle()
        self.assertEqual(self.db.oyunculari_getir(), [])
        self.assertEqual(self.db.turnuvalari_getir(), [])
        self.assertEqual(self.db.eslesmeleri_getir(), [])


if __name__ == "__main__":
    unittest.main()
