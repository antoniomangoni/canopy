"""B12: scripts/demo.sh runs the demo steps in order (docs/specs/B12-demo-script.md).

The script is run for real with bash, but `supabase` and `uv` on its PATH are
stubs that append "<cwd>|<args>" to a log, so no database is touched.
"""

import os
import shutil
import subprocess
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "demo.sh"

pytestmark = pytest.mark.skipif(shutil.which("bash") is None, reason="needs bash")

STUB = textwrap.dedent("""\
    #!/usr/bin/env bash
    printf '%s|%s\\n' "$PWD" "$*" >> "$DEMO_LOG"
    case " $* " in
      *" tamper --help "*) exit "${STUB_TAMPER_HELP:-0}" ;;
    esac
    if [ -n "${STUB_FAIL_ON:-}" ] && [[ " $* " == *" ${STUB_FAIL_ON} "* ]]; then exit 3; fi
    exit 0
    """)


@pytest.fixture
def env(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for name in ("supabase", "uv"):
        stub = bin_dir / name
        stub.write_text(STUB)
        stub.chmod(0o755)
    env_file = tmp_path / "demo.env"
    env_file.write_text("SUPABASE_URL=http://127.0.0.1:54321\nSUPABASE_SERVICE_KEY=svc\n")
    return {
        "PATH": f"{bin_dir}{os.pathsep}/usr/bin{os.pathsep}/bin",
        "HOME": str(tmp_path),
        "DEMO_LOG": str(tmp_path / "calls.log"),
        "CANOPY_ENV_FILE": str(env_file),
    }


def run(env, *args, **extra):
    result = subprocess.run(["bash", str(SCRIPT), *args], env={**env, **extra},
                            capture_output=True, text=True, timeout=30)
    log = Path(env["DEMO_LOG"])
    calls = log.read_text().splitlines() if log.exists() else []
    return result, [tuple(c.split("|", 1)) for c in calls]


def canopy_calls(calls):
    """The `canopy ...` part of each uv call, e.g. 'canopy link harbour-sim'."""
    return [a[a.index("canopy"):] for _, a in calls if "canopy" in a]


def test_default_run_calls_every_step_in_order(env):
    result, calls = run(env)
    assert result.returncode == 0, result.stdout + result.stderr
    ef = env["CANOPY_ENV_FILE"]
    assert calls == [
        (str(ROOT), "db reset"),
        (str(ROOT / "sim"), f"run --env-file {ef} harbour-sim"),
        (str(ROOT / "pipeline"), f"run --env-file {ef} canopy classify harbour-sim"),
        (str(ROOT / "pipeline"), f"run --env-file {ef} canopy link harbour-sim"),
        (str(ROOT / "pipeline"), f"run --env-file {ef} canopy flag harbour-sim"),
        (str(ROOT / "pipeline"), f"run --env-file {ef} canopy verify --business harbour-sim"),
    ]
    assert "==> Load the simulated week" in result.stdout
    assert "VITE_BUSINESS_ID=harbour-sim" in result.stdout


def test_no_reset_skips_the_reset(env):
    result, calls = run(env, "--no-reset")
    assert result.returncode == 0, result.stderr
    assert not any(a == "db reset" for _, a in calls)
    assert calls[0][1].endswith("harbour-sim")


def test_tamper_runs_last_when_asked(env):
    result, calls = run(env, "--tamper")
    assert result.returncode == 0, result.stderr
    assert canopy_calls(calls)[-2:] == ["canopy tamper --help", "canopy tamper harbour-sim --yes"]


def test_judge_adds_judged_links_after_the_derived_ones(env):
    result, calls = run(env, "--judge")
    assert result.returncode == 0, result.stderr
    assert canopy_calls(calls) == ["canopy classify harbour-sim", "canopy link harbour-sim",
                                   "canopy link harbour-sim --judge", "canopy flag harbour-sim",
                                   "canopy verify --business harbour-sim"]
    assert "==> Propose judged links with Claude" in result.stdout


def test_judge_is_off_by_default(env):
    _, calls = run(env)
    assert "canopy link harbour-sim --judge" not in canopy_calls(calls)


def test_tamper_is_skipped_when_the_command_does_not_exist(env):
    result, calls = run(env, "--tamper", STUB_TAMPER_HELP="2")
    assert result.returncode == 0, result.stderr
    assert "canopy tamper harbour-sim --yes" not in canopy_calls(calls)
    assert "skipped" in result.stdout and "B11" in result.stdout


def test_a_failing_step_stops_the_script_with_its_exit_code(env):
    result, calls = run(env, STUB_FAIL_ON="link")
    assert result.returncode == 3
    assert "Derive links failed (exit 3)" in result.stderr
    assert canopy_calls(calls) == ["canopy classify harbour-sim", "canopy link harbour-sim"]


@pytest.mark.parametrize("content, message", [
    (None, "env file"),
    ("SUPABASE_URL=http://127.0.0.1:54321\nSUPABASE_SERVICE_KEY=\n", "SUPABASE_SERVICE_KEY"),
    ("SUPABASE_SERVICE_KEY=svc\n", "SUPABASE_URL"),
    ("SUPABASE_URL=https://abcd.supabase.co\nSUPABASE_SERVICE_KEY=svc\n", "local stack"),
])
def test_preflight_refuses_before_anything_runs(env, content, message):
    path = Path(env["CANOPY_ENV_FILE"])
    if content is None:
        path.unlink()
    else:
        path.write_text(content)
    result, calls = run(env)
    assert result.returncode == 2
    assert message in result.stderr
    assert calls == []


def test_unknown_option_exits_2(env):
    result, calls = run(env, "--nope")
    assert result.returncode == 2
    assert calls == []


def test_help_prints_usage(env):
    result, calls = run(env, "--help")
    assert result.returncode == 0
    assert "Usage: scripts/demo.sh" in result.stdout
    assert calls == []
