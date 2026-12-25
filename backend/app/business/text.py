from unicodedata import combining, normalize

from app.business.errors import Invalid


def tidy(text: str | None) -> str:
    return " ".join(normalize("NFC", text or "").split())


def fold(text: str | None) -> str:
    return tidy(text).casefold()


def sentence(text: str) -> str:
    return text[:1].upper() + text[1:]


def optional(text: str | None, label: str, limit: int) -> str | None:
    value = tidy(text)
    if len(value) > limit:
        raise Invalid(f"{sentence(label)} dài tối đa {limit} ký tự.")
    return value or None


def need(text: str | None, label: str, limit: int) -> str:
    value = optional(text, label, limit)
    if value is None:
        raise Invalid(f"Hãy nhập {label}.")
    return value


def name_order(name: str) -> tuple[str, str]:
    letters = normalize("NFD", name.casefold().replace("đ", "d"))
    plain = "".join(letter for letter in letters if not combining(letter))
    return plain.split()[-1], plain
