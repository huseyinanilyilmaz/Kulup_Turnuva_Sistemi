

from __future__ import annotations

from dataclasses import dataclass, field

from .eslesme import Eslesme
from .oyuncu import Oyuncu


@dataclass
class PuanSatiri:


    oyuncu: Oyuncu
    oynanan: int = 0
    galibiyet: int = 0
    beraberlik: int = 0
    maglubiyet: int = 0
    atilan: int = 0
    yenilen: int = 0
    puan: int = 0
    bay: int = 0
    rakipler: set[str] = field(default_factory=set)

    @property
    def averaj(self) -> int:
        return self.atilan - self.yenilen

    @property
    def id(self) -> str:
        return str(self.oyuncu.id)

    def kayit_satiri(self, sira: int) -> list:

        return [
            sira,
            self.oyuncu.ad_soyad,
            self.oyuncu.kulup,
            self.oynanan,
            self.galibiyet,
            self.beraberlik,
            self.maglubiyet,
            self.puan,
            self.averaj,
        ]


class PuanTablosu:


    BASLIKLAR = [
        "Sıra", "Oyuncu", "Kulüp", "O", "G", "B", "M", "Puan", "Averaj",
    ]

    def __init__(self, oyuncular: list[Oyuncu], eslesmeler: list[Eslesme]) -> None:
        self.satirlar: dict[str, PuanSatiri] = {
            str(o.id): PuanSatiri(oyuncu=o) for o in oyuncular if o.id is not None
        }
        self._eslesmeleri_isle(eslesmeler)

    def _eslesmeleri_isle(self, eslesmeler: list[Eslesme]) -> None:
        for eslesme in eslesmeler:
            if eslesme.durum == "İptal" or eslesme.durum == "Planlandı":
                continue
            s1 = self.satirlar.get(eslesme.oyuncu1_id)
            if s1 is None:
                continue
            if eslesme.durum == "Bay":
                s1.bay += 1
                s1.puan += Eslesme.PUAN_BAY
                continue
            s2 = self.satirlar.get(str(eslesme.oyuncu2_id))
            if s2 is None:
                continue
            p1, p2 = eslesme.puanlari()
            s1.rakipler.add(str(eslesme.oyuncu2_id))
            s2.rakipler.add(eslesme.oyuncu1_id)
            s1.puan += p1
            s2.puan += p2
            s1.atilan += eslesme.skor1 or 0
            s1.yenilen += eslesme.skor2 or 0
            s2.atilan += eslesme.skor2 or 0
            s2.yenilen += eslesme.skor1 or 0
            if p1 > p2:
                s1.galibiyet += 1
                s2.maglubiyet += 1
            elif p2 > p1:
                s2.galibiyet += 1
                s1.maglubiyet += 1
            else:
                s1.beraberlik += 1
                s2.beraberlik += 1

            s1.oynanan += 1
            s2.oynanan += 1

    def sirali_liste(self) -> list[PuanSatiri]:

        return sorted(
            self.satirlar.values(),
            key=lambda s: (
                -s.puan,
                -s.averaj,
                -s.galibiyet,
                -s.oyuncu.seviye,
                s.oyuncu.ad_soyad.casefold(),
            ),
        )

    def oyuncu_satiri(self, oyuncu_id: str) -> PuanSatiri | None:
        return self.satirlar.get(str(oyuncu_id))

    def ozet(self) -> dict:

        liste = self.sirali_liste()
        return {
            "oyuncu_sayisi": len(liste),
            "oynanan_mac": sum(s.oynanan for s in liste) // 2,
            "toplam_puan": sum(s.puan for s in liste),
            "galibiyet": sum(s.galibiyet for s in liste),
            "beraberlik": sum(s.beraberlik for s in liste) // 2,
            "lider": liste[0].oyuncu.ad_soyad if liste else "-",
        }
