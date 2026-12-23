"""Fault wording that differs from the heater's own.

The heater calls code 14 "Faulty water pump", and boxes before firmware 1.104 pass that on. It appears whenever the
pump is not moving coolant, and the usual cause is air in the coolant after the system ran low, not a broken pump, so
every Hearth surface says "Water pump not circulating" for code 14 whatever name the box sends.
"""

from __future__ import annotations

from typing import Any

FAULT_NAMES = {14: "Water pump not circulating"}


def fault_name(code: Any, name: Any) -> Any:
    """The name to show for a code: the box's own, except the codes in FAULT_NAMES."""
    return FAULT_NAMES.get(code, name) if isinstance(code, int) else name


def tidy_fault_names(status: dict[str, Any]) -> dict[str, Any]:
    """Put Hearth's wording on every fault name in a status document, in place. Safe to run twice."""
    for code_key, name_key in (
        ("fault", "fault_name"),
        ("last_fault_code", "last_fault_name"),
        ("ext_fault_code", "ext_fault_name"),
    ):
        if name_key in status:
            status[name_key] = fault_name(status.get(code_key), status[name_key])
    held = status.get("fault_held")
    if isinstance(held, dict) and "name" in held:
        held["name"] = fault_name(held.get("code"), held["name"])
    info = status.get("heater_info")
    if isinstance(info, dict):
        report = info.get("report")
        lists = [info.get("faults_seen"), report.get("faults") if isinstance(report, dict) else None]
        for faults in lists:
            if not isinstance(faults, list):
                continue
            for fault in faults:
                if isinstance(fault, dict) and "name" in fault:
                    fault["name"] = fault_name(fault.get("code"), fault["name"])
    return status
