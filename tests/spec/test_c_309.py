"""C-309: fig skill install."""
import hashlib
import json
import shutil
import subprocess
import sys

from conftest import clean_env

HOOK_COMMAND = 'python3 "$CLAUDE_PROJECT_DIR/.claude/skills/fig/scripts/fig.pyz" whoami --hook'
FILES = [
    ".agents/skills/fig/SKILL.md",
    ".agents/skills/fig/scripts/fig.pyz",
    ".claude/skills/fig/SKILL.md",
    ".claude/skills/fig/scripts/fig.pyz",
    ".claude/settings.json",
]


def _cfg(tmp_path):
    return str(tmp_path / "no-such-settings.env")


def _install(run_fig, tmp_path, project, **kw):
    return run_fig("skill", "install", "--dir", project,
                   env={"FIG_CONFIG": _cfg(tmp_path)}, **kw)


def _hook_commands(settings):
    out = []
    for entry in settings["hooks"]["SessionStart"]:
        for hook in entry.get("hooks", []):
            out.append(hook.get("command", ""))
    return out


def _digests(project):
    return {f: hashlib.sha256((project / f).read_bytes()).hexdigest() for f in FILES}


def test_e390_setting_a_project_up(run_fig, tmp_path):
    """E-390: wrote lines, identical SKILL.md with front matter, named commands, hook entry."""
    project = tmp_path / "proj"
    project.mkdir()
    r = _install(run_fig, tmp_path, project)
    assert r.returncode == 0, r.stderr
    lines = r.stdout.splitlines()
    for f in FILES:
        assert any(line.startswith("wrote") and line.split()[-1] == f for line in lines), (f, r.stdout)
    a = (project / ".agents/skills/fig/SKILL.md").read_bytes()
    b = (project / ".claude/skills/fig/SKILL.md").read_bytes()
    assert a == b
    text = a.decode("utf-8")
    front = text.splitlines()
    assert front[0] == "---"
    assert front[1] == "name: fig"
    assert front[2].startswith("description:") and front[2][len("description:"):].strip()
    assert front[3] == "---"
    for word in ["whoami", "init", "claim", "submit", "ask", "--dispute", "show", "status"]:
        assert word in text, word
    settings = json.loads((project / ".claude/settings.json").read_text(encoding="utf-8"))
    entries = settings["hooks"]["SessionStart"]
    assert len(entries) == 1
    assert entries[0]["matcher"] == "startup|resume|compact"
    assert len(entries[0]["hooks"]) == 1
    assert entries[0]["hooks"][0]["type"] == "command"
    assert entries[0]["hooks"][0]["command"] == HOOK_COMMAND


def test_e391_the_bundled_command_needs_nothing_installed(live_board, run_fig, make_spec, tmp_path):
    """E-391: the copied fig.pyz claims, lints and refuses `board serve` with isolated Python."""
    live = live_board()
    assert live.publish().status_code == 200
    project = tmp_path / "proj"
    project.mkdir()
    assert _install(run_fig, tmp_path, project).returncode == 0
    copy = tmp_path / "elsewhere" / "fig"
    shutil.copytree(project / ".agents" / "skills" / "fig", copy)
    spec_dir = make_spec()
    env = clean_env({**live.env("worker", "ann"), "FIG_CONFIG": _cfg(tmp_path)})
    env.pop("PYTHONPATH", None)
    pyz = str(copy / "scripts" / "fig.pyz")

    def run(*args):
        return subprocess.run([sys.executable, "-I", "-S", pyz, *args], capture_output=True,
                              text=True, env=env, cwd=str(tmp_path), timeout=120)

    r = run("claim")
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines()[0] == "# C-1.test (test) attempt 1 of 3, state claimed"
    r = run("spec", "lint", "--spec", str(spec_dir))
    assert r.returncode == 0, r.stderr
    assert "ok: 16 items" in r.stdout.splitlines()
    r = run("board", "serve")
    assert r.returncode == 2
    assert "full installation" in r.stderr


def test_e392_existing_settings_are_kept_and_a_second_run_changes_nothing(run_fig, tmp_path):
    """E-392: permissions and the echo hook survive; one fig hook; second run says unchanged."""
    project = tmp_path / "proj"
    (project / ".claude").mkdir(parents=True)
    original = {
        "permissions": {"allow": ["Bash(ls:*)"]},
        "hooks": {"SessionStart": [
            {"matcher": "startup", "hooks": [{"type": "command", "command": "echo hi"}]}]},
    }
    (project / ".claude/settings.json").write_text(json.dumps(original), encoding="utf-8")
    r1 = _install(run_fig, tmp_path, project)
    assert r1.returncode == 0, r1.stderr
    before = _digests(project)
    settings = json.loads((project / ".claude/settings.json").read_text(encoding="utf-8"))
    assert settings["permissions"] == original["permissions"]
    commands = _hook_commands(settings)
    assert "echo hi" in commands
    assert len([c for c in commands if c == HOOK_COMMAND]) == 1
    r2 = _install(run_fig, tmp_path, project)
    assert r2.returncode == 0, r2.stderr
    lines = r2.stdout.splitlines()
    for f in FILES:
        assert any(line.startswith("unchanged") and line.split()[-1] == f for line in lines), (f, r2.stdout)
    assert not any(line.startswith("wrote") for line in lines)
    assert _digests(project) == before
    settings = json.loads((project / ".claude/settings.json").read_text(encoding="utf-8"))
    assert len([c for c in _hook_commands(settings) if c == HOOK_COMMAND]) == 1


def test_e393_a_settings_file_that_is_not_json_stops_the_command(run_fig, tmp_path):
    """E-393: exit 2, names the file, writes no .agents folder."""
    project = tmp_path / "proj"
    (project / ".claude").mkdir(parents=True)
    (project / ".claude/settings.json").write_text("{oops", encoding="utf-8")
    r = _install(run_fig, tmp_path, project)
    assert r.returncode == 2
    assert ".claude/settings.json" in r.stderr
    assert not (project / ".agents").exists()


def test_e394_the_hook_reminds_a_worker_session(live_board, run_fig, tmp_path):
    """E-394: the installed hook command prints the reminder for ann and nothing without config."""
    live = live_board()
    assert live.publish().status_code == 200
    assert live.claim("ann", "C-1.test").status_code == 200
    project = tmp_path / "proj"
    project.mkdir()
    assert _install(run_fig, tmp_path, project).returncode == 0
    settings = json.loads((project / ".claude/settings.json").read_text(encoding="utf-8"))
    cmd = [c for c in _hook_commands(settings) if c == HOOK_COMMAND][0]

    def run(env):
        return subprocess.run(cmd, shell=True, capture_output=True, text=True, env=env,
                              cwd=str(tmp_path), timeout=120)

    r = run(clean_env({**live.env("worker", "ann"), "FIG_CONFIG": _cfg(tmp_path),
                       "CLAUDE_PROJECT_DIR": str(project)}))
    assert r.returncode == 0, r.stderr
    assert "C-1.test" in r.stdout
    assert f"worker ann (anthropic) at {live.url}" in r.stdout.splitlines()
    r = run(clean_env({"FIG_CONFIG": _cfg(tmp_path), "CLAUDE_PROJECT_DIR": str(project)}))
    assert r.returncode == 0, r.stderr
    assert r.stdout == ""


def test_c309_skill_tells_a_session_when_to_wait_and_when_to_stop(run_fig, tmp_path):
    """C-309 / EN-303: the skill text tells a session to claim again with --wait 600 on a
    `nothing to claim yet:` line and to stop at once only on `nothing to claim` (as in E-390's install)."""
    project = tmp_path / "proj"
    project.mkdir()
    r = _install(run_fig, tmp_path, project)
    assert r.returncode == 0, r.stderr
    text = (project / ".claude/skills/fig/SKILL.md").read_text(encoding="utf-8")
    assert "nothing to claim yet:" in text
    assert "--wait 600" in text
    without_yet = text.replace("nothing to claim yet:", "")
    assert "nothing to claim" in without_yet
    assert "python3 <this folder>/scripts/fig.pyz" in text


def test_e794_the_skill_tells_an_overseer_session_what_to_do(run_fig, tmp_path):
    """E-794: the skill text names the overseer's commands."""
    project = tmp_path / "proj"
    project.mkdir()
    r = _install(run_fig, tmp_path, project)
    assert r.returncode == 0, r.stderr
    for path in (".claude/skills/fig/SKILL.md", ".agents/skills/fig/SKILL.md"):
        text = (project / path).read_text(encoding="utf-8")
        for words in ("inbox --wait 1800", "draft", "answer", "spec lint", "sync"):
            assert words in text, (path, words)
