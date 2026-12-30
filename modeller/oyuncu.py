

from __future__ import annotations

from datetime import date

from .dogrulama import DogrulamaHata, metin_dogrula, tam_sayi_dogrula, tarih_dogrula


class Oyuncu:


    DURUMLAR = ("Aktif", "Pasif")

    def __init__(
        self,
        ad_soyad: str,
        uye_no: str,
        kulup: str = "Satranç Kulübü",
        seviye: int = 1200,
        durum: str = "Aktif",
        telefon: str = "",
        kayit_tarihi: str | None = None,
        id: str | None = None,
    ) -> None:
        self.id = str(id) if id is not None else None
        self.ad_soyad = metin_dogrula(ad_soyad, "Ad soyad", en_az=3, en_cok=80)
        self.uye_no = metin_dogrula(uye_no, "Üye numarası", en_az=2, en_cok=24)
        if " " in self.uye_no:
            raise DogrulamaHata("Üye numarası boşluk içeremez.")
        self.kulup = metin_dogrula(kulup, "Kulüp", en_az=2, en_cok=60)
        self.seviye = tam_sayi_dogrula(seviye, "Seviye", en_az=0, en_cok=3000)
        durum = metin_dogrula(durum, "Durum", en_az=2, en_cok=16)
        if durum not in self.DURUMLAR:
            raise DogrulamaHata("Durum yalnızca 'Aktif' veya 'Pasif' olabilir.")
        self.durum = durum
        self.telefon = str(telefon or "").strip()[:30]
        self.kayit_tarihi = tarih_dogrula(
            kayit_tarihi or date.today().isoformat(), "Kayıt tarihi"
        )

    @classmethod
    def from_dict(cls, veri: dict) -> "Oyuncu":

        return cls(
            ad_soyad=veri.get("ad_soyad", ""),
            uye_no=veri.get("uye_no", ""),
            kulup=veri.get("kulup", "Satranç Kulübü"),
            seviye=veri.get("seviye", 1200),
            durum=veri.get("durum", "Aktif"),
            telefon=veri.get("telefon", ""),
            kayit_tarihi=veri.get("kayit_tarihi"),
            id=veri.get("id") or veri.get("_id"),
        )

    def to_dict(self) -> dict:

        return {
            "ad_soyad": self.ad_soyad,
            "uye_no": self.uye_no,
            "kulup": self.kulup,
            "seviye": self.seviye,
            "durum": self.durum,
            "telefon": self.telefon,
            "kayit_tarihi": self.kayit_tarihi,
        }

    def __str__(self) -> str:
        return f"{self.ad_soyad} ({self.uye_no}, {self.seviye})"

    def __repr__(self) -> str:
        return f"Oyuncu({self.ad_soyad!r}, {self.uye_no!r}, {self.seviye})"
