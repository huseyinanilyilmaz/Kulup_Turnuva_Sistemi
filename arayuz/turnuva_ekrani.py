
from __future__ import annotations

from pathlib import Path

from PyQt5 import uic
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QListWidgetItem, QWidget

from modeller import Eslesme, Oyuncu, Turnuva
from motor import EslesmeMotoru
from .dialoglar import SonucDialog, TurnuvaDialog
from .yardimci import (
    TemelEkran,
    bilgi,
    islem_yap,
    soru,
    tablo_doldur,
    uyari,
)

UI_DOSYASI = Path(__file__).resolve().parent.parent / "ui" / "turnuva_ekrani.ui"


class TurnuvaEkrani(QWidget, TemelEkran):


    def __init__(self, ana) -> None:
        super().__init__()
        uic.loadUi(str(UI_DOSYASI), self)
        self.ana = ana
        self._yukleniyor = False
        self._eslesmeler: list[dict] = []
        self._bagla()

    def _bagla(self) -> None:
        self.comboBoxTurnuva.currentIndexChanged.connect(self._secim_degisti)
        self.spinBoxTurNo.valueChanged.connect(self._secim_degisti)
        self.comboBoxYontem.currentTextChanged.connect(lambda _: self._label_uyari_guncelle())
        self.btnTurnuvaEkle.clicked.connect(self.turnuva_ekle)
        self.btnTurnuvaDuzenle.clicked.connect(self.turnuva_duzenle)
        self.btnTurnuvaSil.clicked.connect(self.turnuva_sil)
        self.btnTurUret.clicked.connect(self.tur_uret)
        self.btnTurTemizle.clicked.connect(self.tur_temizle)
        self.btnSonucGir.clicked.connect(self.sonuc_gir)
        self.btnMacSil.clicked.connect(self.mac_sil)
        self.tableWidgetEslestirmeler.doubleClicked.connect(lambda _: self.sonuc_gir())
        self.tableWidgetEslestirmeler.itemSelectionChanged.connect(self._mac_secim_degisti)
        self.listWidgetTurGorunumu.itemSelectionChanged.connect(self._gorunum_secim_degisti)


    def secili_turnuva_id(self) -> str | None:
        veri = self.comboBoxTurnuva.currentData()
        return str(veri) if veri else None

    def secili_tur_no(self) -> int:
        return int(self.spinBoxTurNo.value())

    def _turnuva_verisi(self) -> dict | None:
        tid = self.secili_turnuva_id()
        if not tid or self.ana.db is None:
            return None
        try:
            return self.db.turnuva_getir(tid)
        except Exception as hata:
            self.ana.hata_goster(self, hata)
            return None

    def yenile(self) -> None:
        self._yukleniyor = True
        try:
            onceki = self.secili_turnuva_id()
            self.comboBoxTurnuva.clear()
            if self.ana.db is None:
                self.labelTurnuvaBilgi.setText("MongoDB bağlantısı yok.")
                self.labelTurSayisi.setText("-")
                self.labelAktifOyuncu.setText("0")
                self.labelTamamlananMac.setText("0")
                self.labelEslestirmeUyari.setText("")
                self._eslesmeler = []
                tablo_doldur(self.tableWidgetEslestirmeler, [])
                self.listWidgetTurGorunumu.clear()
                return
            turnuvalar = self.db.turnuvalari_getir()
            for t in turnuvalar:
                self.comboBoxTurnuva.addItem(f"{t.get('ad')} ({t.get('oyun_turu')})", t["id"])
            if turnuvalar:
                idx = self.comboBoxTurnuva.findData(onceki) if onceki else -1
                self.comboBoxTurnuva.setCurrentIndex(max(0, idx))
            self.spinBoxTurNo.setMaximum(turnuvalar[0].get("tur_sayisi", 20) if turnuvalar else 20)
        finally:
            self._yukleniyor = False
        self._secim_degisti()

    def _secim_degisti(self) -> None:
        if self._yukleniyor:
            return
        self._bilgi_guncelle()
        self._eslesmeleri_listele()

    def _bilgi_guncelle(self) -> None:
        t = self._turnuva_verisi()
        if t is None:
            self.labelTurnuvaBilgi.setText("Henüz turnuva seçilmedi veya oluşturulmadı.")
            self.labelTurSayisi.setText("-")
            self.labelAktifOyuncu.setText("0")
            self.labelTamamlananMac.setText("0")
            self.labelEslestirmeUyari.setText("")
            return
        self.spinBoxTurNo.setMaximum(int(t.get("tur_sayisi", 20)))
        self.labelTurnuvaBilgi.setText(f"{t.get('ad')} — {t.get('aciklama') or t.get('oyun_turu')}")
        self.labelTurSayisi.setText(f"{self.secili_tur_no()} / {t.get('tur_sayisi')}")
        try:
            aktif = [o for o in self.db.oyunculari_getir() if o.get("durum") == "Aktif"]
            maclar = self.db.eslesmeleri_getir(turnuva_id=t["id"])
        except Exception as hata:
            self.ana.hata_goster(self, hata)
            return
        tamamlanan = sum(1 for e in maclar if e.get("durum") in ("Tamamlandı", "Bay"))
        self.labelAktifOyuncu.setText(str(len(aktif)))
        self.labelTamamlananMac.setText(f"{tamamlanan} / {len(maclar)}")
        self._label_uyari_guncelle()

    def _label_uyari_guncelle(self) -> None:
        yontem = self.comboBoxYontem.currentText()
        notlar = {
            "Puan": "Puan yakınlığı önceliklidir; tekrar eşleşmeleri cezalandırılır.",
            "Seviye": "Seviye (Elo) yakınlığı önceliklidir; tekrar eşleşmeleri cezalandırılır.",
            "Rastgele": "Rastgele sıralama + tekrar eşleşme cezası uygulanır.",
        }
        self.labelEslestirmeUyari.setText(
            f"Eşleştirme ölçütü: {yontem} — {notlar.get(yontem, '')}"
        )


    def _eslesmeleri_listele(self) -> None:
        self._eslesmeler = []
        self.listWidgetTurGorunumu.clear()
        tid = self.secili_turnuva_id()
        if not tid or self.ana.db is None:
            tablo_doldur(self.tableWidgetEslestirmeler, [])
            self._mac_secim_degisti()
            return
        try:
            self._eslesmeler = self.db.eslesmeleri_getir(
                turnuva_id=tid, tur_no=self.secili_tur_no()
            )
            adlar = {o["id"]: o["ad_soyad"] for o in self.db.oyunculari_getir()}
        except Exception as hata:
            self.ana.hata_goster(self, hata)
            return

        satirlar = []
        for e in self._eslesmeler:
            skor = f"{e.get('skor1')}-{e.get('skor2')}" if e.get("skor1") is not None else "-"
            satirlar.append(
                [
                    e.get("tur_no"),
                    e.get("masa_no"),
                    adlar.get(str(e.get("oyuncu1_id")), "?"),
                    adlar.get(str(e.get("oyuncu2_id")), "Bay") if e.get("oyuncu2_id") else "Bay",
                    skor,
                    e.get("durum"),
                    e.get("oynanma_tarihi", ""),
                ]
            )
        tablo_doldur(
            self.tableWidgetEslestirmeler,
            satirlar,
            [55, 55, 175, 175, 70, 105, 105],
        )
        for satir_no, e in enumerate(self._eslesmeler):
            self.tableWidgetEslestirmeler.item(satir_no, 0).setData(Qt.UserRole, e["id"])


        for e in self._eslesmeler:
            o1 = adlar.get(str(e.get("oyuncu1_id")), "?")
            o2 = adlar.get(str(e.get("oyuncu2_id")), "Bay") if e.get("oyuncu2_id") else "Bay"
            skor = f"  [{e.get('skor1')} - {e.get('skor2')}]" if e.get("skor1") is not None else ""
            durum = "✓" if e.get("durum") in ("Tamamlandı", "Bay") else "○"
            metin = f"{durum} Masa {e.get('masa_no'):>2}: {o1}  ⇄  {o2}{skor}"
            liste_itemi = QListWidgetItem(metin)
            liste_itemi.setData(Qt.UserRole, e["id"])
            self.listWidgetTurGorunumu.addItem(liste_itemi)
        self._mac_secim_degisti()

    def _secili_mac(self) -> dict | None:
        for e in self._eslesmeler:
            if e.get("id") == self.secili_mac_id():
                return e
        return None

    def secili_mac_id(self) -> str | None:
        satir = self.tableWidgetEslestirmeler.currentRow()
        if 0 <= satir < len(self._eslesmeler):
            return self._eslesmeler[satir]["id"]
        item = self.listWidgetTurGorunumu.currentItem()
        if item is not None:
            return item.data(Qt.UserRole)
        return None

    def _mac_secim_degisti(self) -> None:
        var = self.secili_mac_id() is not None
        self.btnSonucGir.setEnabled(var)
        self.btnMacSil.setEnabled(var)
        eslesme = self._secili_mac()
        if eslesme and eslesme.get("durum") not in ("Tamamlandı", "Bay"):
            self.btnSonucGir.setText("✎ Sonuç Gir")

    def _gorunum_secim_degisti(self) -> None:
        item = self.listWidgetTurGorunumu.currentItem()
        if item is None:
            return
        mac_id = item.data(Qt.UserRole)
        for satir_no, e in enumerate(self._eslesmeler):
            if e.get("id") == mac_id:
                self.tableWidgetEslestirmeler.selectRow(satir_no)
                break


    def turnuva_ekle(self) -> None:
        dialog = TurnuvaDialog(self)
        if dialog.exec_() != TurnuvaDialog.Accepted or dialog.turnuva_nesnesi is None:
            return
        turnuva = dialog.turnuva_nesnesi
        if islem_yap(self, lambda: self.db.turnuva_ekle(turnuva), f"'{turnuva.ad}' oluşturuldu."):
            self.ana.yenile_tum_ekranlar()

    def turnuva_duzenle(self) -> None:
        t = self._turnuva_verisi()
        if t is None:
            uyari(self, "Turnuva seçilmedi", "Düzenlemek için bir turnuva seçiniz.")
            return
        dialog = TurnuvaDialog(self, t)
        if dialog.exec_() != TurnuvaDialog.Accepted or dialog.turnuva_nesnesi is None:
            return
        turnuva = dialog.turnuva_nesnesi
        if islem_yap(self, lambda: self.db.turnuva_guncelle(t["id"], turnuva), "Turnuva güncellendi."):
            self.ana.yenile_tum_ekranlar()

    def turnuva_sil(self) -> None:
        t = self._turnuva_verisi()
        if t is None:
            return
        if not soru(
            self,
            "Turnuvayı sil",
            f"'{t.get('ad')}' ve bu turnuvaya ait tüm eşleşmeler silinecek. Onaylıyor musunuz?",
        ):
            return
        if islem_yap(self, lambda: self.db.turnuva_sil(t["id"])):
            self.ana.yenile_tum_ekranlar()
            bilgi(self, "Silme", "Turnuva ve ilişkili eşleşmeler silindi.")


    def tur_uret(self) -> None:
        t = self._turnuva_verisi()
        if t is None:
            uyari(self, "Turnuva yok", "Önce bir turnuva oluşturup seçiniz.")
            return
        tur_no = self.secili_tur_no()
        try:
            turnuva = Turnuva.from_dict(t)
            uygun, mesaj = turnuva.tur_olusturulabilir_mi(tur_no)
            if not uygun:
                uyari(self, "Tur üretilemez", mesaj)
                return
        except Exception as hata:
            self.ana.hata_goster(self, hata)
            return

        try:
            mevcut = self.db.eslesmeleri_getir(turnuva_id=t["id"], tur_no=tur_no)
            oyuncular = [Oyuncu.from_dict(o) for o in self.db.oyunculari_getir()]
            onceki = [
                Eslesme.from_dict(e)
                for e in self.db.eslesmeleri_getir(turnuva_id=t["id"])
                if e.get("tur_no", 0) < tur_no
            ]
        except Exception as hata:
            self.ana.hata_goster(self, hata)
            return

        if mevcut:
            if not soru(
                self,
                "Tur zaten mevcut",
                f"{tur_no}. tur için {len(mevcut)} eşleşme bulunuyor.\n"
                "Bunlar silinip akıllı eşleştirme yeniden yapılsın mı?",
            ):
                return

        motor = EslesmeMotoru(
            oyuncular=oyuncular,
            onceki_eslesmeler=onceki,
            turnuva_id=t["id"],
            tur_no=tur_no,
            yontem=self.comboBoxYontem.currentText(),
        )
        eslesmeler, uyarilar = motor.eslesme_uret()
        if not eslesmeler:
            uyari(self, "Eşleştirme yapılamadı", "\n".join(uyarilar))
            return

        def islem():
            if mevcut:
                self.db.tur_eslesmelerini_sil(t["id"], tur_no)
            for eslesme in eslesmeler:
                self.db.eslesme_ekle(eslesme)
            if t.get("durum") == "Kayıt Açık":
                self.db.turnuva_guncelle(t["id"], Turnuva.from_dict({**t, "durum": "Devam Ediyor"}))

        if islem_yap(self, islem):
            self.ana.yenile_tum_ekranlar()
            bilgi(self, f"{tur_no}. Tur Eşleştirmesi", "\n".join(uyarilar))

    def tur_temizle(self) -> None:
        t = self._turnuva_verisi()
        if t is None:
            return
        tur_no = self.secili_tur_no()
        if not soru(
            self, "Tur eşleşmelerini sil",
            f"{tur_no}. tura ait tüm eşleşmeler silinecek. Onaylıyor musunuz?",
        ):
            return
        if islem_yap(self, lambda: self.db.tur_eslesmelerini_sil(t["id"], tur_no)):
            self.ana.yenile_tum_ekranlar()
            bilgi(self, "Tur temizlendi", f"{tur_no}. tur eşleşmeleri silindi.")

    def sonuc_gir(self) -> None:
        eslesme = self._secili_mac()
        if eslesme is None:
            uyari(self, "Eşleşme seçilmedi", "Sonuç girmek için tablodan bir eşleşme seçiniz.")
            return
        if eslesme.get("durum") == "Bay":
            bilgi(self, "Bay eşleşmesi", "Bu oyuncu bay geçti ve otomatik olarak 1 puan aldı.")
            return
        adlar = {o["id"]: o["ad_soyad"] for o in self.db.oyunculari_getir()}
        dialog = SonucDialog(self, eslesme, adlar)
        if dialog.exec_() != SonucDialog.Accepted or dialog.eslesme_nesnesi is None:
            return
        yeni = dialog.eslesme_nesnesi
        if islem_yap(self, lambda: self.db.eslesme_guncelle(eslesme["id"], yeni), "Maç sonucu kaydedildi."):
            self.ana.yenile_tum_ekranlar()

    def mac_sil(self) -> None:
        eslesme = self._secili_mac()
        if eslesme is None:
            return
        if not soru(self, "Eşleşmeyi sil", "Seçili eşleşme silinecek. Onaylıyor musunuz?"):
            return
        if islem_yap(self, lambda: self.db.eslesme_sil(eslesme["id"])):
            self.ana.yenile_tum_ekranlar()
            bilgi(self, "Silme", "Eşleşme silindi.")
