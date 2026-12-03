"""Acceptance tests for C-102: fig spec packet."""

from __future__ import annotations

import json

from conftest import edit

CONTRACTS = "modules/orders/contracts.md"
LIFECYCLES = "modules/orders/lifecycles.md"


def ids(packet):
    return [i["id"] for i in packet["items"]]


def test_e120_packet_of_a_contract(run_fig, make_spec):
    """E-120: the packet of a contract."""
    make_spec()
    r = run_fig("spec", "packet", "C-2", "--json")
    assert r.returncode == 0
    p = json.loads(r.stdout)
    assert p["item"] == "C-2"
    assert ids(p) == ["C-2", "J-2", "G-1", "EN-1", "L-1", "C-1", "E-3"]
    assert p["words"] == sum(i["words"] for i in p["items"])


def test_e121_packet_stops_at_other_buildable_item(run_fig, make_spec):
    """E-121: a packet does not follow the links of another buildable item."""
    make_spec()
    r = run_fig("spec", "packet", "S-1", "--json")
    p = json.loads(r.stdout)
    assert ids(p) == ["S-1", "J-1", "J-2", "C-1", "E-4"]
    assert "EN-1" not in ids(p)


def test_e122_packet_as_text(run_fig, make_spec):
    """E-122: the packet as text."""
    make_spec()
    words = json.loads(run_fig("spec", "packet", "C-2", "--json").stdout)["words"]
    r = run_fig("spec", "packet", "C-2")
    assert r.returncode == 0
    assert r.stdout.splitlines()[0] == f"# Packet C-2 ({words} words)"
    pos = 0
    for heading in ("## C-2  ", "## J-2  ", "## G-1  ", "## EN-1  ", "## L-1  ", "## C-1  ", "## E-3  "):
        found = r.stdout.find("\n" + heading, pos)
        assert found >= 0, heading
        pos = found + 1


def test_e123_hashes_follow_wording(run_fig, make_spec, sample_files):
    """E-123: hashes follow wording, not whitespace or position."""
    make_spec(name="orig")
    copy = dict(sample_files)
    edit(copy, CONTRACTS, "returns the payment.\n", "returns the payment.   \n")
    edit(copy, CONTRACTS, "## C-1  Place an order",
         "## G-2  Basket\nA set of lines.\n\n## C-1  Place an order")
    make_spec(copy, name="copy")
    h1 = json.loads(run_fig("spec", "packet", "C-2", "--spec", "orig", "--json").stdout)["hash"]
    r2 = run_fig("spec", "packet", "C-2", "--spec", "copy", "--json")
    assert r2.returncode == 0, r2.stdout + r2.stderr
    h2 = json.loads(r2.stdout)["hash"]
    assert h1 == h2
    edit(copy, LIFECYCLES, "the fee is fixed", "the fee is set")
    make_spec(copy, name="copy")
    h3 = json.loads(run_fig("spec", "packet", "C-2", "--spec", "copy", "--json").stdout)["hash"]
    assert h3 != h2
    assert h3 != h1


def test_e124_packet_cannot_exist(run_fig, make_spec):
    """E-124: unknown item and not buildable."""
    make_spec()
    r = run_fig("spec", "packet", "C-99")
    assert r.returncode == 2
    assert "error: UNKNOWN_ITEM" in r.stderr
    r = run_fig("spec", "packet", "EN-1")
    assert r.returncode == 2
    assert "error: NOT_BUILDABLE" in r.stderr


def test_e125_no_packet_from_spec_with_findings(run_fig, make_spec, sample_files):
    """E-125: no packet from a spec with findings."""
    edit(sample_files, CONTRACTS, "Uses: EN-1, L-1, R-1, I-1", "Uses: EN-1, L-1, R-1, I-1, EN-9")
    make_spec(sample_files)
    r = run_fig("spec", "packet", "C-2", "--json")
    lint = run_fig("spec", "lint", "--json")
    assert r.returncode == 1
    out = json.loads(r.stdout)
    assert out["ok"] is False
    assert out == json.loads(lint.stdout)


def test_c102_usage_error(run_fig):
    """C-102: any usage error of C-101 exits 2."""
    r = run_fig("spec", "packet", "C-1", "--spec", "nowhere")
    assert r.returncode == 2
    assert r.stdout == ""
