"""Acceptance tests for C-101: fig spec lint."""

from __future__ import annotations

import json

from conftest import edit

CONTRACTS = "modules/orders/contracts.md"
LIFECYCLES = "modules/orders/lifecycles.md"
RULES = "modules/orders/rules.md"
EXAMPLES = "modules/orders/examples.md"
DATA = "modules/orders/data.md"
JOURNEYS = "journeys.md"


def heading_line(files, path, item_id):
    for number, line in enumerate(files[path].split("\n"), start=1):
        if line.startswith(f"## {item_id} "):
            return number
    raise AssertionError(f"{item_id} not in {path}")


def lint_json(run_fig, *extra):
    r = run_fig("spec", "lint", "--json", *extra)
    return r, json.loads(r.stdout)


def by(findings, code, item=None):
    return [f for f in findings if f["code"] == code and (item is None or f["item"] == item)]


def test_e101_clean_spec_passes(run_fig, make_spec):
    """E-101: a clean spec passes."""
    make_spec()
    r, out = lint_json(run_fig)
    assert out["ok"] is True
    assert out["items"] == 16
    assert out["findings"] == []
    assert r.returncode == 0


def test_e102_dangling_link_reported(run_fig, make_spec, sample_files):
    """E-102: a link to a missing item is reported."""
    edit(sample_files, CONTRACTS, "Uses: EN-1, L-1, R-1, I-1", "Uses: EN-1, L-1, R-1, I-1, EN-9")
    make_spec(sample_files)
    r, out = lint_json(run_fig)
    found = by(out["findings"], "DANGLING_LINK", "C-1")
    assert len(found) == 1
    assert found[0]["file"] == CONTRACTS
    assert found[0]["line"] == heading_line(sample_files, CONTRACTS, "C-1")
    assert r.returncode == 1


def test_e103_plain_output(run_fig, make_spec, sample_files):
    """E-103: plain output has one line per finding and a count."""
    edit(sample_files, CONTRACTS, "Uses: EN-1, L-1, R-1, I-1", "Uses: EN-1, L-1, R-1, I-1, EN-9")
    make_spec(sample_files)
    r = run_fig("spec", "lint")
    lines = r.stdout.splitlines()
    assert lines[0].startswith("modules/orders/contracts.md:")
    assert " DANGLING_LINK C-1 " in lines[0]
    assert lines[-1] == "findings: 1"


def test_c101_plain_output_clean(run_fig, make_spec):
    """C-101: plain output of a clean spec ends in `ok: <N> items`, exit 0."""
    make_spec()
    r = run_fig("spec", "lint")
    assert r.stdout.splitlines()[-1] == "ok: 16 items"
    assert r.returncode == 0


def test_e104_missing_spec_directory(run_fig):
    """E-104: a missing spec directory is a usage error."""
    r = run_fig("spec", "lint", "--spec", "nowhere")
    assert r.returncode == 2
    assert r.stdout == ""
    assert r.stderr.strip() != ""


def test_c101_usage_errors(run_fig, tmp_path, make_spec):
    """C-101: empty directory, missing --config file, bad arguments exit 2."""
    (tmp_path / "empty").mkdir()
    r = run_fig("spec", "lint", "--spec", "empty")
    assert r.returncode == 2 and r.stdout == "" and r.stderr.strip() != ""
    make_spec()
    r = run_fig("spec", "lint", "--config", "missing.toml")
    assert r.returncode == 2 and r.stdout == "" and r.stderr.strip() != ""
    r = run_fig("spec", "lint", "--bogus")
    assert r.returncode == 2 and r.stdout == "" and r.stderr.strip() != ""


def test_e105_structure_problems(run_fig, make_spec, sample_files):
    """E-105: BAD_HEADING, UNKNOWN_KIND and DUPLICATE_ID."""
    sample_files["zextra.md"] = (
        "# Extra\n\n## Overview\nSome text.\n\n## X-1  Thing\nSome text.\n\n"
        "## EN-1  Order again\nSome text.\n"
    )
    make_spec(sample_files)
    r, out = lint_json(run_fig)
    assert by(out["findings"], "BAD_HEADING", None)
    assert any(f["item"] is None for f in by(out["findings"], "BAD_HEADING"))
    assert any(f["item"] is None for f in by(out["findings"], "UNKNOWN_KIND"))
    assert by(out["findings"], "DUPLICATE_ID", "EN-1")


def test_e106_metadata_problems(run_fig, make_spec, sample_files):
    """E-106: BAD_META on J-2 and on C-1."""
    edit(sample_files, JOURNEYS, "Status: in\nActor: shopper\n\nThe shopper cancels",
         "Actor: shopper\n\nThe shopper cancels")
    edit(sample_files, CONTRACTS, "Serves: J-1\nUses: EN-1, L-1, R-1, I-1\n",
         "Serves: J-1\nUses: EN-1, L-1, R-1, I-1\nOwner: me\n")
    make_spec(sample_files)
    r, out = lint_json(run_fig)
    assert by(out["findings"], "BAD_META", "J-2")
    assert by(out["findings"], "BAD_META", "C-1")


def test_e107_unlinked_mention(run_fig, make_spec, sample_files):
    """E-107: a plain mention is reported, one in backticks is not."""
    edit(sample_files, CONTRACTS, "returns the payment.\n",
         "returns the payment. It also respects I-1 and `G-1` here.\n")
    make_spec(sample_files)
    r, out = lint_json(run_fig)
    found = by(out["findings"], "UNLINKED_MENTION", "C-2")
    assert len(found) == 1
    assert "I-1" in found[0]["message"]
    for f in out["findings"]:
        assert "G-1" not in f["message"]
        assert f["item"] != "G-1"


def test_e108_scope_problems(run_fig, make_spec, sample_files):
    """E-108: NO_JOURNEY, OUT_OF_SCOPE and UNCHECKED."""
    edit(sample_files, CONTRACTS, "Serves: J-2\nUses: C-1, L-1\n", "Uses: C-1, L-1\n")
    edit(sample_files, CONTRACTS, "Uses: EN-1, L-1, R-1, I-1", "Uses: EN-1, L-1, R-1, I-1, C-3")
    text = sample_files[EXAMPLES]
    assert "## E-4 " in text
    sample_files[EXAMPLES] = text[: text.index("## E-4 ")]
    make_spec(sample_files)
    r, out = lint_json(run_fig)
    assert by(out["findings"], "NO_JOURNEY", "C-2")
    assert by(out["findings"], "OUT_OF_SCOPE", "C-1")
    assert by(out["findings"], "UNCHECKED", "S-1")


def test_e109_empty_journey_and_orphan(run_fig, make_spec, sample_files):
    """E-109: EMPTY_JOURNEY on J-4 and ORPHAN on EN-2."""
    sample_files[JOURNEYS] += "\n## J-4  Shopper returns an item\nStatus: in\nActor: shopper\n\nThe shopper returns an item.\n"
    sample_files[DATA] += "\n## EN-2  Customer\nA person who shops.\n"
    make_spec(sample_files)
    r, out = lint_json(run_fig)
    assert by(out["findings"], "EMPTY_JOURNEY", "J-4")
    assert by(out["findings"], "ORPHAN", "EN-2")


def test_e110_dependency_circle(run_fig, make_spec, sample_files):
    """E-110: DEP_CYCLE on C-1 and C-2."""
    edit(sample_files, CONTRACTS, "Uses: EN-1, L-1, R-1, I-1", "Uses: EN-1, L-1, R-1, I-1, C-2")
    make_spec(sample_files)
    r, out = lint_json(run_fig)
    assert by(out["findings"], "DEP_CYCLE", "C-1")
    assert by(out["findings"], "DEP_CYCLE", "C-2")


def test_e111_lifecycle_incomplete(run_fig, make_spec, sample_files):
    """E-111: one LIFECYCLE_INCOMPLETE finding on L-1."""
    edit(sample_files, LIFECYCLES, "Otherwise: refuse INVALID_STATE\n", "")
    make_spec(sample_files)
    r, out = lint_json(run_fig)
    assert len(by(out["findings"], "LIFECYCLE_INCOMPLETE", "L-1")) == 1


def test_e112_lifecycle_states(run_fig, make_spec, sample_files):
    """E-112: unknown state, ambiguity and unreachable state."""
    last = "| placed | cancel | later than one hour after placing | refuse TOO_LATE | - |\n"
    edit(sample_files, LIFECYCLES, last,
         last + "| placed | ship | - | shipped | the order leaves |\n"
         "| draft | place | - | placed | again |\n")
    edit(sample_files, LIFECYCLES, "States: draft, placed, cancelled",
         "States: draft, placed, cancelled, archived")
    make_spec(sample_files)
    r, out = lint_json(run_fig)
    unknown = by(out["findings"], "LIFECYCLE_UNKNOWN_STATE", "L-1")
    assert any("shipped" in f["message"] for f in unknown)
    ambiguous = by(out["findings"], "LIFECYCLE_AMBIGUOUS", "L-1")
    assert any("draft" in f["message"] and "place" in f["message"] for f in ambiguous)
    unreachable = by(out["findings"], "LIFECYCLE_UNREACHABLE", "L-1")
    assert any("archived" in f["message"] for f in unreachable)


def test_e113_rule_gap_and_overlap(run_fig, make_spec, sample_files):
    """E-113: one RULE_GAP and one RULE_OVERLAP on R-1."""
    edit(sample_files, RULES, "| express | no | 15 |\n", "")
    edit(sample_files, RULES, "| express | yes | 10 |\n", "| express | yes | 10 |\n| standard | any | 9 |\n")
    make_spec(sample_files)
    r, out = lint_json(run_fig)
    assert len(by(out["findings"], "RULE_GAP", "R-1")) == 1
    assert len(by(out["findings"], "RULE_OVERLAP", "R-1")) == 1


def test_e114_table_form(run_fig, make_spec, sample_files):
    """E-114: TABLE_FORM on R-1 and L-1 and nothing else on them."""
    edit(sample_files, RULES, "| => Fee |", "| Fee |")
    edit(sample_files, LIFECYCLES, "| From | Event | Condition |", "| From | Trigger | Condition |")
    make_spec(sample_files)
    r, out = lint_json(run_fig)
    assert by(out["findings"], "TABLE_FORM", "R-1")
    assert by(out["findings"], "TABLE_FORM", "L-1")
    for item in ("R-1", "L-1"):
        others = [f for f in out["findings"] if f["item"] == item and f["code"] != "TABLE_FORM"]
        assert others == []


def test_e115_example_problems(run_fig, make_spec, sample_files):
    """E-115: EXAMPLE_FORM on E-1, EXAMPLE_TARGET on E-2 and E-3."""
    edit(sample_files, EXAMPLES, "Then the order is placed and its fee is 5\n", "")
    edit(sample_files, EXAMPLES, "## E-2  An express order from a member costs 10 to deliver\nChecks: C-1\n",
         "## E-2  An express order from a member costs 10 to deliver\nChecks: EN-1\n")
    edit(sample_files, EXAMPLES, "## E-3  Cancelling within the hour\nChecks: C-2\n",
         "## E-3  Cancelling within the hour\n")
    make_spec(sample_files)
    r, out = lint_json(run_fig)
    assert by(out["findings"], "EXAMPLE_FORM", "E-1")
    assert by(out["findings"], "EXAMPLE_TARGET", "E-2")
    assert by(out["findings"], "EXAMPLE_TARGET", "E-3")


def test_e116_size_limits_from_settings(run_fig, make_spec, tmp_path):
    """E-116: limits in fig.toml in the current directory."""
    make_spec()
    (tmp_path / "fig.toml").write_text(
        "[limits]\nitem_words = 5\nfile_lines = 3\npacket_words = 10\n", encoding="utf-8")
    r, out = lint_json(run_fig)
    codes = {f["code"] for f in out["findings"]}
    assert {"ITEM_TOO_LONG", "FILE_TOO_LONG", "PACKET_TOO_LARGE"} <= codes
    too_long = by(out["findings"], "FILE_TOO_LONG")
    assert too_long
    for f in too_long:
        assert f["item"] is None
        assert f["line"] == 1


def test_e117_code_fence_is_not_structure(run_fig, make_spec, sample_files):
    """E-117: text inside a code fence is not structure."""
    sample_files[DATA] = sample_files[DATA].rstrip("\n") + "\n\n```\n## Not a heading\nSee EN-77\n```\n"
    make_spec(sample_files)
    r, out = lint_json(run_fig)
    assert out["ok"] is True
