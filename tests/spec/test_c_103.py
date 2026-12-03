"""Acceptance tests for C-103: fig spec targets."""

from __future__ import annotations

import json

from conftest import edit

CONTRACTS = "modules/orders/contracts.md"


def test_e130_targets_of_shop_spec(run_fig, make_spec):
    """E-130: the targets of the shop spec."""
    make_spec()
    r = run_fig("spec", "targets", "--json")
    assert r.returncode == 0
    out = json.loads(r.stdout)
    targets = out["targets"]
    assert [t["id"] for t in targets] == [
        "C-1.test", "C-1.build", "C-2.test", "C-2.build", "S-1.test", "S-1.build"]
    deps = {t["id"]: t["deps"] for t in targets}
    assert deps["C-1.build"] == ["C-1.test"]
    assert deps["C-2.build"] == ["C-2.test", "C-1.build"]
    assert deps["S-1.build"] == ["S-1.test", "C-1.build"]
    for t in targets:
        if t["kind"] == "test":
            assert t["deps"] == []
        assert t["module"] == "orders"
    assert out["skipped"] == ["C-3"]


def test_e131_input_hash_is_packet_hash(run_fig, make_spec):
    """E-131: both targets of an item carry the item's packet hash."""
    make_spec()
    targets = json.loads(run_fig("spec", "targets", "--json").stdout)["targets"]
    packet = json.loads(run_fig("spec", "packet", "C-2", "--json").stdout)
    by_id = {t["id"]: t for t in targets}
    assert by_id["C-2.test"]["input_hash"] == packet["hash"]
    assert by_id["C-2.build"]["input_hash"] == packet["hash"]


def test_e132_plain_target_listing(run_fig, make_spec):
    """E-132: the plain target listing."""
    make_spec()
    r = run_fig("spec", "targets")
    assert r.returncode == 0
    lines = r.stdout.splitlines()
    assert len(lines) == 6
    assert "C-2.build orders deps=C-2.test,C-1.build" in lines
    assert "C-1.test orders deps=-" in lines


def test_e133_no_targets_from_spec_with_findings(run_fig, make_spec, sample_files):
    """E-133: no targets from a spec with findings."""
    edit(sample_files, CONTRACTS, "Serves: J-2\nUses: C-1, L-1\n", "Uses: C-1, L-1\n")
    make_spec(sample_files)
    r = run_fig("spec", "targets", "--json")
    assert r.returncode == 1
    out = json.loads(r.stdout)
    assert out["ok"] is False
    assert any(f["code"] == "NO_JOURNEY" for f in out["findings"])


def test_c103_usage_error(run_fig):
    """C-103: usage errors of C-101 exit 2."""
    r = run_fig("spec", "targets", "--spec", "nowhere")
    assert r.returncode == 2
    assert r.stdout == ""
