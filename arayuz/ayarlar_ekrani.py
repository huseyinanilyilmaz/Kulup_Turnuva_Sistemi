
from __future__ import annotations

from pathlib import Path

from PyQt5 import uic
from PyQt5.QtWidgets import QWidget

from config import ayarlari_kaydet
from veritabani import MongoBaglantiHatası, MongoVeritabani
from .yardimci import TemelEkran, bilgi, hata_goster, islem_yap, soru, uyari

UI_DOSYASI = Path(__file__).resolve().parent.parent / "ui" / "ayarlar_ekrani.ui"


class AyarlarEkrani(QWidget, TemelEkran):


    def __init__(self, ana) -> None:
        super().__init__()
        uic.loadUi(str(UI_DOSYASI), self)
        self.ana = ana
        self._bagla()

    def _bagla(self) -> None:
        self.btnAyarKaydet.clicked.connect(self.ayarlari_kaydet_ve_baglan)
        self.btnBaglantiTest.clicked.connect(self.baglantiyi_test_et)
        self.btnOrnekVeri.clicked.connect(lambda: self.ana.ekran_ana_panel._ornek_veri())
        self.btnTemizleVeriler.clicked.connect(self.verileri_temizle)
        self.btnYedekCSV.clicked.connect(lambda: self.ana.ekran_rapor._puan_csv())

    def yenile(self) -> None:
        ayarlar = self.ana.ayarlar
        self.lineEditMongoURI.setText(ayarlar.get("mongo_uri", "mongodb://localhost:27017/"))
        self.lineEditDBAdi.setText(ayarlar.get("veritabani_adi", "kulup_turnuva_db"))
        if self.ana.db is None:
            self.labelBaglantiMesaj.setText("⛔ MongoDB bağlantısı kurulu değil.")
        else:
            self.labelBaglantiMesaj.setText(
                f"✅ Bağlı: {self.ana.ayarlar['mongo_uri']} / {self.ana.ayarlar['veritabani_adi']}"
            )

    def _form_ayarlari(self) -> dict | None:
        uri = self.lineEditMongoURI.text().strip()
        db_adi = self.lineEditDBAdi.text().strip()
        if not uri.startswith("mongodb://") and not uri.startswith("mongodb+srv://"):
            uyari(self, "Geçersiz URI", "MongoDB bağlantı adresi 'mongodb://' ile başlamalıdır.")
            return None
        if not db_adi or " " in db_adi:
            uyari(self, "Geçersiz veritabanı adı", "Veritabanı adı boş veya boşluklu olamaz.")
            return None
        return {
            "mongo_uri": uri,
            "veritabani_adi": db_adi,
            "baglanti_zamani_ms": int(self.ana.ayarlar.get("baglanti_zamani_ms", 3000)),
        }

    def ayarlari_kaydet_ve_baglan(self) -> None:
        yeni = self._form_ayarlari()
        if yeni is None:
            return
        ayarlari_kaydet(yeni)
        self.ana.baglantiyi_yenile(yeni)
        self.yenile()
        if self.ana.db is not None:
            bilgi(self, "Bağlantı başarılı", "Ayarlar kaydedildi ve MongoDB'ye bağlanıldı.")

    def baglantiyi_test_et(self) -> None:
        yeni = self._form_ayarlari()
        if yeni is None:
            return
        try:
            test_db = MongoVeritabani(
                yeni["mongo_uri"], yeni["veritabani_adi"], yeni["baglanti_zamani_ms"]
            )
            test_db.kapat()
        except MongoBaglantiHatası as hata:
            hata_goster(self, hata)
            self.labelBaglantiMesaj.setText("⛔ Test başarısız.")
            return
        self.labelBaglantiMesaj.setText("✅ Test başarılı: MongoDB sunucusuna ulaşıldı.")
        bilgi(self, "Bağlantı testi", "MongoDB sunucusuna başarıyla bağlanıldı.")

    def verileri_temizle(self) -> None:
        if not soru(
            self,
            "Tüm verileri temizle",
            "Oyuncular, turnuvalar ve tüm eşleşmeler kalıcı olarak silinecek.\n"
            "Bu işlem geri alınamaz. Onaylıyor musunuz?",
        ):
            return
        if islem_yap(self, lambda: self.db.tum_verileri_temizle()):
            self.ana.yenile_tum_ekranlar()
            bilgi(self, "Temizleme", "Veritabanındaki tüm kayıtlar silindi.")
