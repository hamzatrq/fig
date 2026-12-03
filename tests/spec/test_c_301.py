"""C-301: fig sync."""
import threading  # noqa: F401

from conftest import edit, free_port


def test_e310_publishing_a_spec_from_a_directory(live_board, run_fig, make_spec):
    """E-310: fig sync --revision r1 prints the summary and the board has revision r1."""
    live = live_board()
    make_spec()
    r = run_fig("sync", "--revision", "r1", env=live.env("author"))
    assert r.returncode == 0, r.stderr
    assert "synced r1: 16 items, 6 created, 0 changed, 0 removed, 0 unchanged" in r.stdout.splitlines()
    assert live.status()["revision"] == "r1"


def test_e311_a_refused_spec_prints_the_findings(live_board, run_fig, make_spec, sample_files):
    """E-311: SPEC_INVALID prints findings lines and `findings: 1`, exit 1."""
    live = live_board()
    files = dict(sample_files)
    edit(files, "modules/orders/contracts.md", "Uses: EN-1, L-1, R-1, I-1", "Uses: EN-1, L-1, R-1, I-1, EN-9")
    make_spec(files)
    r = run_fig("sync", "--revision", "r1", env=live.env("author"))
    assert r.returncode == 1
    lines = r.stdout.strip().splitlines()
    assert any(" DANGLING_LINK C-1 " in line for line in lines), r.stdout
    assert lines[-1] == "findings: 1"


def test_e312_the_revision_defaults_to_the_git_commit(live_board, run_fig, git_repo, sample_files):
    """E-312: without --revision the revision is the HEAD commit ID."""
    live = live_board()
    repo = git_repo()
    for rel, text in sample_files.items():
        repo.write(f"spec/{rel}", text)
    commit = repo.commit("spec")
    r = run_fig("sync", env=live.env("author"), cwd=repo.path)
    assert r.returncode == 0, r.stderr
    assert live.status()["revision"] == commit


def test_e313_configuration_and_connection_problems(live_board, run_fig, make_spec):
    """E-313: exit codes 2, 2, 1 with CONFIG, UNREACHABLE and FORBIDDEN on stderr."""
    live = live_board()
    make_spec()
    r1 = run_fig("sync", env={"FIG_TOKEN": "tok-author"})
    r2 = run_fig("sync", env={"FIG_TOKEN": "tok-author", "FIG_BOARD_URL": f"http://127.0.0.1:{free_port()}"})
    r3 = run_fig("sync", env=live.env("worker"))
    assert [r1.returncode, r2.returncode, r3.returncode] == [2, 2, 1]
    assert "error: CONFIG: FIG_BOARD_URL is not set" in r1.stderr.splitlines()
    assert any(line.startswith("error: UNREACHABLE:") for line in r2.stderr.splitlines()), r2.stderr
    assert any(line.startswith("error: FORBIDDEN:") for line in r3.stderr.splitlines()), r3.stderr
