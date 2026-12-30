
from __future__ import annotations

from datetime import date

from .dogrulama import DogrulamaHata, metin_dogrula, tam_sayi_dogrula, tarih_dogrula


class Turnuva:


    DURUMLAR = ("Kayıt Açık", "Devam Ediyor", "Tamamlandı")

    def __init__(
        self,
        ad: str,
        oyun_turu: str = "Satranç",
        tur_sayisi: int = 5,
        durum: str = "Kayıt Açık",
        baslangic_tarihi: str | None = None,
        aciklama: str = "",
        id: str | None = None,
    ) -> None:
        self.id = str(id) if id is not None else None
        self.ad = metin_dogrula(ad, "Turnuva adı", en_az=3, en_cok=100)
        self.oyun_turu = metin_dogrula(oyun_turu, "Oyun türü", en_az=2, en_cok=40)
        self.tur_sayisi = tam_sayi_dogrula(tur_sayisi, "Tur sayısı", en_az=1, en_cok=20)
        durum = metin_dogrula(durum, "Durum", en_az=2, en_cok=24)
        if durum not in self.DURUMLAR:
            raise DogrulamaHata(
                "Turnuva durumu 'Kayıt Açık', 'Devam Ediyor' veya 'Tamamlandı' olmalıdır."
            )
        self.durum = durum
        self.baslangic_tarihi = tarih_dogrula(
            baslangic_tarihi or date.today().isoformat(), "Başlangıç tarihi"
        )
        self.aciklama = str(aciklama or "").strip()[:500]

    @classmethod
    def from_dict(cls, veri: dict) -> "Turnuva":
        return cls(
            ad=veri.get("ad", ""),
            oyun_turu=veri.get("oyun_turu", "Satranç"),
            tur_sayisi=veri.get("tur_sayisi", 5),
            durum=veri.get("durum", "Kayıt Açık"),
            baslangic_tarihi=veri.get("baslangic_tarihi"),
            aciklama=veri.get("aciklama", ""),
            id=veri.get("id") or veri.get("_id"),
        )

    def to_dict(self) -> dict:
        return {
            "ad": self.ad,
            "oyun_turu": self.oyun_turu,
            "tur_sayisi": self.tur_sayisi,
            "durum": self.durum,
            "baslangic_tarihi": self.baslangic_tarihi,
            "aciklama": self.aciklama,
        }

    def tur_olusturulabilir_mi(self, tur_no: int) -> tuple[bool, str]:

        if self.durum == "Tamamlandı":
            return False, "Turnuva tamamlanmış durumda; yeni tur üretilemez."
        if not 1 <= tur_no <= self.tur_sayisi:
            return False, f"Tur numarası 1 ile {self.tur_sayisi} arasında olmalıdır."
        return True, ""

    def __str__(self) -> str:
        return f"{self.ad} ({self.oyun_turu}, {self.tur_sayisi} tur)"

    def __repr__(self) -> str:
        return f"Turnuva({self.ad!r}, {self.tur_sayisi})"
