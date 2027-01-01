# license_check.py -- shared license validation for foley_library.py and
# music_library.py (AUDIO-ODDELEK-SPEC-2027-01-01.md: "foley/efekti
# knjiznica z licencami", "glasba motiv hladen/topel"). No asset ships
# without a recorded, open/cleared license; a CC BY asset additionally
# needs the attribution text the CC BY license requires.
_OPEN_LICENSE_PREFIXES = ("CC0", "CC BY-SA", "CC BY", "public_domain", "royalty_free", "original")


def validate_license(entry: dict) -> list[str]:
    name = entry.get("name") or "<unnamed asset>"
    license_name = (entry.get("license") or "").strip()
    if not license_name:
        return [f"'{name}' has no license recorded"]

    if not any(license_name.startswith(prefix) for prefix in _OPEN_LICENSE_PREFIXES):
        return [f"'{name}' license '{license_name}' is not a recognized open/cleared license"]

    if license_name.startswith("CC BY") and not (entry.get("attribution") or "").strip():
        return [f"'{name}' uses '{license_name}' and needs an attribution line, has none"]

    return []
