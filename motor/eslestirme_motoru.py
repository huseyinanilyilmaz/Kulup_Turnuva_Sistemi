
from __future__ import annotations

import random

from modeller import Eslesme, Oyuncu, PuanTablosu


class EslesmeMotoru:

    TEKRAR_CEZASI = 100_000
    PUAN_AGIRLIGI = 100
    SEVIYE_AGIRLIGI = 1
    KULUP_AGIRLIGI = 50
    YONTEMLER = ("Puan", "Seviye", "Rastgele")

    def __init__(
        self,
        oyuncular: list[Oyuncu],
        onceki_eslesmeler: list[Eslesme],
        turnuva_id: str,
        tur_no: int,
        yontem: str = "Puan",
    ) -> None:
        if yontem not in self.YONTEMLER:
            raise ValueError("Eşleştirme yöntemi yalnızca Puan, Seviye veya Rastgele olabilir.")
        self.oyuncular = [o for o in oyuncular if o.durum == "Aktif" and o.id is not None]
        self.onceki_eslesmeler = list(onceki_eslesmeler)
        self.turnuva_id = str(turnuva_id)
        self.tur_no = int(tur_no)
        self.yontem = yontem
        self.puan_tablosu = PuanTablosu(self.oyuncular, self.onceki_eslesmeler)

    def _siralama_anahtari(self, oyuncu: Oyuncu) -> tuple:
        satir = self.puan_tablosu.oyuncu_satiri(oyuncu.id)
        puan = satir.puan if satir else 0
        if self.yontem == "Puan":
            return (-puan, -oyuncu.seviye, oyuncu.ad_soyad.casefold())
        if self.yontem == "Seviye":
            return (-oyuncu.seviye, -puan, oyuncu.ad_soyad.casefold())
        return (0,)

    def _maliyet(self, o1: Oyuncu, o2: Oyuncu, s1, s2) -> int:
        rakipler = s1.rakipler
        maliyet = self.TEKRAR_CEZASI if o2.id in rakipler else 0
        maliyet += self.PUAN_AGIRLIGI * abs(s1.puan - s2.puan)
        maliyet += self.SEVIYE_AGIRLIGI * abs(o1.seviye - o2.seviye)
        if o1.kulup.casefold() == o2.kulup.casefold():
            maliyet += self.KULUP_AGIRLIGI
        return maliyet

    def eslesme_uret(self) -> tuple[list[Eslesme], list[str]]:

        uyarilar: list[str] = []
        if len(self.oyuncular) < 2:
            return [], [
                "Eşleştirme için en az 2 aktif oyuncu gereklidir. "
                "Oyuncu ekleyin veya mevcut oyuncuları aktif duruma getirin."
            ]

        sirali = list(self.oyuncular)
        if self.yontem == "Rastgele":
            random.shuffle(sirali)
        else:
            sirali.sort(key=self._siralama_anahtari)


        kalan = list(sirali)
        eslesmeler: list[Eslesme] = []
        tekrar_sayisi = 0
        masa_no = 1

        while len(kalan) >= 2:
            o1 = kalan.pop(0)
            s1 = self.puan_tablosu.oyuncu_satiri(o1.id)
            adaylar = []
            for i, o2 in enumerate(kalan):
                s2 = self.puan_tablosu.oyuncu_satiri(o2.id)
                maliyet = self._maliyet(o1, o2, s1, s2)
                adaylar.append((maliyet, i, o2))
            adaylar.sort(key=lambda t: (t[0], t[2].ad_soyad.casefold()))
            en_iyi_maliyet, secilen_indeks, o2 = adaylar[0]
            kalan.pop(secilen_indeks)
            if en_iyi_maliyet >= self.TEKRAR_CEZASI:
                tekrar_sayisi += 1
            eslesmeler.append(
                Eslesme(
                    turnuva_id=self.turnuva_id,
                    tur_no=self.tur_no,
                    oyuncu1_id=o1.id,
                    oyuncu2_id=o2.id,
                    masa_no=masa_no,
                    durum="Planlandı",
                )
            )
            masa_no += 1


        if kalan:
            bay_alicaklar = sorted(
                kalan,
                key=lambda o: (
                    self.puan_tablosu.oyuncu_satiri(o.id).bay,
                    self._siralama_anahtari(o),
                ),
            )
            bay_oyuncusu = bay_alicaklar[0]
            eslesmeler.append(
                Eslesme(
                    turnuva_id=self.turnuva_id,
                    tur_no=self.tur_no,
                    oyuncu1_id=bay_oyuncusu.id,
                    oyuncu2_id=None,
                    masa_no=masa_no,
                    durum="Bay",
                )
            )
            uyarilar.append(
                f"Tek sayıda aktif oyuncu olduğu için {bay_oyuncusu.ad_soyad} bu tur 'Bay' geçti (1 puan)."
            )

        if tekrar_sayisi:
            uyarilar.append(
                f"Uygun yeni rakip kalmadığından {tekrar_sayisi} eşleşme daha önce karşılaşan "
                "oyuncular arasında oluşturuldu."
            )
        uyarilar.append(
            f"{self.tur_no}. tur için {len(eslesmeler)} eşleşme üretildi "
            f"({self.yontem} ölçütüne göre)."
        )
        return eslesmeler, uyarilar
