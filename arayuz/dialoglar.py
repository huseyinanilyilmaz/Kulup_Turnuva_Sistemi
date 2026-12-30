
from __future__ import annotations

from pathlib import Path

from PyQt5 import uic
from PyQt5.QtWidgets import QDialog

from modeller import DogrulamaHata, Eslesme, Turnuva
from .yardimci import qdate_to_str, str_to_qdate, uyari

UI_KLASORU = Path(__file__).resolve().parent.parent / "ui"


class TurnuvaDialog(QDialog):


    def __init__(self, parent=None, turnuva: dict | None = None) -> None:
        super().__init__(parent)
        uic.loadUi(str(UI_KLASORU / "turnuva_dialog.ui"), self)
        self.turnuva_nesnesi: Turnuva | None = None
        self.setWindowTitle("Turnuva Düzenle" if turnuva else "Yeni Turnuva")

        if turnuva:
            self.lineEditTurnuvaAdi.setText(turnuva.get("ad", ""))
            self._combo_sec(self.comboBoxOyunTuru, turnuva.get("oyun_turu", "Satranç"))
            self.spinBoxTurSayisi.setValue(int(turnuva.get("tur_sayisi", 5)))
            self._combo_sec(self.comboBoxTurnuvaDurum, turnuva.get("durum", "Kayıt Açık"))
            self.dateEditBaslangic.setDate(
                str_to_qdate(turnuva.get("baslangic_tarihi", "")) or self.dateEditBaslangic.date()
            )
            self.lineEditAciklama.setText(turnuva.get("aciklama", ""))

        self.buttonBox.accepted.connect(self._kaydet)
        self.buttonBox.rejected.connect(self.reject)

    @staticmethod
    def _combo_sec(combo, deger: str) -> None:
        idx = combo.findText(deger)
        if idx >= 0:
            combo.setCurrentIndex(idx)
        else:
            combo.setEditText(deger)

    def _kaydet(self) -> None:
        try:
            self.turnuva_nesnesi = Turnuva(
                ad=self.lineEditTurnuvaAdi.text(),
                oyun_turu=self.comboBoxOyunTuru.currentText().strip(),
                tur_sayisi=self.spinBoxTurSayisi.value(),
                durum=self.comboBoxTurnuvaDurum.currentText(),
                baslangic_tarihi=qdate_to_str(self.dateEditBaslangic.date()),
                aciklama=self.lineEditAciklama.text(),
            )
        except DogrulamaHata as hata:
            uyari(self, "Geçersiz turnuva bilgisi", str(hata))
            return
        self.accept()


class SonucDialog(QDialog):


    def __init__(self, parent=None, eslesme: dict | None = None, oyuncu_adlari: dict | None = None) -> None:
        super().__init__(parent)
        uic.loadUi(str(UI_KLASORU / "sonuc_dialog.ui"), self)
        self.eslesme_nesnesi: Eslesme | None = None
        self.veri = dict(eslesme or {})
        adlar = oyuncu_adlari or {}

        self.labelTurMasa.setText(
            f"Tur {self.veri.get('tur_no', 1)}  •  Masa {self.veri.get('masa_no', 1)}"
        )
        self.labelOyuncu1.setText(f"1) {adlar.get(str(self.veri.get('oyuncu1_id')), 'Bilinmiyor')}")
        self.labelOyuncu2.setText(f"2) {adlar.get(str(self.veri.get('oyuncu2_id')), 'Bilinmiyor')}")

        self.comboBoxMacDurum.setCurrentText(self.veri.get("durum", "Planlandı"))
        if self.veri.get("skor1") is not None:
            self.spinBoxSkor1.setValue(int(self.veri["skor1"]))
        if self.veri.get("skor2") is not None:
            self.spinBoxSkor2.setValue(int(self.veri["skor2"]))
        if self.veri.get("oynanma_tarihi"):
            self.dateEditOynanma.setDate(str_to_qdate(self.veri["oynanma_tarihi"]))

        self.comboBoxMacDurum.currentTextChanged.connect(self._durum_degisti)
        self._durum_degisti(self.comboBoxMacDurum.currentText())
        self.buttonBox.accepted.connect(self._kaydet)
        self.buttonBox.rejected.connect(self.reject)

    def _durum_degisti(self, durum: str) -> None:
        tamamlandi = durum == "Tamamlandı"
        self.spinBoxSkor1.setEnabled(tamamlandi)
        self.spinBoxSkor2.setEnabled(tamamlandi)
        self.dateEditOynanma.setEnabled(tamamlandi)
        self.labelPuanBilgisi.setText(
            "Galibiyet: 3 puan | Beraberlik: 1 puan | Mağlubiyet: 0 puan"
            if tamamlandi
            else "Bu durumda skor kaydedilmez ve puan tablosuna yansımaz."
        )

    def _kaydet(self) -> None:
        tamamlandi = self.comboBoxMacDurum.currentText() == "Tamamlandı"
        try:
            self.eslesme_nesnesi = Eslesme(
                turnuva_id=str(self.veri.get("turnuva_id", "")),
                tur_no=int(self.veri.get("tur_no", 1)),
                oyuncu1_id=str(self.veri.get("oyuncu1_id", "")),
                oyuncu2_id=str(self.veri.get("oyuncu2_id")) if self.veri.get("oyuncu2_id") else None,
                masa_no=int(self.veri.get("masa_no", 1)),
                skor1=self.spinBoxSkor1.value() if tamamlandi else None,
                skor2=self.spinBoxSkor2.value() if tamamlandi else None,
                durum=self.comboBoxMacDurum.currentText(),
                oynanma_tarihi=qdate_to_str(self.dateEditOynanma.date()) if tamamlandi else "",
                id=self.veri.get("id"),
            )
        except DogrulamaHata as hata:
            uyari(self, "Geçersiz maç bilgisi", str(hata))
            return
        self.accept()
