
from __future__ import annotations

from pathlib import Path

from PyQt5 import uic
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QFileDialog, QWidget

from disa_aktar import oyuncu_listesi_csv
from modeller import Eslesme, Oyuncu, PuanTablosu
from .yardimci import TemelEkran, bilgi, islem_yap, soru, tablo_doldur

UI_DOSYASI = Path(__file__).resolve().parent.parent / "ui" / "oyuncu_ekrani.ui"


class OyuncuEkrani(QWidget, TemelEkran):


    def __init__(self, ana) -> None:
        super().__init__()
        uic.loadUi(str(UI_DOSYASI), self)
        self.ana = ana
        self.secili_id: str | None = None
        self._liste: list[dict] = []
        self._bagla()
        self._temizle_form()

    def _bagla(self) -> None:
        self.btnOyuncuKaydet.clicked.connect(self.kaydet)
        self.btnOyuncuGuncelle.clicked.connect(self.guncelle)
        self.btnOyuncuSil.clicked.connect(self.sil)
        self.btnOyuncuTemizle.clicked.connect(self._temizle_form)
        self.btnFiltrele.clicked.connect(self._listele)
        self.lineEditArama.returnPressed.connect(self._listele)
        self.btnFiltreTemizle.clicked.connect(self._filtreyi_temizle)
        self.tableWidgetOyuncular.itemSelectionChanged.connect(self._secim_degisti)
        self.btnOyuncuCSV.clicked.connect(self.csv_aktar)


    def _form_verisi(self) -> Oyuncu | None:
        try:
            return Oyuncu(
                ad_soyad=self.lineEditAdSoyad.text(),
                uye_no=self.lineEditUyeNo.text(),
                kulup=self.comboBoxKulup.currentText().strip(),
                seviye=self.spinBoxSeviye.value(),
                durum=self.comboBoxDurum.currentText(),
                telefon=self.lineEditTelefon.text(),
            )
        except Exception as hata:
            self.ana.hata_goster(self, hata)
            return None

    def _temizle_form(self) -> None:
        self.secili_id = None
        self.lineEditAdSoyad.clear()
        self.lineEditUyeNo.clear()
        self.comboBoxKulup.setCurrentIndex(0)
        self.spinBoxSeviye.setValue(1200)
        self.comboBoxDurum.setCurrentText("Aktif")
        self.lineEditTelefon.clear()
        self.btnOyuncuGuncelle.setEnabled(False)
        self.btnOyuncuSil.setEnabled(False)
        self.tableWidgetOyuncular.clearSelection()
        self.lineEditAdSoyad.setFocus()

    def _filtreyi_temizle(self) -> None:
        self.lineEditArama.clear()
        self.comboBoxKulupFiltre.setCurrentText("Tümü")
        self.comboBoxDurumFiltre.setCurrentText("Tümü")
        self.spinBoxMinSeviye.setValue(0)
        self._listele()

    def _combo_doldur(self, combo, degerler: list[str], varsayilan: str) -> None:
        mevcut = combo.currentText()
        combo.blockSignals(True)
        combo.clear()
        combo.addItems(degerler)
        tercih = mevcut if mevcut in degerler else varsayilan
        idx = combo.findText(tercih)
        combo.setCurrentIndex(max(0, idx))
        combo.blockSignals(False)

    def yenile(self) -> None:
        if self.ana.db is None:
            self._combo_doldur(self.comboBoxKulup, ["Kütahya Satranç"], "Kütahya Satranç")
            self._combo_doldur(self.comboBoxKulupFiltre, ["Tümü"], "Tümü")
            self._liste = []
            tablo_doldur(self.tableWidgetOyuncular, [])
            self.labelFiltreSonuc.setText("Veritabanı bağlantısı yok")
            return
        kulupler = self.db.kulup_listesi() or ["Kütahya Satranç"]
        self._combo_doldur(self.comboBoxKulup, kulupler, kulupler[0])
        self._combo_doldur(self.comboBoxKulupFiltre, ["Tümü"] + kulupler, "Tümü")
        self._listele()

    def _puan_tablosu(self) -> PuanTablosu:
        oyuncular = [Oyuncu.from_dict(o) for o in self.db.oyunculari_getir()]
        turnuvalar = self.db.turnuvalari_getir()
        eslesme_verileri = self.db.eslesmeleri_getir(turnuva_id=turnuvalar[0]["id"]) if turnuvalar else []
        eslesmeler = [Eslesme.from_dict(e) for e in eslesme_verileri]
        return PuanTablosu(oyuncular, eslesmeler)

    def _listele(self) -> None:
        tablo = self.tableWidgetOyuncular
        if self.ana.db is None:
            self._liste = []
            tablo_doldur(tablo, [])
            self.labelFiltreSonuc.setText("0 kayıt")
            return
        try:
            self._liste = self.db.oyunculari_getir(
                arama=self.lineEditArama.text(),
                kulup=self.comboBoxKulupFiltre.currentText(),
                durum=self.comboBoxDurumFiltre.currentText(),
                min_seviye=self.spinBoxMinSeviye.value(),
            )
            puan_tablosu = self._puan_tablosu()
        except Exception as hata:
            self.ana.hata_goster(self, hata)
            return

        satirlar = []
        for o in self._liste:
            satir = puan_tablosu.oyuncu_satiri(o["id"])
            satirlar.append(
                [
                    o.get("uye_no", ""),
                    o.get("ad_soyad", ""),
                    o.get("kulup", ""),
                    o.get("seviye", ""),
                    o.get("durum", ""),
                    o.get("kayit_tarihi", ""),
                    satir.galibiyet if satir else 0,
                    satir.beraberlik if satir else 0,
                    satir.maglubiyet if satir else 0,
                    satir.puan if satir else 0,
                ]
            )
        tablo_doldur(tablo, satirlar, [95, 175, 175, 80, 80, 105, 50, 50, 50, 65])
        for satir_no, o in enumerate(self._liste):
            tablo.item(satir_no, 0).setData(Qt.UserRole, o["id"])
        self.labelFiltreSonuc.setText(f"{len(self._liste)} kayıt listeleniyor")
        self.durum_mesaji(f"Oyuncu listesi güncellendi: {len(self._liste)} kayıt")

    def _secim_degisti(self) -> None:
        satir = self.tableWidgetOyuncular.currentRow()
        if 0 <= satir < len(self._liste):
            o = self._liste[satir]
            self.secili_id = o["id"]
            self.lineEditAdSoyad.setText(o.get("ad_soyad", ""))
            self.lineEditUyeNo.setText(o.get("uye_no", ""))
            self._combo_doldur(self.comboBoxKulup, [o.get("kulup", "")], o.get("kulup", ""))
            self.spinBoxSeviye.setValue(int(o.get("seviye", 1200)))
            self.comboBoxDurum.setCurrentText(o.get("durum", "Aktif"))
            self.lineEditTelefon.setText(o.get("telefon", ""))
            self.btnOyuncuGuncelle.setEnabled(True)
            self.btnOyuncuSil.setEnabled(True)
        else:
            self.secili_id = None
            self.btnOyuncuGuncelle.setEnabled(False)
            self.btnOyuncuSil.setEnabled(False)


    def kaydet(self) -> None:
        oyuncu = self._form_verisi()
        if oyuncu is None:
            return

        def islem():
            self.db.oyuncu_ekle(oyuncu)

        if islem_yap(self, islem, f"'{oyuncu.ad_soyad}' kaydedildi."):
            self._temizle_form()
            self.ana.yenile_tum_ekranlar()

    def guncelle(self) -> None:
        if self.secili_id is None:
            return
        oyuncu = self._form_verisi()
        if oyuncu is None:
            return

        def islem():
            return self.db.oyuncu_guncelle(self.secili_id, oyuncu)

        if islem_yap(self, islem):
            self._temizle_form()
            self.ana.yenile_tum_ekranlar()
            bilgi(self, "Güncelleme", "Oyuncu bilgileri güncellendi.")

    def sil(self) -> None:
        if self.secili_id is None:
            return
        if not soru(
            self,
            "Oyuncuyu sil",
            "Seçili oyuncu silinecek.\nBu oyuncuya ait tüm eşleşmeler de silinecek. Onaylıyor musunuz?",
        ):
            return

        silinen = False
        mac_sayisi = 0

        def islem():
            nonlocal silinen, mac_sayisi
            silinen, mac_sayisi = self.db.oyuncu_sil(self.secili_id)

        if islem_yap(self, islem):
            self._temizle_form()
            self.ana.yenile_tum_ekranlar()
            bilgi(
                self,
                "Silme",
                f"Oyuncu silindi. İlişkili {mac_sayisi} eşleşme kaldırıldı."
                if silinen
                else "Oyuncu bulunamadı.",
            )

    def csv_aktar(self) -> None:
        if not self._liste:
            bilgi(self, "Dışa aktarma", "Aktarılacak oyuncu kaydı bulunamadı.")
            return
        yol, _ = QFileDialog.getSaveFileName(
            self, "Oyuncu Listesini Kaydet", "oyuncu_listesi.csv", "CSV Dosyası (*.csv)"
        )
        if not yol:
            return
        if islem_yap(self, lambda: oyuncu_listesi_csv(self._liste, self._puan_tablosu(), Path(yol))):
            bilgi(self, "Dışa aktarma", f"Oyuncu listesi kaydedildi:\n{yol}")
