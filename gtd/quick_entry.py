"""Parser de entrada rápida (fechas, horas, prioridad, recurrencia, #proyecto, f:carpeta, @etiquetas)."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from typing import Callable, List, Optional, Tuple

from gtd.utils import _add_months, _today_madrid, normalize_name, normalize_tag_key, nth_weekday_of_month
from gtd.roles import role_tag_names
from gtd.holidays import is_holiday


RECURRENCE_PATTERNS = {
    r"\bcada\s+d[ií]a\b": "FREQ=DAILY;INTERVAL=1",
    r"\bcada\s+semana\b": "FREQ=WEEKLY;INTERVAL=1",
    r"\bcada\s+mes\b": "FREQ=MONTHLY;INTERVAL=1",
    r"\bcada\s+año\b": "FREQ=YEARLY;INTERVAL=1",
    r"\bcada\s+laboral\b": "FREQ=WORKDAY;INTERVAL=1",
}


# URLs literales: nada dentro de ellas es un token (#fragmento, @usuario, 12:30, 2026/11…).
URL_RE = re.compile(r'(?:https?://|www\.)[^\s"<>]+', re.IGNORECASE)


def _mask_quoted_text(raw_text: str) -> str:
    """Copia del texto con lo que no debe interpretarse (comillas y URLs) cambiado por espacios.

    Mantiene las posiciones, así que una coincidencia en la copia sirve para recortar el original.
    """
    chars = list(raw_text or "")
    in_quotes = False
    for index, char in enumerate(chars):
        if char == '"':
            in_quotes = not in_quotes
            chars[index] = " "
        elif in_quotes:
            chars[index] = " "
    for match in URL_RE.finditer(raw_text or ""):
        chars[match.start():match.end()] = " " * (match.end() - match.start())
    return "".join(chars)


def _unquoted_matches(pattern, raw_text: str):
    text = raw_text or ""
    visible = _mask_quoted_text(text)
    return [match for match in pattern.finditer(text) if not visible[match.start()].isspace()]


def _first_unquoted_match(pattern, raw_text: str):
    matches = _unquoted_matches(pattern, raw_text)
    return matches[0] if matches else None


def _remove_unquoted_matches(raw_text: str, pattern) -> str:
    text = raw_text or ""
    for match in reversed(_unquoted_matches(pattern, text)):
        text = text[:match.start()] + " " + text[match.end():]
    return text


def _unquote_title(raw_text: str) -> str:
    return re.sub(r'"([^"]*)"', r"\1", raw_text or "")


WEEKDAY_CODES = {
    "lunes": "MO", "martes": "TU", "miércoles": "WE", "miercoles": "WE", "jueves": "TH",
    "viernes": "FR", "sábado": "SA", "sabado": "SA", "domingo": "SU",
}
_DAY = r"(?:lunes|martes|mi[ée]rcoles|jueves|viernes|s[áa]bado|domingo)"
_DAY_LIST = rf"{_DAY}(?:\s*,\s*{_DAY})*(?:\s+y\s+{_DAY})?"
ORDINALS = {"primer": 1, "primero": 1, "segundo": 2, "tercer": 3, "tercero": 3, "cuarto": 4,
            "último": -1, "ultimo": -1}
UNIT_FREQ = {"d": "DAILY", "s": "WEEKLY", "m": "MONTHLY", "a": "YEARLY"}

RECURRENCE_NTH_WEEKDAY_RE = re.compile(
    rf"\bcada\s+(primero?|segundo|tercero?|cuarto|[úu]ltimo)\s+({_DAY})\s+del?\s+mes\b", re.IGNORECASE)
RECURRENCE_WEEKS_DAYS_RE = re.compile(
    rf"\bcada\s+(\d+)\s+semanas?\s+(?:el\s+|los\s+)?({_DAY_LIST})\b", re.IGNORECASE)
RECURRENCE_DAYS_RE = re.compile(rf"\bcada\s+({_DAY_LIST})\b", re.IGNORECASE)
RECURRENCE_EVERY_N_RE = re.compile(r"\bcada\s+(\d+)\s+(d[ií]as?|semanas?|mes(?:es)?|años?)\b", re.IGNORECASE)


def _weekday_codes(day_list: str) -> str:
    codes = [WEEKDAY_CODES[d.lower()] for d in re.findall(_DAY, day_list, flags=re.IGNORECASE)]
    return ",".join(dict.fromkeys(codes))


def _recurrence_patterns():
    """(regex, función match → RRULE) en orden de preferencia: los patrones largos primero."""
    yield RECURRENCE_NTH_WEEKDAY_RE, lambda m: (
        f"FREQ=MONTHLY;INTERVAL=1;BYDAY={ORDINALS[m.group(1).lower()]}{WEEKDAY_CODES[m.group(2).lower()]}")
    yield RECURRENCE_WEEKS_DAYS_RE, lambda m: (
        f"FREQ=WEEKLY;INTERVAL={max(int(m.group(1)), 1)};BYDAY={_weekday_codes(m.group(2))}")
    yield RECURRENCE_DAYS_RE, lambda m: f"FREQ=WEEKLY;INTERVAL=1;BYDAY={_weekday_codes(m.group(1))}"
    yield RECURRENCE_EVERY_N_RE, lambda m: (
        f"FREQ={UNIT_FREQ[m.group(2)[0].lower()]};INTERVAL={max(int(m.group(1)), 1)}")
    for pattern, rule in RECURRENCE_PATTERNS.items():
        yield re.compile(pattern, flags=re.IGNORECASE), (lambda m, rule=rule: rule)


def extract_recurrence_from_quick(raw_text: str, recurrence: Optional[str] = None) -> Tuple[Optional[str], str]:
    """Extrae la recurrencia ``cada …`` del texto y la quita del título.

    Admite los patrones fijos (``RECURRENCE_PATTERNS``), ``cada N días|semanas|meses|años``,
    ``cada lunes y jueves``, ``cada 2 semanas el lunes`` y ``cada primer lunes de mes``
    (``primer``…``cuarto``, ``último``). ``recurrence`` (la del formulario) prevalece,
    pero el texto se quita igualmente.
    """
    cleaned = raw_text or ""
    for pattern, to_rule in _recurrence_patterns():
        match = _first_unquoted_match(pattern, cleaned)
        if match:
            if not recurrence:
                recurrence = to_rule(match)
            cleaned = cleaned[:match.start()] + " " + cleaned[match.end():]
            break
    return recurrence, re.sub(r"\s+", " ", cleaned).strip()


def first_occurrence_date(rule: Optional[str], today: date,
                          is_holiday: Optional[Callable[[date], bool]] = None) -> Optional[date]:
    """Primera fecha (hoy incluido) de una regla con ``BYDAY`` o ``WORKDAY``; None para las demás.

    En ``WORKDAY`` es el primer día de lunes a viernes que no es festivo (si se da ``is_holiday``).
    """
    parts = dict(p.split("=", 1) for p in (rule or "").upper().split(";") if "=" in p)
    if parts.get("FREQ") == "WORKDAY":
        day = today
        while day.weekday() >= 5 or (is_holiday and is_holiday(day)):
            day += timedelta(days=1)
        return day
    byday = parts.get("BYDAY")
    if not byday:
        return None
    codes = list(WEEKDAY_CODES.values())
    order = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"]
    if parts.get("FREQ") == "MONTHLY":
        m = re.fullmatch(r"([+-]?\d)?(MO|TU|WE|TH|FR|SA|SU)", byday.split(",")[0])
        if not m:
            return None
        n, weekday = int(m.group(1) or 1), order.index(m.group(2))
        for months in range(0, 13):
            month_start = _add_months(date(today.year, today.month, 1), months)
            occ = nth_weekday_of_month(month_start.year, month_start.month, weekday, n)
            if occ and occ >= today:
                return occ
        return None
    targets = [order.index(c) for c in byday.split(",") if c in codes]
    if not targets:
        return None
    return today + timedelta(days=min((t - today.weekday()) % 7 for t in targets))


# Etiqueta del Inbox: cualquier carácter salvo espacio, @ y #; la puntuación final
# (",", ".", ";", ":", "!", "?", ")") no forma parte del nombre pero sí del token.
QUICK_TAG_RE = re.compile(r'@([^\s@#]+?)[,.;:!?)\]]*(?=\s|$|[@#])')
# Un "#dd-mm-aaaa" no es un proyecto.
_DATE_LIKE_PROJECT_RE = re.compile(r"\d{2}-\d{2}-\d{4}")
# Grupo 1 = nombre entrecomillado (con espacios), grupo 2 = nombre sin comillas (sin espacios)
PROJ_RE = re.compile(r'#(?:"([^"]+)"|([A-Za-z0-9_\-áéíóúÁÉÍÓÚñÑ][A-Za-z0-9_\-áéíóúÁÉÍÓÚñÑ]*))')
FOLDER_RE = re.compile(r'(?<![a-zA-Z])f:(?:"([^"]+)"|([A-Za-z0-9_\-áéíóúÁÉÍÓÚñÑ][A-Za-z0-9_\-áéíóúÁÉÍÓÚñÑ]*))')


def is_periodic_tag_name(tag_name: str) -> bool:
    key = normalize_tag_key(tag_name)
    return key in {normalize_tag_key(n) for n in role_tag_names("periodic")}
    
    
DATE_TOKEN_RE = re.compile(
    r'(?<!\S)\*('
    r'\d{1,2}(?:-|/)\d{1,2}(?:(?:-|/)\d{4})?'
    r'|hoy'
    r'|mañana'
    r'|lunes|martes|miércoles|miercoles|jueves|viernes|sábado|sabado|domingo'
    r'|\+\d+'
    r')\b',
    re.IGNORECASE
)

# Fecha de inicio: «>fecha» con los mismos formatos que «*fecha».
START_TOKEN_RE = re.compile(r'(?<!\S)>' + DATE_TOKEN_RE.pattern[len(r'(?<!\S)\*'):], re.IGNORECASE)

DATE_BARE_RE = re.compile(
    r'(?<![#@\w])('
    r'\d{1,2}(?:-|/)\d{1,2}(?:(?:-|/)\d{4})?'
    r')\b'
)

TIME_TOKEN_RE = re.compile(r'(?<!\S)(?:h:)?(\d{1,2}:\d{2})\b', re.IGNORECASE)
PRIORITY_TOKEN_RE = re.compile(r'(?<!\S)\^(alta|media|baja)\b', re.IGNORECASE)


def extract_priority_from_quick(raw_text: str) -> Tuple[Optional[int], str]:
    """
    Devuelve (priority, cleaned_text).

    Soporta tokens en texto:
    - ^alta
    - ^media
    - ^baja
    """
    s = (raw_text or "").strip()
    if not s:
        return None, s

    m = PRIORITY_TOKEN_RE.search(_mask_quoted_text(s))
    if not m:
        return None, s

    raw = (m.group(1) or "").strip().lower()
    prio_map = {
        "alta": 1,
        "media": 2,
        "baja": 3,
    }
    priority = prio_map.get(raw)
    cleaned = (s[:m.start()] + " " + s[m.end():]).strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    return priority, cleaned

def parse_due_token(token: str) -> date:
    token = (token or "").strip().lower()

    today = _today_madrid()

    if token == "hoy":
        return today

    if token == "mañana":
        return today + timedelta(days=1)

    weekdays = {
        "lunes": 0,
        "martes": 1,
        "miércoles": 2,
        "miercoles": 2,
        "jueves": 3,
        "viernes": 4,
        "sábado": 5,
        "sabado": 5,
        "domingo": 6,
    }
    if token in weekdays:
        days_ahead = (weekdays[token] - today.weekday()) % 7 or 7
        return today + timedelta(days=days_ahead)

    if token.startswith("+") and token[1:].isdigit():
        return today + timedelta(days=int(token[1:]))

    m = re.fullmatch(r'(\d{1,2})([-/])(\d{1,2})(?:\2(\d{4}))?', token)
    if m:
        day = int(m.group(1))
        month = int(m.group(3))
        if m.group(4):
            return datetime.strptime(f"{day:02d}-{month:02d}-{m.group(4)}", "%d-%m-%Y").date()
        # Sin año: la próxima vez que llega ese día (si ya pasó este año, el siguiente).
        due = datetime.strptime(f"{day:02d}-{month:02d}-{today.year}", "%d-%m-%Y").date()
        if due < today:
            due = datetime.strptime(f"{day:02d}-{month:02d}-{today.year + 1}", "%d-%m-%Y").date()
        return due

    raise ValueError(f"Fecha inválida: {token}")


def extract_due_date_from_quick(raw_text: str) -> Tuple[Optional[date], str]:
    """
    Devuelve (due_date, cleaned_text)

    Soporta:
    - *15-03 o *15/03
    - *15-03-2026 o *15/03/2026
    - *hoy
    - *mañana
    - *lunes (también martes, miércoles, jueves, viernes, sábado y domingo)
    - *+3
    - 15-03 o 15/03
    - 15-03-2026 o 15/03/2026

    Prioridad:
    1) fecha con *
    2) fecha 'bare' sin prefijo
    """
    s = (raw_text or "").strip()
    if not s:
        return None, s

    # 1) Buscar primero fecha con prefijo *
    visible = _mask_quoted_text(s)
    m = DATE_TOKEN_RE.search(visible)
    if m:
        token = m.group(1)
        due_date = parse_due_token(token)
        cleaned = (s[:m.start()] + " " + s[m.end():]).strip()
        cleaned = re.sub(r"\s+", " ", cleaned)
        return due_date, cleaned

    # 2) Buscar palabras clave de fecha sin prefijo
    m = re.search(
        r'(?<!\w)(hoy|mañana|lunes|martes|miércoles|miercoles|jueves|viernes|sábado|sabado|domingo)(?!\w)',
        visible,
        re.IGNORECASE,
    )
    if m:
        token = m.group(1).lower()
        due_date = parse_due_token(token)
        cleaned = (s[:m.start()] + " " + s[m.end():]).strip()
        cleaned = re.sub(r"\s+", " ", cleaned)
        return due_date, cleaned

    # 3) Si no hay *, buscar fecha "bare" (sin prefijo)
    m = DATE_BARE_RE.search(visible)
    if m:
        token = m.group(1)
        due_date = parse_due_token(token)
        cleaned = (s[:m.start()] + " " + s[m.end():]).strip()
        cleaned = re.sub(r"\s+", " ", cleaned)
        return due_date, cleaned

    return None, s


def extract_start_date_from_quick(raw_text: str) -> Tuple[Optional[date], str]:
    """Devuelve (start_date, cleaned_text) para el token ``>fecha`` (``>+7``, ``>lunes``, ``>25-12``…)."""
    s = (raw_text or "").strip()
    # En el texto original el «>» debe ir tras un espacio (no pegado a una URL enmascarada).
    m = next((m for m in START_TOKEN_RE.finditer(_mask_quoted_text(s))
              if m.start() == 0 or s[m.start() - 1].isspace()), None)
    if not m:
        return None, s
    start_date = parse_due_token(m.group(1))
    cleaned = re.sub(r"\s+", " ", (s[:m.start()] + " " + s[m.end():]).strip())
    return start_date, cleaned


def parse_due_time_token(token: str) -> time:
    m = re.fullmatch(r'(\d{1,2}):(\d{2})', (token or '').strip())
    if not m:
        raise ValueError(f"Hora inválida: {token}")

    hh = int(m.group(1))
    mm = int(m.group(2))
    if hh < 0 or hh > 23 or mm < 0 or mm > 59:
        raise ValueError(f"Hora inválida: {token}")

    return time(hour=hh, minute=mm)


def extract_due_time_from_quick(raw_text: str) -> Tuple[Optional[time], str]:
    """
    Devuelve (due_time, cleaned_text)

    Soporta HH:MM y h:HH:MM
    Ejemplos válidos: 23:30, 8:05, h:23:30, h:8:05
    """
    s = (raw_text or '').strip()
    if not s:
        return None, s

    m = TIME_TOKEN_RE.search(_mask_quoted_text(s))
    if not m:
        return None, s

    due_time = parse_due_time_token(m.group(1))
    cleaned = (s[:m.start()] + " " + s[m.end():]).strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    return due_time, cleaned


def parse_task_quick_entry(raw_title: str) -> Tuple[str, List[str], Optional[str], Optional[str]]:
    """Extrae ``@etiquetas``, ``#proyecto`` y ``f:carpeta`` y devuelve (título, etiquetas, proyecto, carpeta).

    Es el último paso de ``parse_quick_entry`` y lo reutilizan las rutas que extraen
    fecha/hora por su cuenta (editar tarea, importación de Gmail/Calendar), así que
    todas aplican las mismas reglas. Un ``#dd-mm-aaaa`` no cuenta como proyecto.
    """
    raw = raw_title or ""
    tags = [normalize_name(m.group(1)) for m in _unquoted_matches(QUICK_TAG_RE, raw)]
    tags = [t for t in tags if t]

    project = None
    m_proj = _first_unquoted_match(PROJ_RE, raw)
    if m_proj:
        candidate = normalize_name(m_proj.group(1) or m_proj.group(2) or "")
        if candidate and not _DATE_LIKE_PROJECT_RE.fullmatch(candidate):
            project = candidate

    m_folder = _first_unquoted_match(FOLDER_RE, raw)
    folder = normalize_name(m_folder.group(1) or m_folder.group(2) or "") if m_folder else None

    title = _remove_unquoted_matches(raw, QUICK_TAG_RE)
    title = _remove_unquoted_matches(title, PROJ_RE)
    title = _remove_unquoted_matches(title, FOLDER_RE)
    title = _unquote_title(title)
    title = re.sub(r"\s+", " ", title).strip(" -_,.;:")
    return title, tags, project, folder or None


def parse_tags_csv(tags_csv: str) -> List[str]:
    # Se aceptan etiquetas separadas por comas o espacios, con o sin prefijo @.
    # Ejemplos: "@NextAction, @Casa" | "@NextAction @Casa" | "next casa".
    s = (tags_csv or "").strip()
    if not s:
        return []

    parts = [p.strip() for p in re.split(r"[\s,]+", s) if p.strip()]
    tags = []

    for part in parts:
        if not part.startswith("@"):
            part = "@" + part
        m = QUICK_TAG_RE.match(part)
        if m:
            tags.append(normalize_name(m.group(1)))

    return tags


@dataclass
class QuickEntry:
    """Resultado de interpretar una línea de entrada rápida."""
    title: str
    tags: List[str] = field(default_factory=list)
    project: Optional[str] = None
    folder: Optional[str] = None
    due_date: Optional[date] = None
    due_time: Optional[time] = None
    priority: Optional[int] = None
    recurrence: Optional[str] = None
    start_date: Optional[date] = None


def parse_quick_entry(raw: str, *, parse_date: bool = True, parse_time: bool = True,
                      recurrence: Optional[str] = None) -> QuickEntry:
    """Interpreta ``Tarea @etiqueta #proyecto f:carpeta *fecha >inicio HH:MM ^prioridad cada …``.

    La usan el Inbox (``/tasks/create``) y el alta desde proyecto/carpeta
    (``/tasks/quick_add``). Orden: prioridad → recurrencia → inicio → fecha → hora →
    etiquetas/proyecto/carpeta/título (``parse_task_quick_entry``). El texto entre
    comillas y las URLs no se interpretan.

    ``parse_date``/``parse_time`` a False cuando el formulario ya trae fecha/hora
    (el token queda entonces en el título). ``recurrence`` es la regla del formulario,
    que prevalece sobre ``cada …``. Lanza ``ValueError`` si una fecha u hora es inválida.
    """
    work = raw or ""
    priority, work = extract_priority_from_quick(work)
    # La recurrencia va antes que la fecha: «cada lunes» no es la fecha «lunes».
    recurrence, work = extract_recurrence_from_quick(work, recurrence)
    # La fecha de inicio va antes que la de vencimiento: «>lunes» no es la fecha «lunes».
    start_date, work = extract_start_date_from_quick(work)
    due_date = due_time = None
    if parse_date:
        due_date, work = extract_due_date_from_quick(work)
        if due_date is None:
            due_date = first_occurrence_date(recurrence, _today_madrid(), is_holiday)
    if parse_time:
        due_time, work = extract_due_time_from_quick(work)
    title, tags, project, folder = parse_task_quick_entry(work)

    return QuickEntry(title=title, tags=tags, project=project, folder=folder, due_date=due_date,
                      due_time=due_time, priority=priority, recurrence=recurrence, start_date=start_date)
