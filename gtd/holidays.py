"""Festivos: nacionales y autonómicos de Nager.Date (en caché) más fechas manuales de la configuración.

Las consultas (``is_holiday``, ``holiday_name``, ``holidays_between``) solo leen la caché
``instance/holidays.json``: nunca llaman a la red. La descargan ``refresh_holidays`` (Admin) y
``ensure_cached`` (cron de ``send_reminders.py``). Sin caché ni conexión quedan las fechas manuales.
"""
from __future__ import annotations

import json
import os
import tempfile
from datetime import date
from typing import Any, Dict, Iterable, List, Optional

import requests

from gtd.config import INSTANCE_DIR, load_config

NAGER_URL = "https://date.nager.at/api/v3/PublicHolidays/{year}/{country}"
FETCH_TIMEOUT_SECONDS = 8
HOLIDAYS_PATH = INSTANCE_DIR / "holidays.json"
DEFAULT_SETTINGS = {"country": "ES", "subdivision": "ES-GA", "extra": []}


def holiday_settings(cfg: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """``app.holidays`` con valores por defecto: país, comunidad (código ISO 3166-2) y fechas manuales."""
    raw = ((cfg if cfg is not None else load_config()).get("app") or {}).get("holidays") or {}
    settings = dict(DEFAULT_SETTINGS)
    settings.update({k: raw[k] for k in ("country", "subdivision", "extra") if k in raw})
    settings["country"] = (settings.get("country") or "").strip().upper()
    settings["subdivision"] = (settings.get("subdivision") or "").strip().upper()
    settings["extra"] = [e for e in (settings.get("extra") or []) if isinstance(e, dict) and e.get("date")]
    return settings


def _read_cache() -> Dict[str, Dict[str, List[Dict[str, Any]]]]:
    try:
        data = json.loads(HOLIDAYS_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _write_cache(data: Dict[str, Any]) -> None:
    """Escritura atómica: la escriben Apache y el cron con usuarios distintos."""
    HOLIDAYS_PATH.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=HOLIDAYS_PATH.parent, prefix=".holidays.", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=1)
        os.chmod(tmp, 0o664)
        os.replace(tmp, HOLIDAYS_PATH)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def fetch_year(year: int, country: str) -> List[Dict[str, Any]]:
    """Festivos de ``country`` en ``year`` desde Nager.Date (``counties`` None = todo el país)."""
    response = requests.get(NAGER_URL.format(year=int(year), country=country), timeout=FETCH_TIMEOUT_SECONDS)
    if response.status_code != 200:
        raise OSError(f"Nager.Date respondió {response.status_code}")
    return [{"date": h["date"], "name": h.get("localName") or h.get("name") or "",
             "counties": h.get("counties")} for h in response.json()]


def refresh_holidays(years: Iterable[int], cfg: Optional[Dict[str, Any]] = None) -> List[str]:
    """Descarga los años indicados y actualiza la caché. Devuelve los errores (la caché previa se conserva)."""
    country = holiday_settings(cfg)["country"]
    if not country:
        return []
    cache = _read_cache()
    errors: List[str] = []
    changed = False
    for year in years:
        try:
            cache.setdefault(country, {})[str(year)] = fetch_year(year, country)
            changed = True
        except (OSError, ValueError, KeyError, requests.RequestException) as exc:
            errors.append(f"{country} {year}: {exc}")
    if changed:
        _write_cache(cache)
    return errors


def ensure_cached(years: Iterable[int], cfg: Optional[Dict[str, Any]] = None) -> List[str]:
    """Descarga solo los años que faltan en la caché."""
    country = holiday_settings(cfg)["country"]
    cached = _read_cache().get(country, {})
    missing = [y for y in years if str(y) not in cached]
    return refresh_holidays(missing, cfg) if missing and country else []


def holidays_for_year(year: int, cfg: Optional[Dict[str, Any]] = None) -> Dict[date, str]:
    """Festivos de un año: los de la caché que aplican a la comunidad más las fechas manuales."""
    settings = holiday_settings(cfg)
    result: Dict[date, str] = {}
    for item in _read_cache().get(settings["country"], {}).get(str(year), []) if settings["country"] else []:
        counties = item.get("counties")
        if counties is None or (settings["subdivision"] and settings["subdivision"] in counties):
            try:
                result[date.fromisoformat(item["date"])] = item.get("name") or "Festivo"
            except (KeyError, ValueError):
                continue
    for extra in settings["extra"]:
        try:
            d = date.fromisoformat(extra["date"])
        except ValueError:
            continue
        if d.year == year:
            result[d] = extra.get("name") or "Festivo"
    return result


def holiday_name(d: date) -> Optional[str]:
    return holidays_for_year(d.year).get(d)


def is_holiday(d: date) -> bool:
    return holiday_name(d) is not None


def holidays_between(start: date, end: date) -> Dict[date, str]:
    """Festivos entre ``start`` y ``end`` (ambos incluidos)."""
    cfg = load_config()
    result: Dict[date, str] = {}
    for year in range(start.year, end.year + 1):
        result.update({d: n for d, n in holidays_for_year(year, cfg).items() if start <= d <= end})
    return dict(sorted(result.items()))


def parse_extra_holidays(text: str) -> List[Dict[str, str]]:
    """Una fecha por línea (``dd-mm-aaaa``, ``dd/mm/aaaa`` o ``aaaa-mm-dd``) y un nombre opcional.

    Lanza ``ValueError`` con el número de línea si una fecha no es válida.
    """
    result: List[Dict[str, str]] = []
    for number, line in enumerate((text or "").splitlines(), start=1):
        line = line.strip()
        if not line:
            continue
        token, _, name = line.partition(" ")
        try:
            if len(token) == 10 and token[4] == "-":
                d = date.fromisoformat(token)
            else:
                day, month, year = token.replace("/", "-").split("-")
                d = date(int(year), int(month), int(day))
        except ValueError:
            raise ValueError(f"Fecha no válida en la línea {number}: «{token}» (usa dd-mm-aaaa).") from None
        result.append({"date": d.isoformat(), "name": name.strip() or "Festivo"})
    return result
