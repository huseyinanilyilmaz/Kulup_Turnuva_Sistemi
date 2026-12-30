
from __future__ import annotations

from .dogrulama import DogrulamaHata, tam_sayi_dogrula, tarih_dogrula


class Eslesme:


    DURUMLAR = ("Planlandı", "Tamamlandı", "İptal", "Bay")
    PUAN_GALIBIYET = 3
    PUAN_BERABERLIK = 1
    PUAN_MAGLUBIYET = 0
    PUAN_BAY = 1

    def __init__(
        self,
        turnuva_id: str,
        tur_no: int,
        oyuncu1_id: str,
        oyuncu2_id: str | None = None,
        masa_no: int = 1,
        skor1: int | None = None,
        skor2: int | None = None,
        durum: str = "Planlandı",
        oynanma_tarihi: str = "",
        id: str | None = None,
    ) -> None:
        self.id = str(id) if id is not None else None
        self.turnuva_id = str(turnuva_id)
        self.tur_no = tam_sayi_dogrula(tur_no, "Tur numarası", en_az=1, en_cok=20)
        self.oyuncu1_id = str(oyuncu1_id)
        self.oyuncu2_id = str(oyuncu2_id) if oyuncu2_id else None
        self.masa_no = tam_sayi_dogrula(masa_no, "Masa numarası", en_az=1, en_cok=500)
        durum = str(durum)
        if durum not in self.DURUMLAR:
            raise DogrulamaHata("Geçersiz eşleşme durumu.")
        self.durum = durum
        self.oynanma_tarihi = tarih_dogrula(oynanma_tarihi, "Oynanma tarihi", zorunlu=False)

        if durum == "Bay":
            if self.oyuncu2_id is not None:
                raise DogrulamaHata("Bay eşleşmesinde ikinci oyuncu bulunamaz.")
            self.skor1 = None
            self.skor2 = None
        else:
            if not self.oyuncu2_id:
                raise DogrulamaHata("Eşleşme için iki farklı oyuncu gereklidir.")
            if self.oyuncu1_id == self.oyuncu2_id:
                raise DogrulamaHata("Bir oyuncu kendisiyle eşleştirilemez.")
            if durum == "Tamamlandı":
                self.skor1 = tam_sayi_dogrula(skor1, "1. oyuncu skoru", en_az=0, en_cok=99)
                self.skor2 = tam_sayi_dogrula(skor2, "2. oyuncu skoru", en_az=0, en_cok=99)
            else:
                self.skor1 = None
                self.skor2 = None

    @classmethod
    def from_dict(cls, veri: dict) -> "Eslesme":
        return cls(
            turnuva_id=veri.get("turnuva_id", ""),
            tur_no=veri.get("tur_no", 1),
            oyuncu1_id=veri.get("oyuncu1_id", ""),
            oyuncu2_id=veri.get("oyuncu2_id"),
            masa_no=veri.get("masa_no", 1),
            skor1=veri.get("skor1"),
            skor2=veri.get("skor2"),
            durum=veri.get("durum", "Planlandı"),
            oynanma_tarihi=veri.get("oynanma_tarihi", ""),
            id=veri.get("id") or veri.get("_id"),
        )

    def to_dict(self) -> dict:
        return {
            "turnuva_id": self.turnuva_id,
            "tur_no": self.tur_no,
            "oyuncu1_id": self.oyuncu1_id,
            "oyuncu2_id": self.oyuncu2_id,
            "masa_no": self.masa_no,
            "skor1": self.skor1,
            "skor2": self.skor2,
            "durum": self.durum,
            "oynanma_tarihi": self.oynanma_tarihi,
        }

    def puanlari(self) -> tuple[int, int]:

        if self.durum == "Bay":
            return self.PUAN_BAY, 0
        if self.durum != "Tamamlandı" or self.skor1 is None or self.skor2 is None:
            return 0, 0
        if self.skor1 > self.skor2:
            return self.PUAN_GALIBIYET, self.PUAN_MAGLUBIYET
        if self.skor2 > self.skor1:
            return self.PUAN_MAGLUBIYET, self.PUAN_GALIBIYET
        return self.PUAN_BERABERLIK, self.PUAN_BERABERLIK

    @property
    def puan_sayilir_mi(self) -> bool:
        return self.durum in ("Tamamlandı", "Bay")

    def __str__(self) -> str:
        skor = f"{self.skor1}-{self.skor2}" if self.skor1 is not None else "-"
        return f"Tur {self.tur_no} | Masa {self.masa_no} | {skor} | {self.durum}"

    def __repr__(self) -> str:
        return f"Eslesme(tur={self.tur_no}, masa={self.masa_no}, durum={self.durum!r})"
