


class DogrulamaHata(ValueError):
    """Kullanıcı girdisi iş kurallarına uymadığında fırlatılır."""


def metin_dogrula(deger, alan_adi: str, en_az: int = 1, en_cok: int = 120) -> str:

    if deger is None:
        raise DogrulamaHata(f"{alan_adi} boş bırakılamaz.")
    metin = str(deger).strip()
    if len(metin) < en_az:
        raise DogrulamaHata(f"{alan_adi} en az {en_az} karakter olmalıdır.")
    if len(metin) > en_cok:
        raise DogrulamaHata(f"{alan_adi} en fazla {en_cok} karakter olabilir.")
    return metin


def tam_sayi_dogrula(deger, alan_adi: str, en_az: int = 0, en_cok: int = 10_000) -> int:

    try:
        sayi = int(str(deger).strip())
    except (TypeError, ValueError):
        raise DogrulamaHata(f"{alan_adi} geçerli bir tam sayı olmalıdır.") from None
    if sayi < en_az or sayi > en_cok:
        raise DogrulamaHata(f"{alan_adi} {en_az} ile {en_cok} arasında olmalıdır.")
    return sayi


def tarih_dogrula(deger, alan_adi: str, zorunlu: bool = True) -> str:

    from datetime import datetime

    if deger is None or str(deger).strip() == "":
        if zorunlu:
            raise DogrulamaHata(f"{alan_adi} boş bırakılamaz.")
        return ""
    metin = str(deger).strip()
    try:
        datetime.strptime(metin, "%Y-%m-%d")
    except ValueError:
        raise DogrulamaHata(f"{alan_adi} geçerli bir tarih olmalıdır (YYYY-MM-DD).") from None
    return metin
