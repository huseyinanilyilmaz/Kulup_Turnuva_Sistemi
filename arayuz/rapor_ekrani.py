
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Qt5Agg")
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PyQt5 import uic
from PyQt5.QtWidgets import QFileDialog, QVBoxLayout, QWidget

from disa_aktar import eslesmeler_csv, puan_durumu_csv
from modeller import Eslesme, Oyuncu, PuanTablosu
from .yardimci import TemelEkran, bilgi, islem_yap, tablo_doldur

matplotlib.rcParams["font.family"] = "DejaVu Sans"
matplotlib.rcParams["axes.unicode_minus"] = False

UI_DOSYASI = Path(__file__).resolve().parent.parent / "ui" / "rapor_ekrani.ui"


class GrafikCanvas(FigureCanvas):

    def __init__(self, parent=None) -> None:
        self.figure = Figure(figsize=(5, 3.6), dpi=100)
        super().__init__(self.figure)
        self.setParent(parent)
        self.setMinimumHeight(260)


class RaporEkrani(QWidget, TemelEkran):


    def __init__(self, ana) -> None:
        super().__init__()
        uic.loadUi(str(UI_DOSYASI), self)
        self.ana = ana
        self._kanvas_puan = self._grafik_kur(self.widgetGrafikPuan)
        self._kanvas_sonuc = self._grafik_kur(self.widgetGrafikSonuc)
        self._kanvas_tur = self._grafik_kur(self.widgetGrafikTur)
        self._puan_tablosu: PuanTablosu | None = None
        self._eslesmeler: list[dict] = []
        self._bagla()

    @staticmethod
    def _grafik_kur(kapsayici: QWidget) -> GrafikCanvas:
        kanvas = GrafikCanvas(kapsayici)
        duzen = QVBoxLayout(kapsayici)
        duzen.setContentsMargins(0, 0, 0, 0)
        duzen.addWidget(kanvas)
        return kanvas

    def _bagla(self) -> None:
        self.btnRaporla.clicked.connect(self._raporla)
        self.comboBoxRaporTurnuva.currentIndexChanged.connect(lambda _: self._raporla())
        self.btnPuanCSV.clicked.connect(self._puan_csv)
        self.btnMacCSV.clicked.connect(self._mac_csv)

    def yenile(self) -> None:
        self._yukleniyor = True
        onceki = self.comboBoxRaporTurnuva.currentText()
        self.comboBoxRaporTurnuva.blockSignals(True)
        self.comboBoxRaporTurnuva.clear()
        if self.ana.db is None:
            self.comboBoxRaporTurnuva.addItem("Bağlantı yok")
        else:
            self.comboBoxRaporTurnuva.addItem("Tüm Turnuvalar")
            for t in self.db.turnuvalari_getir():
                self.comboBoxRaporTurnuva.addItem(t.get("ad", "Turnuva"), t["id"])
            idx = self.comboBoxRaporTurnuva.findText(onceki)
            self.comboBoxRaporTurnuva.setCurrentIndex(max(0, idx))
        self.comboBoxRaporTurnuva.blockSignals(False)
        self._yukleniyor = False
        self._raporla()

    def _secili_veriler(self) -> tuple[list[dict], list[dict], str]:
        if self.ana.db is None:
            return [], [], ""
        tum_oyuncular = self.db.oyunculari_getir()
        secili_id = self.comboBoxRaporTurnuva.currentData()
        if secili_id:
            tum_maclar = self.db.eslesmeleri_getir(turnuva_id=str(secili_id))
            ad = self.comboBoxRaporTurnuva.currentText()
        else:
            tum_maclar = self.db.eslesmeleri_getir()
            ad = "Tüm Turnuvalar"
        return tum_oyuncular, tum_maclar, ad

    def _puan_tablosu_olustur(self, oyuncular: list[dict], maclar: list[dict]) -> PuanTablosu:
        return PuanTablosu(
            [Oyuncu.from_dict(o) for o in oyuncular],
            [Eslesme.from_dict(e) for e in maclar],
        )

    def _raporla(self) -> None:
        if getattr(self, "_yukleniyor", False) or self.ana.db is None:
            tablo_doldur(self.tableWidgetPuanDurumu, [])
            self.labelRaporOzet.setText("Veritabanı bağlantısı kurulu değil.")
            self._bos_grafikler()
            return
        try:
            oyuncular, self._eslesmeler, turnuva_adi = self._secili_veriler()
            self._puan_tablosu = self._puan_tablosu_olustur(oyuncular, self._eslesmeler)
        except Exception as hata:
            self.ana.hata_goster(self, hata)
            return

        liste = self._puan_tablosu.sirali_liste()
        satirlar = [satir.kayit_satiri(sira) for sira, satir in enumerate(liste, 1)]
        tablo_doldur(self.tableWidgetPuanDurumu, satirlar, [50, 190, 160, 45, 45, 45, 45, 65, 65])
        ozet = self._puan_tablosu.ozet()
        self.labelRaporOzet.setText(
            f"Turnuva: {turnuva_adi}  |  Lider: {ozet['lider']}  |  "
            f"Oyuncu: {ozet['oyuncu_sayisi']}  |  Oynanan maç: {ozet['oynanan_mac']}  |  "
            f"Galibiyet: {ozet['galibiyet']}  |  Beraberlik: {ozet['beraberlik']}"
        )
        self._grafikleri_ciz(liste, self._eslesmeler)
        self.durum_mesaji("Rapor ve grafikler güncellendi.")

    def _bos_grafikler(self) -> None:
        for kanvas in (self._kanvas_puan, self._kanvas_sonuc, self._kanvas_tur):
            kanvas.figure.clear()
            eksen = kanvas.figure.add_subplot(111)
            eksen.text(0.5, 0.5, "Görüntülenecek veri yok", ha="center", va="center")
            eksen.axis("off")
            kanvas.draw()

    def _grafikleri_ciz(self, satirlar: list, eslesmeler: list[dict]) -> None:

        self._kanvas_puan.figure.clear()
        eksen = self._kanvas_puan.figure.add_subplot(111)
        if satirlar:
            ilk = list(reversed(satirlar[:10]))
            eksen.barh(
                [f"{s.oyuncu.ad_soyad}" for s in ilk],
                [s.puan for s in ilk],
                color="#2563EB",
            )
            eksen.set_xlabel("Puan")
            eksen.set_title("Puan Durumu (İlk 10)")
            eksen.grid(axis="x", alpha=0.3)
            self._kanvas_puan.figure.tight_layout()
        else:
            eksen.text(0.5, 0.5, "Henüz oyuncu yok", ha="center", va="center")
            eksen.axis("off")
        self._kanvas_puan.draw()


        self._kanvas_sonuc.figure.clear()
        eksen = self._kanvas_sonuc.figure.add_subplot(111)
        tamamlanan = [e for e in eslesmeler if e.get("durum") == "Tamamlandı"]
        beraberlik = sum(1 for e in tamamlanan if e.get("skor1") == e.get("skor2"))
        galibiyet = len(tamamlanan) - beraberlik
        bay = sum(1 for e in eslesmeler if e.get("durum") == "Bay")
        planli = sum(1 for e in eslesmeler if e.get("durum") == "Planlandı")
        degerler = [galibiyet, beraberlik, bay, planli]
        etiketler = ["Galibiyet", "Beraberlik", "Bay", "Planlandı"]
        renkler = ["#059669", "#F59E0B", "#7C3AED", "#94A3B8"]
        if sum(degerler):
            secili = [(d, e, r) for d, e, r in zip(degerler, etiketler, renkler) if d]
            eksen.bar(
                [x[1] for x in secili],
                [x[0] for x in secili],
                color=[x[2] for x in secili],
            )
            eksen.set_ylabel("Eşleşme sayısı")
            eksen.set_title("Sonuç Dağılımı")
            eksen.grid(axis="y", alpha=0.3)
            for i, (d, _, _) in enumerate(secili):
                eksen.text(i, d + 0.1, str(d), ha="center")
            self._kanvas_sonuc.figure.tight_layout()
        else:
            eksen.text(0.5, 0.5, "Henüz eşleşme yok", ha="center", va="center")
            eksen.axis("off")
        self._kanvas_sonuc.draw()


        self._kanvas_tur.figure.clear()
        eksen = self._kanvas_tur.figure.add_subplot(111)
        turlar = sorted({int(e.get("tur_no", 0)) for e in eslesmeler})
        if turlar:
            tamam = [
                sum(1 for e in eslesmeler if e.get("tur_no") == t and e.get("durum") in ("Tamamlandı", "Bay"))
                for t in turlar
            ]
            bekle = [
                sum(1 for e in eslesmeler if e.get("tur_no") == t and e.get("durum") not in ("Tamamlandı", "Bay"))
                for t in turlar
            ]
            eksen.bar([f"Tur {t}" for t in turlar], tamam, color="#2563EB", label="Tamamlanan")
            eksen.bar([f"Tur {t}" for t in turlar], bekle, bottom=tamam, color="#CBD5E1", label="Bekleyen")
            eksen.set_ylabel("Eşleşme sayısı")
            eksen.set_title("Tur Bazlı İlerleme")
            eksen.legend(fontsize=8)
            eksen.grid(axis="y", alpha=0.3)
            self._kanvas_tur.figure.tight_layout()
        else:
            eksen.text(0.5, 0.5, "Tur verisi yok", ha="center", va="center")
            eksen.axis("off")
        self._kanvas_tur.draw()


    def _puan_csv(self) -> None:
        if self._puan_tablosu is None or not self._puan_tablosu.sirali_liste():
            bilgi(self, "Dışa aktarma", "Aktarılacak puan durumu bulunamadı.")
            return
        yol, _ = QFileDialog.getSaveFileName(
            self, "Puan Tablosunu Kaydet", "puan_durumu.csv", "CSV Dosyası (*.csv)"
        )
        if yol and islem_yap(
            self,
            lambda: puan_durumu_csv(self._puan_tablosu, Path(yol), self.comboBoxRaporTurnuva.currentText()),
        ):
            bilgi(self, "Dışa aktarma", f"Puan tablosu kaydedildi:\n{yol}")

    def _mac_csv(self) -> None:
        if not self._eslesmeler:
            bilgi(self, "Dışa aktarma", "Aktarılacak eşleşme bulunamadı.")
            return
        yol, _ = QFileDialog.getSaveFileName(
            self, "Fikstürü Kaydet", "fikstur.csv", "CSV Dosyası (*.csv)"
        )
        if not yol:
            return
        adlar = {o["id"]: o["ad_soyad"] for o in self.db.oyunculari_getir()}
        if islem_yap(self, lambda: eslesmeler_csv(self._eslesmeler, adlar, Path(yol))):
            bilgi(self, "Dışa aktarma", f"Fikstür kaydedildi:\n{yol}")
