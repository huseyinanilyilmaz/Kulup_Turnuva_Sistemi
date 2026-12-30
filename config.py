

from __future__ import annotations

import json
from pathlib import Path

PROJE_KOKU = Path(__file__).resolve().parent
AYAR_DOSYASI = PROJE_KOKU / "config.json"

VARSAYILAN_AYARLAR = {
    "mongo_uri": "mongodb://localhost:27017/",
    "veritabani_adi": "kulup_turnuva_db",
    "baglanti_zamani_ms": 3000,
}


def ayarlari_yukle() -> dict:

    ayarlar = dict(VARSAYILAN_AYARLAR)
    if AYAR_DOSYASI.exists():
        try:
            with AYAR_DOSYASI.open("r", encoding="utf-8") as dosya:
                yuklenen = json.load(dosya)
            if isinstance(yuklenen, dict):
                for anahtar in ayarlar:
                    if anahtar in yuklenen:
                        ayarlar[anahtar] = yuklenen[anahtar]
        except (OSError, ValueError):
            pass
    return ayarlar


def ayarlari_kaydet(ayarlar: dict) -> None:

    birlesik = dict(VARSAYILAN_AYARLAR)
    birlesik.update({k: v for k, v in ayarlar.items() if k in VARSAYILAN_AYARLAR})
    with AYAR_DOSYASI.open("w", encoding="utf-8") as dosya:
        json.dump(birlesik, dosya, ensure_ascii=False, indent=2)
