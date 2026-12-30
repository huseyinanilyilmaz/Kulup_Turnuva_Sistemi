

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

PROJE_KOKU = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJE_KOKU))

from PyQt5.QtWidgets import QApplication, QDialog, QFileDialog, QMessageBox

from arayuz import AnaPencere
from arayuz.dialoglar import SonucDialog, TurnuvaDialog
from tests.sahte_veritabani import SahteVeritabani

UYGULAMA = QApplication.instance() or QApplication(sys.argv)


class ArayuzTestleri(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._eski = (
            QMessageBox.information,
            QMessageBox.warning,
            QMessageBox.question,
            QFileDialog.getSaveFileName,
            TurnuvaDialog.exec_,
            SonucDialog.exec_,
        )
        QMessageBox.information = staticmethod(lambda *a, **k: QMessageBox.Ok)
        QMessageBox.warning = staticmethod(lambda *a, **k: QMessageBox.Ok)
        QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)
        QFileDialog.getSaveFileName = staticmethod(
            lambda *a, **k: (str(Path(tempfile.gettempdir()) / "test_cikti.csv"), "CSV (*.csv)")
        )

        def turnuva_exec(self):
            if not self.lineEditTurnuvaAdi.text().strip():
                self.lineEditTurnuvaAdi.setText("Test Kupası")
            self._kaydet()
            return QDialog.Accepted if self.turnuva_nesnesi else QDialog.Rejected

        def sonuc_exec(self):
            self.comboBoxMacDurum.setCurrentText("Tamamlandı")
            self.spinBoxSkor1.setValue(3)
            self.spinBoxSkor2.setValue(1)
            self._kaydet()
            return QDialog.Accepted if self.eslesme_nesnesi else QDialog.Rejected

        TurnuvaDialog.exec_ = turnuva_exec
        SonucDialog.exec_ = sonuc_exec

    @classmethod
    def tearDownClass(cls):
        (
            QMessageBox.information,
            QMessageBox.warning,
            QMessageBox.question,
            QFileDialog.getSaveFileName,
            TurnuvaDialog.exec_,
            SonucDialog.exec_,
        ) = cls._eski

    def setUp(self):
        self.db = SahteVeritabani()
        self.ana = AnaPencere(
            db=self.db,
            ayarlar={"mongo_uri": "mongodb://localhost:27017/", "veritabani_adi": "test_db"},
        )
        self.ana.show()

    def tearDown(self):
        self.ana.close()

    def test_ekran_sayisi_ve_gecisler(self):
        self.assertEqual(self.ana.stackedWidget.count(), 5)
        for i, ad in enumerate(("ana", "oyuncular", "turnuvalar", "raporlar", "ayarlar")):
            self.ana.sayfa_degistir(ad)
            self.assertEqual(self.ana.stackedWidget.currentIndex(), i)

    def test_ornek_veri_ve_dashboard(self):
        self.ana.ekran_ana_panel._ornek_veri()
        self.assertEqual(len(self.db.oyunculari_getir()), 10)
        self.assertEqual(len(self.db.turnuvalari_getir()), 1)
        self.assertEqual(len(self.db.eslesmeleri_getir()), 5)
        self.assertEqual(self.ana.ekran_ana_panel.labelKartOyuncu.text(), "10")
        self.assertEqual(self.ana.ekran_ana_panel.tableWidgetSonMaclar.rowCount(), 5)

    def test_oyuncu_crud_ve_dogrulama_arayuzden(self):
        ekran = self.ana.ekran_oyuncu
        ekran.lineEditAdSoyad.setText("Test Oyuncu")
        ekran.lineEditUyeNo.setText("KLP-999")
        ekran.spinBoxSeviye.setValue(1650)
        ekran.kaydet()
        self.assertEqual(len(self.db.oyunculari_getir()), 1)
        self.assertEqual(ekran.tableWidgetOyuncular.rowCount(), 1)


        ekran.lineEditAdSoyad.clear()
        ekran.kaydet()
        self.assertEqual(len(self.db.oyunculari_getir()), 1)

        ekran.tableWidgetOyuncular.selectRow(0)
        ekran.lineEditAdSoyad.setText("Güncel Test Oyuncu")
        ekran.guncelle()
        self.assertEqual(self.db.oyunculari_getir()[0]["ad_soyad"], "Güncel Test Oyuncu")


        ekran.lineEditArama.setText("Güncel")
        ekran._listele()
        self.assertEqual(ekran.tableWidgetOyuncular.rowCount(), 1)
        ekran.lineEditArama.setText("Bulunmayan")
        ekran._listele()
        self.assertEqual(ekran.tableWidgetOyuncular.rowCount(), 0)
        ekran._filtreyi_temizle()

        ekran.csv_aktar()
        self.assertTrue(Path(tempfile.gettempdir(), "test_cikti.csv").exists())

    def test_turnuva_ve_akilli_eslestirme_arayuzden(self):
        self.db.ornek_veri_yukle()
        self.ana.yenile_tum_ekranlar()
        ekran = self.ana.ekran_turnuva
        self.assertEqual(ekran.comboBoxTurnuva.count(), 1)
        tur1 = self.db.eslesmeleri_getir(tur_no=1)
        ciftler1 = {frozenset((e["oyuncu1_id"], e["oyuncu2_id"])) for e in tur1}

        ekran.spinBoxTurNo.setValue(2)
        ekran.tur_uret()
        tur2 = self.db.eslesmeleri_getir(tur_no=2)
        self.assertEqual(len(tur2), 5)
        self.assertEqual(ekran.tableWidgetEslestirmeler.rowCount(), 5)
        self.assertEqual(ekran.listWidgetTurGorunumu.count(), 5)
        self.assertFalse(
            any(frozenset((e["oyuncu1_id"], e["oyuncu2_id"])) in ciftler1 for e in tur2)
        )


        ekran.tableWidgetEslestirmeler.selectRow(0)
        ekran.sonuc_gir()
        ilk_mac = self.db.eslesmeleri_getir(tur_no=2)[0]
        self.assertEqual(ilk_mac["durum"], "Tamamlandı")
        self.assertEqual((ilk_mac["skor1"], ilk_mac["skor2"]), (3, 1))


        ekran.turnuva_ekle()
        self.assertEqual(len(self.db.turnuvalari_getir()), 2)

    def test_rapor_ve_grafikler(self):
        self.db.ornek_veri_yukle()
        self.ana.yenile_tum_ekranlar()
        ekran = self.ana.ekran_rapor
        self.assertEqual(ekran.tableWidgetPuanDurumu.rowCount(), 10)
        self.assertIn("Lider:", ekran.labelRaporOzet.text())
        ekran._puan_csv()
        ekran._mac_csv()
        self.assertTrue(Path(tempfile.gettempdir(), "test_cikti.csv").exists())

    def test_ayarlar_ekrani(self):
        ekran = self.ana.ekran_ayarlar
        ekran.yenile()
        self.assertEqual(ekran.lineEditDBAdi.text(), "test_db")
        self.assertIn("Bağlı", ekran.labelBaglantiMesaj.text())


if __name__ == "__main__":
    unittest.main()
