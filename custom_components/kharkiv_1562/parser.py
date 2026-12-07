"""Parse the HTML fragments returned by the public 1562 website.

No third-party parser required. Tested against the real HTML response supplied
on 7 December 2026. The service can change its markup without notice.
"""
from __future__ import annotations

from datetime import datetime
from html import unescape
import re
from zoneinfo import ZoneInfo

CARD_OPEN = re.compile(r'<div\b[^>]*\bid=["\']infoId(\d+)["\'][^>]*>', re.I)
TAG = re.compile(r"<[^>]*>")
DATE_TAG = re.compile(r'<p\b[^>]*>\s*(Початок|Кінець|Заплановано):\s*([^<]+)</p>', re.I)


def _plain(raw: str) -> str:
    return " ".join(unescape(TAG.sub(" ", raw)).split())


def _one(pattern: str, html: str) -> str:
    m = re.search(pattern, html, re.I | re.S)
    return _plain(m.group(1)) if m else ""


def _date(text: str, tz: ZoneInfo) -> datetime | None:
    text = text.strip()
    for fmt in ("%d.%m.%y %H:%M", "%d.%m.%Y %H:%M"):
        try:
            return datetime.strptime(text, fmt).replace(tzinfo=tz)
        except ValueError:
            pass
    return None


def _street_short(street: str) -> str:
    # "Нескорених вул., м.Харків" -> "Нескорених"
    name = re.split(r"\s+(?:вул|просп|пров|наб|шосе)\.", street, maxsplit=1, flags=re.I)[0]
    return re.sub(r"^(?:вул|просп|пров|наб|шосе)\.?\s*", "", name, flags=re.I).strip()


def _has_house(card: str, street: str, house: str) -> bool:
    name = _street_short(street)
    # Each street list is terminated by <br> in the original response.
    m = re.search(
        r"(?:вул|просп|пров|наб|шосе)\s*\.\s*" + re.escape(name)
        + r"\s+буд\.\s*([^<]+)", card, re.I
    )
    if not m:
        return False
    houses = [_plain(v).casefold() for v in unescape(m.group(1)).split(",")]
    # Exact match: 48 != 48-А, 48-Е, 2/48.
    return house.casefold().strip() in houses


def _is_electricity(title: str, subtitle: str, performer: str) -> bool:
    title_lower = title.casefold()
    summary = (title + " " + subtitle + " " + performer).casefold()
    # КП ХТМ warnings about electricity *at a heating source* are excluded.
    if "опалення та гв" in title_lower or "гаряч" in title_lower:
        return False
    return (
        "харківобленерго" in summary and ("відключ" in summary or "електро" in summary)
        or "відключення зовнішніх електромереж" in title_lower
        or ("відключ" in title_lower and "електро" in title_lower)
    )


def parse_notices(content: str, street: str, house: str, timezone: str) -> tuple[list[dict], int]:
    """Return notices for a *specific house*, including dates and category."""
    tz = ZoneInfo(timezone)
    matches = list(CARD_OPEN.finditer(content))
    notices = []
    for index, match in enumerate(matches):
        card = content[match.start():matches[index + 1].start() if index + 1 < len(matches) else len(content)]
        if not _has_house(card, street, house):
            continue
        title = _one(r"<h5\b[^>]*>(.*?)</h5>", card)
        subtitle = _one(r"<pre\b[^>]*>(.*?)</pre>", card)
        performer = _one(r"Виконавець\s*<br\s*/?>\s*([^<]+)", card)
        if not _is_electricity(title, subtitle, performer):
            continue
        date_tags = {
            key.casefold(): _date(_plain(value), tz)
            for key, value in DATE_TAG.findall(card)
        }
        start = date_tags.get("початок")
        end = date_tags.get("кінець") or date_tags.get("заплановано")
        if not start or not end:
            continue
        category = _one(r"<h5\b[^>]*>.*?<span\b[^>]*>(.*?)</span>", card).strip(" ~")
        kind = (
            "planned" if "планов" in category.casefold()
            else "emergency" if "аварійн" in (title + " " + category).casefold()
            else "other"
        )
        notices.append({
            "id": match.group(1),
            "title": title.split(" ~ ")[0],
            "description": subtitle[:350],
            "category": category,
            "kind": kind,
            "performer": performer,
            "start": start.isoformat(),
            "end": end.isoformat(),
            "end_is_estimated": "заплановано" in date_tags and "кінець" not in date_tags,
            "modified": _one(r"Дата модифікації\s*<br\s*/?>\s*([^<]+)", card),
        })
    return notices, len(matches)
