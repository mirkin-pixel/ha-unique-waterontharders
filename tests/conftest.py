"""Fixtures for the Unique Waterontharder tests."""

from __future__ import annotations

import importlib
import sys
from typing import Any

try:
    import pytest_homeassistant  # noqa: F401
except ImportError:
    # The oldest supported Home Assistant predates pytest-homeassistant, so
    # there the package it replaced is offered under the new name.
    for _module in ("", ".common", ".test_util", ".test_util.aiohttp"):
        sys.modules[f"pytest_homeassistant{_module}"] = importlib.import_module(
            f"pytest_homeassistant_custom_component{_module}"
        )

from homeassistant.const import CONF_API_KEY
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.unique_waterontharder.const import API_URL, DOMAIN

MOCK_API_KEY = "test-api-key"
MOCK_SERIAL = "12345678"

MOCK_DEVICE: dict[str, Any] = {
    "serienummer": 12345678,
    "model": "Smart Duo",
    "capaciteit": 10,
    "datum_aangemaakt": "2023-09-13 10:34:11",
    "laatste_update": "2025-12-25 04:26:22",
    "regeneraties": 42,
    "gemiddeld": "3.5",
    "offline_alert": 0,
    "zout_niveau": 80,
}


@pytest.fixture(autouse=True)
def no_deprecated_use(caplog: pytest.LogCaptureFixture) -> Any:
    """Fail a test in which Home Assistant reports this integration's use of
    something on its way out.

    Home Assistant logs that with the version it stops working in; caught here,
    it is found in CI, against the beta too, before a user finds it.
    """
    yield
    reported = [
        record.getMessage()
        for record in caplog.get_records("call")
        if f"Detected that custom integration '{DOMAIN}'" in record.getMessage()
        or (DOMAIN in record.getMessage() and "deprecated" in record.getMessage())
    ]
    assert not reported, reported


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Enable loading custom integrations in all tests."""


@pytest.fixture
def mock_config_entry() -> MockConfigEntry:
    """Return a mock config entry."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="Unique Waterontharder",
        data={CONF_API_KEY: MOCK_API_KEY},
    )


@pytest.fixture
def mock_api(aioclient_mock: AiohttpClientMocker) -> AiohttpClientMocker:
    """Mock a successful API response with one softener."""
    aioclient_mock.get(API_URL, json=[MOCK_DEVICE])
    return aioclient_mock


def set_api_response(
    aioclient_mock: AiohttpClientMocker, devices: list[dict[str, Any]]
) -> None:
    """Replace the mocked API response."""
    aioclient_mock.clear_requests()
    aioclient_mock.get(API_URL, json=devices)


async def setup_integration(hass: HomeAssistant, entry: MockConfigEntry) -> bool:
    """Set up the integration with a config entry."""
    entry.add_to_hass(hass)
    result = await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return result


def our_device(hass: HomeAssistant, entry: MockConfigEntry) -> dr.DeviceEntry | None:
    """Return the device the entry registered for the mocked softener.

    Asked of the entry rather than of whatever device carries the identifier,
    so a test cannot pass on a device another entry left behind. Newer Home
    Assistant asks that in one call; the oldest release this integration
    supports does not have it yet, so there the entry is checked by hand.
    """
    registry = dr.async_get(hass)
    identifier = (DOMAIN, MOCK_SERIAL)
    if hasattr(registry, "async_get_device_by_identifier"):
        return registry.async_get_device_by_identifier(identifier, entry.entry_id)
    device = registry.async_get_device(identifiers={identifier})
    if device is None or entry.entry_id not in device.config_entries:
        return None
    return device
