
from __future__ import annotations

from datetime import date
from pathlib import Path

from PyQt5 import uic
from PyQt5.QtWidgets import QWidget

from .yardimci import TemelEkran, bilgi, islem_yap, soru, tablo_doldur

UI_DOSYASI = Path(__file__).resolve().parent.parent / "ui" / "ana_panel.ui"


class AnaPanel(QWidget, TemelEkran):


    def __init__(self, ana) -> None:
        super().__init__()
        uic.loadUi(str(UI_DOSYASI), self)
        self.ana = ana
        self.labelTarih.setText(date.today().strftime("%d %B %Y"))
        self._bagla()

    def _bagla(self) -> None:
        self.btnHizliOyuncu.clicked.connect(lambda: self.ana.sayfa_degistir("oyuncular"))
        self.btnHizliTurnuva.clicked.connect(lambda: self.ana.sayfa_degistir("turnuvalar"))
        self.btnHizliRapor.clicked.connect(lambda: self.ana.sayfa_degistir("raporlar"))
        self.btnHizliEslestir.clicked.connect(self._hizli_eslestir)
        self.btnOrnekVeri.clicked.connect(self._ornek_veri)

    def _hizli_eslestir(self) -> None:
        self.ana.sayfa_degistir("turnuvalar")
        self.ana.ekran_turnuva.tur_uret()

    def _ornek_veri(self) -> None:
        if not soru(
            self,
            "Örnek veri yükle",
            "Sentetik örnek oyuncular ve turnuva yüklenecek.\n"
            "Mevcut kayıtlar korunur. Devam edilsin mi?",
        ):
            return

        def islem():
            o, t, m = self.db.ornek_veri_yukle()
            return f"Eklenen: {o} oyuncu, {t} turnuva, {m} eşleşme."

        if islem_yap(self, islem):
            self.ana.yenile_tum_ekranlar()
            bilgi(self, "Örnek veri", "Örnek veriler başarıyla yüklendi.")

    def yenile(self) -> None:
        if self.ana.db is None:
            self.labelKartOyuncu.setText("-")
            self.labelKartTurnuva.setText("-")
            self.labelKartMac.setText("-")
            self.labelKartTur.setText("-")
            self.labelAktifTurnuva.setText("Bağlantı yok")
            self.labelTurnuvaDurum.setText("-")
            self.labelTurBilgisi.setText("-")
            self.labelKatilimciSayisi.setText("-")
            self.labelSonTurDurumu.setText("-")
            tablo_doldur(self.tableWidgetSonMaclar, [])
            return

        oyuncular = self.db.oyunculari_getir()
        turnuvalar = self.db.turnuvalari_getir()
        aktifler = [o for o in oyuncular if o.get("durum") == "Aktif"]
        self.labelKartOyuncu.setText(str(len(oyuncular)))
        self.labelKartTurnuva.setText(str(len(turnuvalar)))

        turnuva = turnuvalar[0] if turnuvalar else None
        eslesmeler = self.db.eslesmeleri_getir(turnuva_id=turnuva["id"]) if turnuva else []
        tamamlanan = [e for e in eslesmeler if e.get("durum") in ("Tamamlandı", "Bay")]
        self.labelKartMac.setText(str(len(tamamlanan)))
        tur_no = self.ana.ekran_turnuva.secili_tur_no()
        self.labelKartTur.setText(f"{tur_no}/{turnuva.get('tur_sayisi', '-')}" if turnuva else "-")

        if turnuva:
            self.labelAktifTurnuva.setText(turnuva.get("ad", "-"))
            self.labelTurnuvaDurum.setText(turnuva.get("durum", "-"))
            self.labelTurBilgisi.setText(f"1 / {turnuva.get('tur_sayisi', '?')}")
            self.labelKatilimciSayisi.setText(str(len(aktifler)))
            tur_maclar = [e for e in eslesmeler if e.get("tur_no") == tur_no]
            tamam = sum(1 for e in tur_maclar if e.get("durum") in ("Tamamlandı", "Bay"))
            self.labelSonTurDurumu.setText(
                f"Tur {tur_no}: {tamam}/{len(tur_maclar)} tamamlandı" if tur_maclar else "Eşleşme oluşturulmadı"
            )
        else:
            self.labelAktifTurnuva.setText("Henüz turnuva yok")
            self.labelTurnuvaDurum.setText("-")
            self.labelTurBilgisi.setText("-")
            self.labelKatilimciSayisi.setText(str(len(aktifler)))
            self.labelSonTurDurumu.setText("-")

        adlar = {o["id"]: o["ad_soyad"] for o in oyuncular}
        satirlar = []
        for e in sorted(eslesmeler, key=lambda x: (x.get("tur_no", 0), x.get("masa_no", 0)), reverse=True)[:12]:
            skor = f"{e.get('skor1')}-{e.get('skor2')}" if e.get("skor1") is not None else "-"
            satirlar.append(
                [
                    e.get("tur_no"),
                    e.get("masa_no"),
                    adlar.get(str(e.get("oyuncu1_id")), "?"),
                    adlar.get(str(e.get("oyuncu2_id")), "Bay") if e.get("oyuncu2_id") else "Bay",
                    skor,
                    e.get("durum"),
                ]
            )
        tablo_doldur(self.tableWidgetSonMaclar, satirlar, [55, 55, 190, 190, 70, 110])
