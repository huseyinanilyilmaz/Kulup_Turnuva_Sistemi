
from __future__ import annotations

import re
from datetime import date

from bson import ObjectId
from pymongo import ASCENDING, MongoClient
from pymongo.errors import PyMongoError

from modeller import DogrulamaHata, Eslesme, Oyuncu, Turnuva


class MongoBaglantiHatası(Exception):
    """MongoDB sunucusuna ulaşılamadığında veya işlem başarısız olduğunda."""


def _oid(deger) -> ObjectId | None:

    try:
        return ObjectId(str(deger))
    except Exception:
        return None


def _belgeyi_sözlüğe_çevir(belge: dict | None) -> dict | None:
    if belge is None:
        return None
    sonuc = dict(belge)
    sonuc["id"] = str(sonuc.pop("_id"))
    if "turnuva_id" in sonuc and sonuc["turnuva_id"] is not None:
        sonuc["turnuva_id"] = str(sonuc["turnuva_id"])
    return sonuc


class MongoVeritabani:

    def __init__(self, uri: str, db_adi: str, timeout_ms: int = 3000) -> None:
        self.uri = uri
        self.db_adi = db_adi
        self.timeout_ms = int(timeout_ms)
        self.client: MongoClient | None = None
        self.db = None
        self.oyuncular = None
        self.turnuvalar = None
        self.eslesmeler = None
        self.baglan()

    def baglan(self) -> None:

        try:
            self.client = MongoClient(
                self.uri, serverSelectionTimeoutMS=self.timeout_ms
            )
            self.client.admin.command("ping")
            self.db = self.client[self.db_adi]
            self.oyuncular = self.db["oyuncular"]
            self.turnuvalar = self.db["turnuvalar"]
            self.eslesmeler = self.db["eslesmeler"]
            self.oyuncular.create_index([("uye_no", ASCENDING)], unique=True)
            self.turnuvalar.create_index([("ad", ASCENDING)])
            self.eslesmeler.create_index(
                [("turnuva_id", ASCENDING), ("tur_no", ASCENDING), ("masa_no", ASCENDING)]
            )
        except PyMongoError as hata:
            self.client = None
            raise MongoBaglantiHatası(
                "MongoDB sunucusuna bağlanılamadı.\n\n"
                f"Bağlantı adresi: {self.uri}\n"
                "MongoDB Community Server'ın kurulu ve çalışır olduğundan emin olun "
                "(Ayarlar ekranından adresi değiştirebilirsiniz).\n\n"
                f"Teknik ayrıntı: {hata}"
            ) from hata

    def kapat(self) -> None:
        if self.client is not None:
            self.client.close()


    def oyuncu_ekle(self, oyuncu: Oyuncu) -> str:
        if self.oyuncu_uye_no_var_mi(oyuncu.uye_no):
            raise DogrulamaHata(f"'{oyuncu.uye_no}' üye numarası zaten kayıtlı.")
        try:
            sonuc = self.oyuncular.insert_one(oyuncu.to_dict())
        except PyMongoError as hata:
            raise MongoBaglantiHatası(f"Oyuncu eklenemedi: {hata}") from hata
        return str(sonuc.inserted_id)

    def oyunculari_getir(
        self,
        arama: str = "",
        kulup: str = "",
        durum: str = "",
        min_seviye: int = 0,
    ) -> list[dict]:

        sorgu: dict = {}
        if arama and arama.strip():
            desen = re.escape(arama.strip())
            sorgu["$or"] = [
                {"ad_soyad": {"$regex": desen, "$options": "i"}},
                {"uye_no": {"$regex": desen, "$options": "i"}},
            ]
        if kulup and kulup != "Tümü":
            sorgu["kulup"] = kulup
        if durum and durum != "Tümü":
            sorgu["durum"] = durum
        if min_seviye and int(min_seviye) > 0:
            sorgu["seviye"] = {"$gte": int(min_seviye)}
        try:
            belgeler = list(self.oyuncular.find(sorgu).sort([("ad_soyad", ASCENDING)]))
        except PyMongoError as hata:
            raise MongoBaglantiHatası(f"Oyuncular okunamadı: {hata}") from hata
        return [_belgeyi_sözlüğe_çevir(b) for b in belgeler]

    def oyuncu_getir(self, oyuncu_id: str) -> dict | None:
        oid = _oid(oyuncu_id)
        if oid is None:
            return None
        return _belgeyi_sözlüğe_çevir(self.oyuncular.find_one({"_id": oid}))

    def oyuncu_guncelle(self, oyuncu_id: str, oyuncu: Oyuncu) -> bool:
        oid = _oid(oyuncu_id)
        if oid is None:
            return False
        if self.oyuncu_uye_no_var_mi(oyuncu.uye_no, haric_id=oyuncu_id):
            raise DogrulamaHata(f"'{oyuncu.uye_no}' üye numarası başka bir oyuncuda kayıtlı.")
        try:
            sonuc = self.oyuncular.update_one({"_id": oid}, {"$set": oyuncu.to_dict()})
            return sonuc.matched_count > 0
        except PyMongoError as hata:
            raise MongoBaglantiHatası(f"Oyuncu güncellenemedi: {hata}") from hata

    def oyuncu_sil(self, oyuncu_id: str) -> tuple[bool, int]:

        oid = _oid(oyuncu_id)
        if oid is None:
            return False, 0
        try:
            silinen_mac = self.eslesmeler.delete_many(
                {"$or": [{"oyuncu1_id": oyuncu_id}, {"oyuncu2_id": oyuncu_id}]}
            ).deleted_count
            silinen = self.oyuncular.delete_one({"_id": oid}).deleted_count > 0
            return silinen, silinen_mac
        except PyMongoError as hata:
            raise MongoBaglantiHatası(f"Oyuncu silinemedi: {hata}") from hata

    def oyuncu_uye_no_var_mi(self, uye_no: str, haric_id: str | None = None) -> bool:
        sorgu = {"uye_no": uye_no}
        if haric_id:
            oid = _oid(haric_id)
            if oid is not None:
                sorgu["_id"] = {"$ne": oid}
        return self.oyuncular.find_one(sorgu, projection={"_id": 1}) is not None

    def kulup_listesi(self) -> list[str]:
        return sorted({b.get("kulup", "") for b in self.oyuncular.find({}, {"kulup": 1})} - {""})


    def turnuva_ekle(self, turnuva: Turnuva) -> str:
        try:
            sonuc = self.turnuvalar.insert_one(turnuva.to_dict())
        except PyMongoError as hata:
            raise MongoBaglantiHatası(f"Turnuva eklenemedi: {hata}") from hata
        return str(sonuc.inserted_id)

    def turnuvalari_getir(self) -> list[dict]:
        try:
            belgeler = list(self.turnuvalar.find().sort([("baslangic_tarihi", -1)]))
        except PyMongoError as hata:
            raise MongoBaglantiHatası(f"Turnuvalar okunamadı: {hata}") from hata
        return [_belgeyi_sözlüğe_çevir(b) for b in belgeler]

    def turnuva_getir(self, turnuva_id: str) -> dict | None:
        oid = _oid(turnuva_id)
        if oid is None:
            return None
        return _belgeyi_sözlüğe_çevir(self.turnuvalar.find_one({"_id": oid}))

    def turnuva_guncelle(self, turnuva_id: str, turnuva: Turnuva) -> bool:
        oid = _oid(turnuva_id)
        if oid is None:
            return False
        try:
            sonuc = self.turnuvalar.update_one({"_id": oid}, {"$set": turnuva.to_dict()})
            return sonuc.matched_count > 0
        except PyMongoError as hata:
            raise MongoBaglantiHatası(f"Turnuva güncellenemedi: {hata}") from hata

    def turnuva_sil(self, turnuva_id: str) -> tuple[bool, int]:
        oid = _oid(turnuva_id)
        if oid is None:
            return False, 0
        try:
            silinen_mac = self.eslesmeler.delete_many({"turnuva_id": str(turnuva_id)}).deleted_count
            silinen = self.turnuvalar.delete_one({"_id": oid}).deleted_count > 0
            return silinen, silinen_mac
        except PyMongoError as hata:
            raise MongoBaglantiHatası(f"Turnuva silinemedi: {hata}") from hata


    def eslesme_ekle(self, eslesme: Eslesme) -> str:
        veri = eslesme.to_dict()
        veri["turnuva_id"] = _oid(eslesme.turnuva_id) or eslesme.turnuva_id
        try:
            sonuc = self.eslesmeler.insert_one(veri)
        except PyMongoError as hata:
            raise MongoBaglantiHatası(f"Eşleşme eklenemedi: {hata}") from hata
        return str(sonuc.inserted_id)

    def eslesmeleri_getir(self, turnuva_id: str | None = None, tur_no: int | None = None) -> list[dict]:
        sorgu = {}
        if turnuva_id:
            sorgu["turnuva_id"] = _oid(turnuva_id) or turnuva_id
        if tur_no is not None:
            sorgu["tur_no"] = int(tur_no)
        try:
            belgeler = list(
                self.eslesmeler.find(sorgu).sort(
                    [("tur_no", ASCENDING), ("masa_no", ASCENDING)]
                )
            )
        except PyMongoError as hata:
            raise MongoBaglantiHatası(f"Eşleşmeler okunamadı: {hata}") from hata
        return [_belgeyi_sözlüğe_çevir(b) for b in belgeler]

    def eslesme_getir(self, eslesme_id: str) -> dict | None:
        oid = _oid(eslesme_id)
        if oid is None:
            return None
        return _belgeyi_sözlüğe_çevir(self.eslesmeler.find_one({"_id": oid}))

    def eslesme_guncelle(self, eslesme_id: str, eslesme: Eslesme) -> bool:
        oid = _oid(eslesme_id)
        if oid is None:
            return False
        veri = eslesme.to_dict()
        veri["turnuva_id"] = _oid(eslesme.turnuva_id) or eslesme.turnuva_id
        try:
            sonuc = self.eslesmeler.update_one({"_id": oid}, {"$set": veri})
            return sonuc.matched_count > 0
        except PyMongoError as hata:
            raise MongoBaglantiHatası(f"Eşleşme güncellenemedi: {hata}") from hata

    def eslesme_sil(self, eslesme_id: str) -> bool:
        oid = _oid(eslesme_id)
        if oid is None:
            return False
        try:
            return self.eslesmeler.delete_one({"_id": oid}).deleted_count > 0
        except PyMongoError as hata:
            raise MongoBaglantiHatası(f"Eşleşme silinemedi: {hata}") from hata

    def tur_eslesmelerini_sil(self, turnuva_id: str, tur_no: int) -> int:
        sorgu = {"turnuva_id": _oid(turnuva_id) or turnuva_id, "tur_no": int(tur_no)}
        try:
            return self.eslesmeler.delete_many(sorgu).deleted_count
        except PyMongoError as hata:
            raise MongoBaglantiHatası(f"Tur eşleşmeleri silinemedi: {hata}") from hata


    def ornek_veri_yukle(self) -> tuple[int, int, int]:

        ornek_oyuncular = [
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
        eklenen_oyuncu = 0
        for ad, uye_no, kulup, seviye in ornek_oyuncular:
            if not self.oyuncu_uye_no_var_mi(uye_no):
                self.oyuncu_ekle(
                    Oyuncu(ad_soyad=ad, uye_no=uye_no, kulup=kulup, seviye=seviye)
                )
                eklenen_oyuncu += 1

        turnuvalar = self.turnuvalari_getir()
        if turnuvalar:
            turnuva_id = turnuvalar[0]["id"]
            eklenen_turnuva = 0
        else:
            turnuva_id = self.turnuva_ekle(
                Turnuva(
                    ad="Kulüp Bahar Şampiyonası",
                    oyun_turu="Satranç",
                    tur_sayisi=5,
                    durum="Devam Ediyor",
                    baslangic_tarihi=date.today().isoformat(),
                    aciklama="Sentetik örnek verilerle oluşturulmuş 5 turlu İsviçre turnuvası.",
                )
            )
            eklenen_turnuva = 1

        eklenen_mac = 0
        if not self.eslesmeleri_getir(turnuva_id=turnuva_id, tur_no=1):
            oyuncular = self.oyunculari_getir()
            oyuncular.sort(key=lambda o: -o["seviye"])
            for masa in range(len(oyuncular) // 2):
                o1, o2 = oyuncular[2 * masa], oyuncular[2 * masa + 1]
                skor1, skor2 = (2, 1) if masa % 3 == 0 else ((1, 1) if masa % 3 == 1 else (1, 2))
                self.eslesme_ekle(
                    Eslesme(
                        turnuva_id=turnuva_id,
                        tur_no=1,
                        oyuncu1_id=o1["id"],
                        oyuncu2_id=o2["id"],
                        masa_no=masa + 1,
                        skor1=skor1,
                        skor2=skor2,
                        durum="Tamamlandı",
                        oynanma_tarihi=date.today().isoformat(),
                    )
                )
                eklenen_mac += 1
        return eklenen_oyuncu, eklenen_turnuva, eklenen_mac

    def tum_verileri_temizle(self) -> None:
        try:
            self.eslesmeler.delete_many({})
            self.turnuvalar.delete_many({})
            self.oyuncular.delete_many({})
        except PyMongoError as hata:
            raise MongoBaglantiHatası(f"Veriler temizlenemedi: {hata}") from hata
