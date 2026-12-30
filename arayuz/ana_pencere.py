
from __future__ import annotations

from pathlib import Path

from PyQt5 import uic
from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import QMainWindow

from config import ayarlari_yukle
from veritabani import MongoBaglantiHatası, MongoVeritabani
from .ana_panel import AnaPanel
from .ayarlar_ekrani import AyarlarEkrani
from .oyuncu_ekrani import OyuncuEkrani
from .rapor_ekrani import RaporEkrani
from .turnuva_ekrani import TurnuvaEkrani
from .yardimci import uyari

UI_DOSYASI = Path(__file__).resolve().parent.parent / "ui" / "ana_pencere.ui"

SAFA_ADLARI = ("ana", "oyuncular", "turnuvalar", "raporlar", "ayarlar")


class AnaPencere(QMainWindow):


    def __init__(self, db: MongoVeritabani | None = None, ayarlar: dict | None = None) -> None:
        super().__init__()
        uic.loadUi(str(UI_DOSYASI), self)
        self.ayarlar = dict(ayarlar or ayarlari_yukle())
        self.db = db
        self.baglanti_hatasi: str | None = None

        if self.db is None:
            self._baglan(self.ayarlar)

        self.ekran_ana_panel = AnaPanel(self)
        self.ekran_oyuncu = OyuncuEkrani(self)
        self.ekran_turnuva = TurnuvaEkrani(self)
        self.ekran_rapor = RaporEkrani(self)
        self.ekran_ayarlar = AyarlarEkrani(self)
        self.ekranlar = [
            self.ekran_ana_panel,
            self.ekran_oyuncu,
            self.ekran_turnuva,
            self.ekran_rapor,
            self.ekran_ayarlar,
        ]
        for ekran in self.ekranlar:
            self.stackedWidget.addWidget(ekran)

        self._bagla()
        self.yenile_tum_ekranlar()
        self.sayfa_degistir("ayarlar" if self.db is None else "ana")
        if self.baglanti_hatasi:
            QTimer.singleShot(150, self._baglanti_uyarisi_goster)

    def _bagla(self) -> None:
        self.btnAnaPanel.clicked.connect(lambda: self.sayfa_degistir("ana"))
        self.btnOyuncular.clicked.connect(lambda: self.sayfa_degistir("oyuncular"))
        self.btnTurnuvalar.clicked.connect(lambda: self.sayfa_degistir("turnuvalar"))
        self.btnRaporlar.clicked.connect(lambda: self.sayfa_degistir("raporlar"))
        self.btnAyarlar.clicked.connect(lambda: self.sayfa_degistir("ayarlar"))

    def _baglan(self, ayarlar: dict) -> None:
        try:
            self.db = MongoVeritabani(
                ayarlar["mongo_uri"],
                ayarlar["veritabani_adi"],
                int(ayarlar.get("baglanti_zamani_ms", 3000)),
            )
            self.baglanti_hatasi = None
        except MongoBaglantiHatası as hata:
            self.db = None
            self.baglanti_hatasi = str(hata)

    def baglantiyi_yenile(self, yeni_ayarlar: dict) -> None:
        if self.db is not None:
            self.db.kapat()
            self.db = None
        self.ayarlar = dict(yeni_ayarlar)
        self._baglan(self.ayarlar)
        self.yenile_tum_ekranlar()

    def _baglanti_uyarisi_goster(self) -> None:
        uyari(
            self,
            "MongoDB bağlantısı kurulamadı",
            (self.baglanti_hatasi or "")
            + "\n\nAyarlar ekranında bağlantı bilgilerini düzenleyip "
            "'Ayarları Kaydet ve Bağlan' düğmesine basabilirsiniz.",
        )

    def sayfa_degistir(self, anahtar: str) -> None:
        if anahtar not in SAFA_ADLARI:
            return
        indeks = SAFA_ADLARI.index(anahtar)
        self.stackedWidget.setCurrentIndex(indeks)
        butonlar = {
            "ana": self.btnAnaPanel,
            "oyuncular": self.btnOyuncular,
            "turnuvalar": self.btnTurnuvalar,
            "raporlar": self.btnRaporlar,
            "ayarlar": self.btnAyarlar,
        }
        for ad, buton in butonlar.items():
            buton.setStyleSheet(
                "background:#2563EB;" if ad == anahtar else ""
            )
        self.statusBar().showMessage(
            f"Ekran: {butonlar[anahtar].text().strip()}  |  "
            + ("MongoDB bağlı" if self.db else "MongoDB bağlantısı yok")
        )

    def yenile_tum_ekranlar(self) -> None:
        self.labelBaglantiDurumu.setText(
            "✅ MongoDB: bağlı" if self.db else "⛔ MongoDB: bağlantı yok"
        )
        for ekran in self.ekranlar:
            try:
                ekran.yenile()
            except Exception as hata:
                self.hata_goster(self, hata)

    @staticmethod
    def hata_goster(parent, hata: Exception) -> None:
        from .yardimci import hata_goster

        hata_goster(parent, hata)

    def closeEvent(self, event) -> None:
        if self.db is not None:
            self.db.kapat()
        super().closeEvent(event)
