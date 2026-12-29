"""UI/UX 2.0 contract tests: InteractionProfile + 294-item template mapping."""
from __future__ import annotations

import csv
from pathlib import Path

import pytest

from pdf_toolbox.application.interaction import (
    ALL_MAPPING_TEMPLATES,
    PROFILES,
    InteractionProfile,
    validate_profile,
)
from pdf_toolbox.tools import build_registry

ROOT = Path(__file__).resolve().parents[1]
TRACE_CSV = ROOT / "templates" / "TOOL_CATALOG_TRACEABILITY.csv"
MAP_CSV = ROOT / "templates" / "TOOL_INTERACTION_MAP.csv"


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def test_every_registered_tool_declares_an_interaction_profile():
    registry = build_registry()
    for tool in registry.list():
        assert tool.id in PROFILES, f"{tool.id}: missing explicit InteractionProfile"
        validate_profile(tool.interaction)
        assert tool.interaction.template in ALL_MAPPING_TEMPLATES


def test_invalid_profile_is_rejected():
    with pytest.raises(ValueError, match="interaction.template"):
        validate_profile(InteractionProfile(template="not_a_template"))
    with pytest.raises(ValueError, match="interaction.selection_mode"):
        validate_profile(InteractionProfile(selection_mode="magic"))


def test_interaction_map_covers_all_294_catalog_refs():
    trace = _read_csv(TRACE_CSV)
    mapping = _read_csv(MAP_CSV)
    assert len(trace) == 294
    assert len(mapping) == 294
    trace_refs = {row["catalog_ref"] for row in trace}
    map_refs = {row["catalog_ref"] for row in mapping}
    assert trace_refs == map_refs
    for row in mapping:
        assert row["template"] in ALL_MAPPING_TEMPLATES, (
            f"{row['catalog_ref']}: invalid template {row['template']!r}"
        )


def test_map_matches_runtime_profiles_for_registered_tools():
    mapping = {row["catalog_ref"]: row for row in _read_csv(MAP_CSV)}
    registry = build_registry()
    for tool in registry.list():
        assert tool.catalog_refs, f"{tool.id}: no catalog refs"
        for ref in tool.catalog_refs:
            row = mapping[ref]
            assert row["stable_tool_id"] == tool.id
            assert row["template"] == tool.interaction.template, (
                f"{ref}: map says {row['template']}, runtime says {tool.interaction.template}"
            )
            assert row["implemented"] == "yes"


def test_template_distribution_is_not_accidental():
    rows = _read_csv(MAP_CSV)
    counts: dict[str, int] = {}
    for row in rows:
        counts[row["template"]] = counts.get(row["template"], 0) + 1
    for template in ALL_MAPPING_TEMPLATES:
        assert counts.get(template, 0) > 0, f"{template}: no catalog refs mapped"
