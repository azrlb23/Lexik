import re

_STANDARD_LOCAL_PART_REGEX = re.compile(r"^[a-zA-Z0-9_.+-]+$")
_GMAIL_USERNAME_REGEX = re.compile(r"^[a-zA-Z0-9.]+$")


def validate_strict_email(email_str: str) -> str:
    cleaned = email_str.strip()
    if "@" not in cleaned:
        raise ValueError("Format alamat email tidak valid.")
    parts = cleaned.split("@")
    if len(parts) != 2:
        raise ValueError("Format alamat email tidak valid.")

    local_part, domain = parts[0], parts[1].lower()

    if not local_part or not domain or "." not in domain:
        raise ValueError("Format alamat email tidak valid.")

    if not _STANDARD_LOCAL_PART_REGEX.match(local_part):
        raise ValueError("Karakter khusus pada nama pengguna email tidak diizinkan.")

    if domain in ("gmail.com", "googlemail.com"):
        if not _GMAIL_USERNAME_REGEX.match(local_part):
            raise ValueError(
                "Alamat Gmail hanya boleh memuat huruf (a-z), angka (0-9), dan titik (.). Simbol khusus tidak diizinkan oleh Google."
            )
        pure_len = len(local_part.replace(".", ""))
        if pure_len < 6 or pure_len > 30:
            raise ValueError(
                "Nama pengguna Gmail harus terdiri dari 6 hingga 30 karakter."
            )
        if local_part.startswith(".") or local_part.endswith(".") or ".." in local_part:
            raise ValueError(
                "Titik pada alamat Gmail tidak boleh di awal, di akhir, atau berturut-turut."
            )

    return f"{local_part}@{domain}"
