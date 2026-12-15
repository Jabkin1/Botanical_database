from __future__ import annotations

import re

from django.utils import timezone as django_timezone
from garden.models import CLIMATE_ZONES, NATIONAL_COLLECTIONS, GardenSetting


PROFILE_DEFAULTS = {
    "garden_code": "",
    "garden_name": "Czech University of Life Sciences Prague",
    "faculty": "Faculty of Tropical AgriSciences",
    "garden_title": "Botanic Garden",
    "postal_address": "165 00 Prague - Suchdol, Czech Republic",
    "phone": "+420 224 382 887",
    "contact_email": "prochazkovazdislava@ftz.czu.cz; danickova@ftz.czu.cz",
    "index_email": "prochazkovazdislava@ftz.czu.cz",
    "dean": "Associate Professor Dr. Hynek Roubík",
    "director": "Ing. Anežka Daníčková",
    "curators": "Ing. Zdeněk Hlaváč; Marie Hlaváčová; Aneta Klimentová, DiS.; Bc. Soňa Moučková",
    "index_coordinator": "Ing. Zdislava Procházková, Ph.D.",
    "return_deadline": "31 May",
}


def now():
    return django_timezone.now()


def get_profile() -> dict[str, str]:
    profile = PROFILE_DEFAULTS.copy()
    profile.update(dict(GardenSetting.objects.values_list("key", "value")))
    return profile


def save_profile(profile: dict[str, str]) -> None:
    for key, value in profile.items():
        GardenSetting.objects.update_or_create(key=key, defaults={"value": value})


def valid_ipen(value: str) -> bool:
    return bool(re.fullmatch(r"[A-Z]{2}-[01]-[A-Z0-9]{1,10}-.+", value)) and not any(char.isspace() for char in value)


def int_or_none(value: str | None) -> int | None:
    if value is None or not value.strip():
        return None
    return int(value)


def plant_form_data(form, allow_pending: bool = False) -> tuple[dict, str | None]:
    keys = ("ipen", "family", "scientific_name", "synonyms", "origin", "usecase", "climate_zone", "national_collection", "location", "comments")
    data = {key: (form.get(key) or "").strip() for key in keys}
    if data["climate_zone"] not in CLIMATE_ZONES:
        data["climate_zone"] = "Unknown"
    if data["national_collection"] not in NATIONAL_COLLECTIONS:
        data["national_collection"] = "unassigned"
    if data["ipen"]:
        parts = re.fullmatch(r"([A-Za-z]{2})-([01])-([A-Za-z0-9]{1,10})-(.+)", data["ipen"])
        if parts:
            data["ipen"] = f"{parts.group(1).upper()}-{parts.group(2)}-{parts.group(3).upper()}-{parts.group(4)}"
    try:
        data["plant_count"] = int_or_none(form.get("plant_count"))
    except ValueError:
        return data, "invalid_count"
    if not data["family"]:
        return data, "family_required"
    if not data["scientific_name"]:
        return data, "name_required"
    if data["plant_count"] is not None and data["plant_count"] < 0:
        return data, "invalid_count"
    if data["ipen"] and not valid_ipen(data["ipen"]):
        return data, "invalid_ipen"
    if not data["ipen"]:
        if not get_profile().get("garden_code"):
            if allow_pending:
                return data, None
            return data, "garden_code_missing"
        if form.get("restriction", "0") not in ("0", "1"):
            return data, "invalid_ipen"
        data["restriction"] = form.get("restriction", "0")
    return data, None
