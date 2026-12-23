"""Hearth's own wording for code 14, on every fault name in a status document."""

from custom_components.tillerwell.faults import fault_name, tidy_fault_names

NEW = "Water pump not circulating"


def test_fault_name() -> None:
    assert fault_name(14, "Faulty water pump") == NEW
    assert fault_name(14, None) == NEW
    assert fault_name(78, "Flame break during running") == "Flame break during running"
    assert fault_name(None, "No faults") == "No faults"


def test_tidy_fault_names_everywhere_and_twice() -> None:
    status = {
        "fault": 14,
        "fault_name": "Faulty water pump",
        "last_fault_code": 14,
        "last_fault_name": "Faulty water pump",
        "ext_fault_code": 0,
        "ext_fault_name": "No faults",
        "fault_held": {"code": 14, "name": "Faulty water pump", "count": 4},
        "heater_info": {
            "faults_seen": [{"code": 14, "name": "Faulty water pump"}],
            "report": {
                "faults": [
                    {"code": 14, "name": "Faulty water pump", "repeats": 4},
                    {"code": 78, "name": "Flame break during running", "repeats": 1},
                ]
            },
        },
    }
    once = tidy_fault_names(status)
    assert once["fault_name"] == NEW
    assert once["last_fault_name"] == NEW
    assert once["ext_fault_name"] == "No faults"
    assert once["fault_held"]["name"] == NEW
    assert once["heater_info"]["faults_seen"][0]["name"] == NEW
    assert [f["name"] for f in once["heater_info"]["report"]["faults"]] == [NEW, "Flame break during running"]
    assert tidy_fault_names(dict(once)) == once


def test_tidy_fault_names_leaves_other_documents_alone() -> None:
    assert tidy_fault_names({}) == {}
    assert tidy_fault_names({"fault": 0, "fault_name": None, "fault_held": None, "heater_info": {"report": None}}) == {
        "fault": 0,
        "fault_name": None,
        "fault_held": None,
        "heater_info": {"report": None},
    }
