"""Komut satırından sentetik örnek veri yükleme betiği.

Çalıştırma:
    python ornek_veri.py
"""

from __future__ import annotations

from config import ayarlari_yukle
from veritabani import MongoBaglantiHatası, MongoVeritabani


def main() -> None:
    ayarlar = ayarlari_yukle()
    try:
        db = MongoVeritabani(
            ayarlar["mongo_uri"],
            ayarlar["veritabani_adi"],
            int(ayarlar.get("baglanti_zamani_ms", 3000)),
        )
    except MongoBaglantiHatası as hata:
        print(hata)
        raise SystemExit(1) from None

    oyuncu, turnuva, mac = db.ornek_veri_yukle()
    print(
        f"Örnek veri yüklendi: {oyuncu} oyuncu, {turnuva} turnuva, {mac} eşleşme eklendi."
    )
    print(f"Veritabanı: {ayarlar['mongo_uri']} / {ayarlar['veritabani_adi']}")
    db.kapat()


if __name__ == "__main__":
    main()
