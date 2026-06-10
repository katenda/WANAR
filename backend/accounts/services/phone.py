import re


def normalize_phone(raw: str) -> str:
    digits = re.sub(r"\D", "", raw or "")
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    return digits


def validate_phone(raw: str) -> str:
    phone = normalize_phone(raw)
    if len(phone) < 10 or len(phone) > 15:
        raise ValueError("Enter a valid phone number (at least 10 digits).")
    return phone


def format_phone_display(phone: str) -> str:
    if len(phone) == 10:
        return f"({phone[:3]}) {phone[3:6]}-{phone[6:]}"
    return phone
