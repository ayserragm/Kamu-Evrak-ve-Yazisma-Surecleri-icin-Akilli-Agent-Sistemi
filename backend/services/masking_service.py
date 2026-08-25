import re
from typing import Any, Dict, List, Union


class MaskingService:
    """
    FAZ 4.3: KVKK ve Kişisel Veri Maskeleme Servisi (PII Masking Engine).
    API yanıtlarında, loglarda ve denetim kayıtlarında TCKN, telefon, e-posta
    gibi hassas kişisel verileri maskeleyerek güvenliği sağlar.
    """

    @staticmethod
    def mask_email(text: str) -> str:
        """E-posta adreslerini maskeler (örn: ahmet.yilmaz@kamu.gov.tr -> a***z@kamu.gov.tr)."""
        if not text:
            return ""
        def replace_email(match):
            user, domain = match.group(1), match.group(2)
            if len(user) <= 2:
                masked_user = f"{user[0]}*"
            else:
                masked_user = f"{user[0]}***{user[-1]}"
            return f"{masked_user}@{domain}"
        return re.sub(r"([a-zA-Z0-9_.+-]+)@([a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+)", replace_email, text)

    @staticmethod
    def mask_phone(text: str) -> str:
        """Türkiye telefon numaralarını maskeler (örn: 05321234567 -> 0532*****67)."""
        if not text:
            return ""
        def replace_phone(match):
            val = match.group(0)
            digits = re.sub(r"\D", "", val)
            if digits.startswith("90") and len(digits) >= 12:
                digits = digits[2:]
            if len(digits) == 11 and digits.startswith("0"):
                return f"{digits[:4]}*****{digits[-2:]}"
            elif len(digits) == 10 and digits.startswith("5"):
                return f"0{digits[:3]}*****{digits[-2:]}"
            return val
        return re.sub(r"(?:\+90[\s.-]?)?0?5\d{2}[\s.-]?\d{3}[\s.-]?\d{2}[\s.-]?\d{2}", replace_phone, text)

    @staticmethod
    def mask_tckn(text: str) -> str:
        """11 haneli TCKN değerlerini maskeler (1-9 ile başlar, örn: 12345678901 -> 123******01)."""
        if not text:
            return ""
        def replace_tckn(match):
            val = match.group(0)
            return f"{val[:3]}******{val[-2:]}"
        return re.sub(r"(?<!\d)[1-9]\d{10}(?!\d)", replace_tckn, text)

    @classmethod
    def mask_pii(cls, text: str) -> str:
        """Tüm PII alanlarını (E-posta, Telefon, TCKN) güvenli sırada maskeler."""
        if not text:
            return ""
        result = cls.mask_email(text)
        result = cls.mask_phone(result)
        result = cls.mask_tckn(result)
        return result

    @classmethod
    def mask_data(cls, data: Any) -> Any:
        """Sözlük, liste veya metin veri yapılarını özyinelemeli (recursive) olarak maskeler."""
        if isinstance(data, str):
            return cls.mask_pii(data)
        elif isinstance(data, dict):
            return {k: cls.mask_data(v) for k, v in data.items()}
        elif isinstance(data, list):
            return [cls.mask_data(item) for item in data]
        return data
