
from __future__ import annotations

from PyQt5.QtCore import QDate
from PyQt5.QtWidgets import QMessageBox, QTableWidgetItem

from modeller import DogrulamaHata
from veritabani import MongoBaglantiHatası


def bilgi(parent, baslik: str, mesaj: str) -> None:
    QMessageBox.information(parent, baslik, mesaj)


def uyari(parent, baslik: str, mesaj: str) -> None:
    QMessageBox.warning(parent, baslik, mesaj)


def soru(parent, baslik: str, mesaj: str) -> bool:
    cevap = QMessageBox.question(
        parent, baslik, mesaj, QMessageBox.Yes | QMessageBox.No, QMessageBox.No
    )
    return cevap == QMessageBox.Yes


def hata_goster(parent, hata: Exception) -> None:

    if isinstance(hata, DogrulamaHata):
        uyari(parent, "Geçersiz giriş", str(hata))
    elif isinstance(hata, MongoBaglantiHatası):
        uyari(parent, "Veritabanı hatası", str(hata))
    else:
        uyari(parent, "Beklenmeyen hata", f"İşlem tamamlanamadı:\n{hata}")


def islem_yap(parent, fonksiyon, basari_mesaji: str | None = None) -> bool:

    try:
        sonuc = fonksiyon()
    except Exception as hata:
        hata_goster(parent, hata)
        return False
    if basari_mesaji:
        bilgi(parent, "İşlem tamamlandı", basari_mesaji)
    return True


def qdate_to_str(tarih: QDate) -> str:
    return tarih.toString("yyyy-MM-dd") if tarih.isValid() else ""


def str_to_qdate(metin: str) -> QDate:
    return QDate.fromString(metin or "", "yyyy-MM-dd")


def hucre(deger) -> QTableWidgetItem:

    return QTableWidgetItem("" if deger is None else str(deger))


def tablo_doldur(tablo, satirlar: list[list], sutun_genislikleri: list[int] | None = None) -> None:

    tablo.setRowCount(len(satirlar))
    for satir_no, satir in enumerate(satirlar):
        for sutun_no, deger in enumerate(satir):
            if sutun_no < tablo.columnCount():
                tablo.setItem(satir_no, sutun_no, hucre(deger))
    if sutun_genislikleri:
        for sutun_no, genislik in enumerate(sutun_genislikleri):
            if sutun_no < tablo.columnCount():
                tablo.setColumnWidth(sutun_no, genislik)
    tablo.clearSelection()
    tablo.setCurrentCell(-1, -1)


class TemelEkran:


    ana = None

    @property
    def db(self):
        if self.ana is None or self.ana.db is None:
            raise MongoBaglantiHatası(
                "MongoDB bağlantısı kurulu değil.\n\n"
                "Ayarlar ekranından MongoDB URI ve veritabanı adını kontrol edip "
                "'Ayarları Kaydet ve Bağlan' düğmesine basın."
            )
        return self.ana.db

    def yenile(self) -> None:
        raise NotImplementedError

    def durum_mesaji(self, mesaj: str) -> None:
        if self.ana is not None:
            self.ana.statusBar().showMessage(mesaj)
