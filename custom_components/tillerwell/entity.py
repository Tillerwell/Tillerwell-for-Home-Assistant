"""Shared base entity."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .coordinator import HearthCoordinator


def iso(epoch: Any) -> str | None:
    """An epoch from the box as an ISO date and time (UTC), or None when it is missing or not a time."""
    if not isinstance(epoch, (int, float)) or isinstance(epoch, bool) or epoch <= 0:
        return None
    return datetime.fromtimestamp(epoch, tz=UTC).isoformat()


class HearthEntity(CoordinatorEntity[HearthCoordinator]):
    """An entity of one Hearth box."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: HearthCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self._attr_translation_key = key
        self._attr_unique_id = f"{coordinator.config_entry.unique_id}_{key}"
        self._attr_device_info = coordinator.device_info

    @property
    def status(self) -> dict[str, Any]:
        """The latest /api/status document."""
        return self.coordinator.data.status

    @property
    def info(self) -> dict[str, Any]:
        """The latest /api/info document."""
        return self.coordinator.data.info
