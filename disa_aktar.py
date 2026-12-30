
from __future__ import annotations

import csv
from pathlib import Path

from modeller import PuanTablosu


def _csv_yaz(dosya_yolu: Path, basliklar: list[str], satirlar: list[list]) -> None:
    dosya_yolu = Path(dosya_yolu)
    dosya_yolu.parent.mkdir(parents=True, exist_ok=True)

    with dosya_yolu.open("w", encoding="utf-8-sig", newline="") as dosya:
        yazar = csv.writer(dosya, delimiter=";")
        yazar.writerow(basliklar)
        yazar.writerows(satirlar)


def puan_durumu_csv(puan_tablosu: PuanTablosu, dosya_yolu: Path, turnuva_adi: str = "") -> Path:

    satirlar = [satir.kayit_satiri(sira) for sira, satir in enumerate(puan_tablosu.sirali_liste(), 1)]
    if turnuva_adi:
        satirlar.insert(0, [turnuva_adi] + [""] * (len(PuanTablosu.BASLIKLAR) - 1))
    _csv_yaz(dosya_yolu, PuanTablosu.BASLIKLAR, satirlar)
    return Path(dosya_yolu)


def oyuncu_listesi_csv(oyuncular: list[dict], puan_tablosu: PuanTablosu, dosya_yolu: Path) -> Path:

    basliklar = ["Üye No", "Ad Soyad", "Kulüp", "Seviye", "Durum", "Kayıt", "G", "B", "M", "Puan"]
    satirlar = []
    for o in oyuncular:
        satir = puan_tablosu.oyuncu_satiri(o["id"]) if puan_tablosu else None
        satirlar.append(
            [
                o.get("uye_no", ""),
                o.get("ad_soyad", ""),
                o.get("kulup", ""),
                o.get("seviye", ""),
                o.get("durum", ""),
                o.get("kayit_tarihi", ""),
                satir.galibiyet if satir else 0,
                satir.beraberlik if satir else 0,
                satir.maglubiyet if satir else 0,
                satir.puan if satir else 0,
            ]
        )
    _csv_yaz(dosya_yolu, basliklar, satirlar)
    return Path(dosya_yolu)


def eslesmeler_csv(eslesmeler: list[dict], oyuncu_adlari: dict[str, str], dosya_yolu: Path) -> Path:

    basliklar = ["Tur", "Masa", "Oyuncu 1", "Oyuncu 2", "Skor", "Durum", "Tarih"]
    satirlar = []
    for e in eslesmeler:
        skor = f"{e.get('skor1')}-{e.get('skor2')}" if e.get("skor1") is not None else "-"
        satirlar.append(
            [
                e.get("tur_no", ""),
                e.get("masa_no", ""),
                oyuncu_adlari.get(str(e.get("oyuncu1_id")), "Bilinmiyor"),
                oyuncu_adlari.get(str(e.get("oyuncu2_id")), "Bay")
                if e.get("oyuncu2_id")
                else "Bay",
                skor,
                e.get("durum", ""),
                e.get("oynanma_tarihi", ""),
            ]
        )
    _csv_yaz(dosya_yolu, basliklar, satirlar)
    return Path(dosya_yolu)
