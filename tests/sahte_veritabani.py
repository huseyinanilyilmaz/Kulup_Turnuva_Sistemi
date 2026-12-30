
from __future__ import annotations

import re
from datetime import date
from itertools import count

from modeller import DogrulamaHata, Eslesme, Oyuncu, Turnuva


class SahteVeritabani:


    def __init__(self) -> None:
        self._sayac = count(1)
        self.oyuncular_db: list[dict] = []
        self.turnuvalar_db: list[dict] = []
        self.eslesmeler_db: list[dict] = []

    def _yeni_id(self) -> str:
        return f"{next(self._sayac):024d}"

    def kapat(self) -> None:
        pass


    def oyuncu_ekle(self, oyuncu: Oyuncu) -> str:
        if self.oyuncu_uye_no_var_mi(oyuncu.uye_no):
            raise DogrulamaHata(f"'{oyuncu.uye_no}' üye numarası zaten kayıtlı.")
        belge = {"id": self._yeni_id(), **oyuncu.to_dict()}
        self.oyuncular_db.append(belge)
        return belge["id"]

    def oyunculari_getir(self, arama="", kulup="", durum="", min_seviye=0) -> list[dict]:
        desen = re.escape(arama.strip()) if arama and arama.strip() else None
        sonuc = []
        for o in self.oyuncular_db:
            if desen and not (
                re.search(desen, o["ad_soyad"], re.I) or re.search(desen, o["uye_no"], re.I)
            ):
                continue
            if kulup and kulup != "Tümü" and o.get("kulup") != kulup:
                continue
            if durum and durum != "Tümü" and o.get("durum") != durum:
                continue
            if min_seviye and int(min_seviye) > 0 and o.get("seviye", 0) < int(min_seviye):
                continue
            sonuc.append(dict(o))
        return sorted(sonuc, key=lambda x: x["ad_soyad"])

    def oyuncu_getir(self, oyuncu_id: str) -> dict | None:
        return next((dict(o) for o in self.oyuncular_db if o["id"] == str(oyuncu_id)), None)

    def oyuncu_guncelle(self, oyuncu_id: str, oyuncu: Oyuncu) -> bool:
        if self.oyuncu_uye_no_var_mi(oyuncu.uye_no, haric_id=oyuncu_id):
            raise DogrulamaHata(f"'{oyuncu.uye_no}' üye numarası başka bir oyuncuda kayıtlı.")
        for i, o in enumerate(self.oyuncular_db):
            if o["id"] == str(oyuncu_id):
                self.oyuncular_db[i] = {"id": o["id"], **oyuncu.to_dict()}
                return True
        return False

    def oyuncu_sil(self, oyuncu_id: str) -> tuple[bool, int]:
        once = len(self.eslesmeler_db)
        self.eslesmeler_db = [
            e
            for e in self.eslesmeler_db
            if str(e.get("oyuncu1_id")) != str(oyuncu_id)
            and str(e.get("oyuncu2_id")) != str(oyuncu_id)
        ]
        silinen_mac = once - len(self.eslesmeler_db)
        yeni = [o for o in self.oyuncular_db if o["id"] != str(oyuncu_id)]
        silindi = len(yeni) != len(self.oyuncular_db)
        self.oyuncular_db = yeni
        return silindi, silinen_mac

    def oyuncu_uye_no_var_mi(self, uye_no: str, haric_id: str | None = None) -> bool:
        return any(
            o["uye_no"] == uye_no and (not haric_id or o["id"] != str(haric_id))
            for o in self.oyuncular_db
        )

    def kulup_listesi(self) -> list[str]:
        return sorted({o.get("kulup", "") for o in self.oyuncular_db} - {""})


    def turnuva_ekle(self, turnuva: Turnuva) -> str:
        belge = {"id": self._yeni_id(), **turnuva.to_dict()}
        self.turnuvalar_db.append(belge)
        return belge["id"]

    def turnuvalari_getir(self) -> list[dict]:
        return sorted(
            (dict(t) for t in self.turnuvalar_db),
            key=lambda x: x.get("baslangic_tarihi", ""),
            reverse=True,
        )

    def turnuva_getir(self, turnuva_id: str) -> dict | None:
        return next((dict(t) for t in self.turnuvalar_db if t["id"] == str(turnuva_id)), None)

    def turnuva_guncelle(self, turnuva_id: str, turnuva: Turnuva) -> bool:
        for i, t in enumerate(self.turnuvalar_db):
            if t["id"] == str(turnuva_id):
                self.turnuvalar_db[i] = {"id": t["id"], **turnuva.to_dict()}
                return True
        return False

    def turnuva_sil(self, turnuva_id: str) -> tuple[bool, int]:
        once = len(self.eslesmeler_db)
        self.eslesmeler_db = [e for e in self.eslesmeler_db if str(e.get("turnuva_id")) != str(turnuva_id)]
        silinen_mac = once - len(self.eslesmeler_db)
        yeni = [t for t in self.turnuvalar_db if t["id"] != str(turnuva_id)]
        silindi = len(yeni) != len(self.turnuvalar_db)
        self.turnuvalar_db = yeni
        return silindi, silinen_mac


    def eslesme_ekle(self, eslesme: Eslesme) -> str:
        belge = {"id": self._yeni_id(), **eslesme.to_dict()}
        self.eslesmeler_db.append(belge)
        return belge["id"]

    def eslesmeleri_getir(self, turnuva_id=None, tur_no=None) -> list[dict]:
        sonuc = []
        for e in self.eslesmeler_db:
            if turnuva_id and str(e.get("turnuva_id")) != str(turnuva_id):
                continue
            if tur_no is not None and e.get("tur_no") != int(tur_no):
                continue
            sonuc.append(dict(e))
        return sorted(sonuc, key=lambda x: (x.get("tur_no", 0), x.get("masa_no", 0)))

    def eslesme_getir(self, eslesme_id: str) -> dict | None:
        return next((dict(e) for e in self.eslesmeler_db if e["id"] == str(eslesme_id)), None)

    def eslesme_guncelle(self, eslesme_id: str, eslesme: Eslesme) -> bool:
        for i, e in enumerate(self.eslesmeler_db):
            if e["id"] == str(eslesme_id):
                self.eslesmeler_db[i] = {"id": e["id"], **eslesme.to_dict()}
                return True
        return False

    def eslesme_sil(self, eslesme_id: str) -> bool:
        yeni = [e for e in self.eslesmeler_db if e["id"] != str(eslesme_id)]
        silindi = len(yeni) != len(self.eslesmeler_db)
        self.eslesmeler_db = yeni
        return silindi

    def tur_eslesmelerini_sil(self, turnuva_id: str, tur_no: int) -> int:
        once = len(self.eslesmeler_db)
        self.eslesmeler_db = [
            e
            for e in self.eslesmeler_db
            if not (str(e.get("turnuva_id")) == str(turnuva_id) and e.get("tur_no") == int(tur_no))
        ]
        return once - len(self.eslesmeler_db)


    def ornek_veri_yukle(self) -> tuple[int, int, int]:
        ornek = [
            ("Deniz Aksoy", "KLP-101", "Kütahya Satranç", 1820),
            ("Ece Yılmaz", "KLP-102", "Kütahya Satranç", 1750),
            ("Mert Kaya", "KLP-103", "Dumlupınar Kulübü", 1680),
            ("Zeynep Demir", "KLP-104", "Dumlupınar Kulübü", 1610),
            ("Arda Çelik", "KLP-105", "Kütahya Satranç", 1540),
            ("Selin Şahin", "KLP-106", "Tavşanlı Oyun Kulübü", 1490),
            ("Emre Aydın", "KLP-107", "Dumlupınar Kulübü", 1420),
            ("Elif Koç", "KLP-108", "Tavşanlı Oyun Kulübü", 1360),
            ("Kerem Öztürk", "KLP-109", "Kütahya Satranç", 1290),
            ("İrem Arslan", "KLP-110", "Dumlupınar Kulübü", 1210),
        ]
        ek_o = 0
        for ad, no, kulup, seviye in ornek:
            if not self.oyuncu_uye_no_var_mi(no):
                self.oyuncu_ekle(Oyuncu(ad, no, kulup, seviye))
                ek_o += 1
        if self.turnuvalar_db:
            turnuva_id = self.turnuvalar_db[0]["id"]
            ek_t = 0
        else:
            turnuva_id = self.turnuva_ekle(
                Turnuva("Kulüp Bahar Şampiyonası", "Satranç", 5, "Devam Ediyor", date.today().isoformat())
            )
            ek_t = 1
        ek_m = 0
        if not self.eslesmeleri_getir(turnuva_id=turnuva_id, tur_no=1):
            oyuncular = sorted(self.oyunculari_getir(), key=lambda o: -o["seviye"])
            for masa in range(len(oyuncular) // 2):
                o1, o2 = oyuncular[2 * masa], oyuncular[2 * masa + 1]
                s1, s2 = (2, 1) if masa % 3 == 0 else ((1, 1) if masa % 3 == 1 else (1, 2))
                self.eslesme_ekle(
                    Eslesme(
                        turnuva_id=turnuva_id,
                        tur_no=1,
                        oyuncu1_id=o1["id"],
                        oyuncu2_id=o2["id"],
                        masa_no=masa + 1,
                        skor1=s1,
                        skor2=s2,
                        durum="Tamamlandı",
                        oynanma_tarihi=date.today().isoformat(),
                    )
                )
                ek_m += 1
        return ek_o, ek_t, ek_m

    def tum_verileri_temizle(self) -> None:
        self.eslesmeler_db.clear()
        self.turnuvalar_db.clear()
        self.oyuncular_db.clear()
