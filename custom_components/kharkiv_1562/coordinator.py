"""Fetch and aggregate Kharkiv 1562 notices and fire notice transitions."""
from __future__ import annotations

from datetime import timedelta, datetime
import hashlib
import json
import logging
import uuid
from urllib.parse import urlencode

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .changes import ChangeTracker
from .const import (
    API_URL, PAGE_URL, DOMAIN, UPDATE_INTERVAL,
    ORGANIZATIONS, SERVICE_GROUPS, INFORM_TYPES, DISTRIBUTION_POINTS,
    CONF_STREET, CONF_HOUSE, CONF_STREET_ID, CONF_HOUSE_ID,
)
from .parser import parse_notices

_LOGGER = logging.getLogger(__name__)


def _build_form_data(config: dict) -> tuple[bytes, str]:
    """Create a multipart form matching the site's browser AJAX request."""
    today = dt_util.now().date()
    fields = [
        ("from", (today - timedelta(days=1)).strftime("%Y/%m/%d")),
        ("to", (today + timedelta(days=2)).strftime("%Y/%m/%d")),
        ("streetid", config[CONF_STREET_ID]),
        ("skyscraperid", config[CONF_HOUSE_ID]),
        ("street", config[CONF_STREET]),
        ("house", config[CONF_HOUSE]),
        ("radio1580works", "3"),
        ("radio1580datetype", "1"),
    ]
    for name, seq in (
        ("organizationMultiSelect[]", ORGANIZATIONS),
        ("ServiceGroup[]", SERVICE_GROUPS),
        ("InformType[]", INFORM_TYPES),
        ("DistributionPoint[]", DISTRIBUTION_POINTS),
    ):
        fields += [(name, str(value)) for value in seq]
    fields.append(("DistributionPointCountAll", "9"))
    inner = urlencode(fields)
    multipart = [
        ("data", inner), ("rn", "0"), ("all", "1"), ("isFrame", ""),
        ("hr", "1"), ("ls", "0"), ("conf", "0"), ("frameJeoId", "0"),
    ]
    boundary = "----HomeAssistant1562" + uuid.uuid4().hex
    parts = []
    for name, val in multipart:
        parts.extend([
            f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n'.encode(),
            val.encode("utf-8"),
            b"\r\n",
        ])
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), boundary


class KharkivCoordinator(DataUpdateCoordinator[dict]):
    """Update and share 1562 information with entities and automations."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass, _LOGGER, name=f"Kharkiv 1562: {entry.data[CONF_HOUSE]}",
            update_interval=UPDATE_INTERVAL,
        )
        self.entry = entry
        self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=35))
        self._initialized_cookie = False
        self._tracker = ChangeTracker()

    async def async_close(self) -> None:
        await self.session.close()

    async def _async_update_data(self) -> dict:
        try:
            if not self._initialized_cookie:
                async with self.session.get(PAGE_URL) as response:
                    response.raise_for_status()
                    await response.read()
                self._initialized_cookie = True

            body, boundary = _build_form_data(self.entry.data)
            async with self.session.post(
                API_URL,
                data=body,
                headers={
                    "Accept": "*/*",
                    "Content-Type": f"multipart/form-data; boundary={boundary}",
                    "Origin": "https://1562.kharkivrada.gov.ua",
                    "Referer": PAGE_URL,
                    "X-Requested-With": "XMLHttpRequest",
                },
            ) as response:
                response.raise_for_status()
                content = await response.text()

            notices, card_count = parse_notices(
                content,
                self.entry.data[CONF_STREET],
                self.entry.data[CONF_HOUSE],
                self.hass.config.time_zone,
            )
            # Do not interpret network errors or unexpected HTML as "no outage".
            if not card_count and not any(x in content.lower() for x in (
                "loadedid", "не знайдено", "нічого не знайдено", "немає оголошень"
            )):
                raise ValueError(f"Unexpected 1562 reply: {content[:90]!r}")

            now = dt_util.now()
            future = [n for n in notices if datetime.fromisoformat(n["end"]) > now]
            future.sort(key=lambda item: (item["start"], item["id"]))
            active = [n for n in future if datetime.fromisoformat(n["start"]) <= now]
            upcoming = [n for n in future if datetime.fromisoformat(n["start"]) > now]
            fingerprint_data = [
                (n["id"], n["start"], n["end"], n["modified"], n["kind"], n["title"])
                for n in sorted(future, key=lambda x: x["id"])
            ]
            fingerprint = hashlib.sha256(
                json.dumps(fingerprint_data, ensure_ascii=False).encode()
            ).hexdigest()[:16]
            snapshot = {
                "status": "active" if active else ("upcoming" if upcoming else "clear"),
                "active_count": len(active),
                "upcoming_count": len(upcoming),
                "total_notices_in_reply": card_count,
                "revision": fingerprint,
                "events": future[:12],
                "checked_at": now.isoformat(),
            }

            old_data = self.data
            changes = self._tracker.update(notices, now)
            address = f"{self.entry.data[CONF_STREET]}, {self.entry.data[CONF_HOUSE]}"
            base = {
                "config_entry_id": self.entry.entry_id,
                "street_id": self.entry.data[CONF_STREET_ID],
                "house_id": self.entry.data[CONF_HOUSE_ID],
                "address": address,
            }
            # One batch per poll: 5 announcements changed -> one Telegram message.
            if changes:
                self.hass.bus.async_fire("kharkiv_1562_notices_changed", {
                    **base,
                    "changes": changes,
                    "active_count": len(active),
                    "upcoming_count": len(upcoming),
                    "checked_at": now.isoformat(),
                })
            # Keep legacy event for automations built for 0.1.x.
            if old_data is not None and old_data.get("revision") != fingerprint:
                self.hass.bus.async_fire("kharkiv_1562_data_changed", {
                    **base,
                    **snapshot,
                })
            return snapshot
        except (aiohttp.ClientError, TimeoutError, ValueError, UnicodeError) as err:
            self._initialized_cookie = False
            raise UpdateFailed(f"Cannot retrieve Kharkiv 1562 notices: {err}") from err
