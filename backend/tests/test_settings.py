import json

import pytest

from app.models.allocation import SchedulerSettings
from app.services.allocation_service import allocate_assessments
from app.services.day_assignment import DayTask, solve_day
from app.services.settings import parse_settings
from app.utils.errors import AppError
from app.models.allocation import GlfAssessmentNeed, RosterData, RosterEntry


def make_need(name: str, assessment: str, cell: str) -> GlfAssessmentNeed:
    return GlfAssessmentNeed(
        assessee_name=name,
        assessment_type=assessment,
        original_glf_cell_reference=cell,
        needs_allocation=True,
    )


def roster_for(entries, assessors_by_date) -> RosterData:
    by_name = {}
    for entry in entries:
        by_name.setdefault(entry.assessee_name.casefold(), []).append(entry)
    return RosterData(assessors_by_date, by_name)


def _allocated(records) -> int:
    return sum(1 for record in records if record.status == "Allocated")


def _ward_roster(count: int):
    entries = [RosterEntry(f"P{i}", "15/04/26", "Ward") for i in range(1, count + 1)]
    return roster_for(entries, {"15/04/26": ["Assessor A"]})


def test_parse_settings_defaults_when_missing() -> None:
    assert parse_settings(None) == SchedulerSettings()
    assert parse_settings("") == SchedulerSettings()


def test_parse_settings_reads_values() -> None:
    settings = parse_settings(
        json.dumps(
            {
                "fullDayLimit": 6,
                "halfDayLimit": 3,
                "minicexLimit": 1,
                "halfDayNoMixing": False,
                "avoidPastAssessors": False,
                "minimizeAssessors": False,
                "enabledAssessmentTypes": ["MiniCeX"],
            }
        )
    )
    assert (settings.full_day_limit, settings.half_day_limit, settings.minicex_limit) == (6, 3, 1)
    assert not settings.half_day_no_mixing
    assert not settings.avoid_past_assessors
    assert not settings.minimize_assessors
    assert settings.enabled_assessment_types == frozenset({"MiniCeX"})


@pytest.mark.parametrize(
    "raw",
    [
        "not json",
        "[]",
        '{"fullDayLimit": 0}',
        '{"fullDayLimit": 99}',
        '{"fullDayLimit": "4"}',
        '{"fullDayLimit": true}',
        '{"halfDayNoMixing": "yes"}',
        '{"enabledAssessmentTypes": []}',
        '{"enabledAssessmentTypes": ["Bogus"]}',
    ],
)
def test_parse_settings_rejects_invalid_values(raw: str) -> None:
    with pytest.raises(AppError):
        parse_settings(raw)


def test_full_day_limit_setting_changes_capacity() -> None:
    needs = [make_need(f"P{i}", "Rx Check", f"G{i}") for i in range(1, 7)]
    records = allocate_assessments(needs, _ward_roster(6), SchedulerSettings(full_day_limit=5))
    assert _allocated(records) == 5


def test_minicex_limit_setting_changes_capacity() -> None:
    needs = [make_need(f"P{i}", "MiniCeX", f"J{i}") for i in range(1, 7)]
    records = allocate_assessments(needs, _ward_roster(6), SchedulerSettings(minicex_limit=3))
    assert _allocated(records) == 3


def test_half_day_limit_setting_changes_capacity() -> None:
    tasks = [DayTask(i, "Rx Check", ("Assessor A",)) for i in range(1, 5)]
    result = solve_day(tasks, lambda _n: "Half day GLF", settings=SchedulerSettings(half_day_limit=3))
    assert len(result) == 3


def test_half_day_mixing_allowed_when_no_mixing_rule_is_off() -> None:
    tasks = [DayTask(1, "Rx Check", ("Assessor A",)), DayTask(2, "Med Recon", ("Assessor A",))]
    half_day = lambda _n: "Half day GLF"  # noqa: E731
    assert len(solve_day(tasks, half_day)) == 1
    assert len(solve_day(tasks, half_day, settings=SchedulerSettings(half_day_no_mixing=False))) == 2


def test_avoid_past_assessors_can_be_turned_off() -> None:
    tasks = [DayTask(1, "Rx Check", ("Assessor A", "Assessor B"), repeat_assessors=frozenset({"Assessor A"}))]
    assert solve_day(tasks, lambda _n: "Full day GLF") == {1: "Assessor B"}
    # Without the rule, ties fall back to alphabetical order.
    assert solve_day(
        tasks, lambda _n: "Full day GLF", settings=SchedulerSettings(avoid_past_assessors=False)
    ) == {1: "Assessor A"}


def test_minimize_assessors_can_be_turned_off() -> None:
    tasks = [
        DayTask(1, "Rx Check", ("Assessor A", "Assessor B")),
        DayTask(2, "Rx Check", ("Assessor A", "Assessor B")),
    ]
    assert len(set(solve_day(tasks, lambda _n: "Full day GLF").values())) == 1


def test_disabled_assessment_types_are_skipped_not_allocated() -> None:
    entries = [RosterEntry("P1", "15/04/26", "Ward")]
    roster = roster_for(entries, {"15/04/26": ["Assessor A"]})
    needs = [make_need("P1", "MiniCeX", "J1"), make_need("P1", "Med Recon", "I1")]
    records = allocate_assessments(needs, roster, SchedulerSettings(enabled_assessment_types=frozenset({"MiniCeX"})))
    assert records[0].status == "Allocated"
    assert records[1].status == "Skipped - Not Applicable"
    assert "settings" in records[1].reason


def _unused_roster(names):
    entries = [RosterEntry(f"P{i}", "15/04/26", "Ward") for i in range(1, 3)]
    return roster_for(entries, {"15/04/26": names})


def test_reason_names_rostered_assessors_who_were_not_allocated() -> None:
    needs = [make_need("P1", "MiniCeX", "B2")]
    roster = _unused_roster(["Ann Lee", "Bob Tan", "Cy Ng"])
    records = allocate_assessments(needs, roster)
    assert records[0].status == "Allocated"
    unused = [n for n in ["Ann Lee", "Bob Tan", "Cy Ng"] if n != records[0].assigned_assessor]
    for name in unused:
        assert name in records[0].reason
    assert records[0].assigned_assessor not in records[0].reason
    assert "grouped onto fewer assessors" in records[0].reason


def test_reason_omits_grouping_note_when_minimizing_is_off() -> None:
    needs = [make_need("P1", "MiniCeX", "B2")]
    roster = _unused_roster(["Ann Lee", "Bob Tan"])
    records = allocate_assessments(needs, roster, SchedulerSettings(minimize_assessors=False))
    assert "were not allocated" in records[0].reason
    assert "grouped" not in records[0].reason


def test_reason_has_no_note_when_every_assessor_was_used() -> None:
    needs = [make_need("P1", "MiniCeX", "B2")]
    records = allocate_assessments(needs, _unused_roster(["Ann Lee"]))
    assert "not allocated" not in records[0].reason
    assert "Only GLF assessor rostered on this date." in records[0].reason


def test_reason_ignores_glf_assessees_as_unused_assessors() -> None:
    needs = [make_need("P1", "MiniCeX", "B2"), make_need("P2", "Rx Check", "C3")]
    records = allocate_assessments(needs, _unused_roster(["Ann Lee", "P2"]))
    assert "P2" not in records[0].reason
