"""T-MY-01 - `scripts/dated_promises.py` reads the clock ahead of the door.

The live file is asserted to yield a promise or to state that it has none (`ADVISORY-STEPS: none`),
exactly one of the two, and never to be OK by the clock: asserting exit 0 on the live `gates.yml`
while it holds a promise would be a second clock beside the one the promise is armed with.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

from src.liveness.obligations import RENEWAL_MARGIN

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("dated_promises", ROOT / "scripts" / "dated_promises.py")
dp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dp)

TODAY = "2026-10-19"


def _wf(tmp_path, stamp: str | None) -> str:
    body = "      - name: mypy\n        run: |\n"
    if stamp:
        body += f"          # ADVISORY-UNTIL: {stamp} - see README\n"
    body += "          mypy src\n"
    f = tmp_path / "gates.yml"
    f.write_text("jobs:\n  lint:\n    steps:\n" + body, encoding="utf-8")
    return str(f)


def _run(tmp_path, stamp, capsys, today=TODAY):
    rc = dp.main(["--file", _wf(tmp_path, stamp), "--today", today])
    return rc, capsys.readouterr().out


def test_a_far_date_is_ok(tmp_path, capsys):
    rc, out = _run(tmp_path, "2026-12-14", capsys)
    assert rc == 0 and "mypy: until 2026-12-14, 56 days left, stage=OK" in out


def test_five_days_out_is_warn_and_prints_the_remedy(tmp_path, capsys):
    assert 5 <= RENEWAL_MARGIN.days
    rc, out = _run(tmp_path, "2026-10-24", capsys)
    assert rc == 1 and "stage=WARN" in out and "ratify a new date in DECISIONS.md" in out


def test_one_day_out_is_last_day(tmp_path, capsys):
    rc, out = _run(tmp_path, "2026-10-20", capsys)
    assert rc == 1 and "stage=LAST_DAY" in out


def test_a_past_date_is_expired_and_says_how_long_ago(tmp_path, capsys):
    rc, out = _run(tmp_path, "2026-10-15", capsys)
    assert rc == 1 and "stage=EXPIRED" in out and "4 days ago" in out


def test_no_sentinel_is_not_measured_not_nothing_due(tmp_path, capsys):
    rc, out = _run(tmp_path, None, capsys)
    assert rc == 2 and "not_measured" in out


def test_an_unreadable_file_is_exit_2(tmp_path, capsys):
    assert dp.main(["--file", str(tmp_path / "absent.yml"), "--today", TODAY]) == 2
    assert "not_measured" in capsys.readouterr().out


def test_the_declared_zero_alone_is_exit_0(tmp_path, capsys):
    f = tmp_path / "gates.yml"
    f.write_text("jobs:\n  lint:\n    steps:\n      # ADVISORY-STEPS: none - (D-93)\n"
                 "      - name: mypy\n        run: |\n          mypy src\n", encoding="utf-8")
    assert dp.main(["--file", str(f), "--today", TODAY]) == 0
    assert "no advisory step is declared" in capsys.readouterr().out


def test_the_declared_zero_beside_a_sentinel_is_not_measured(tmp_path, capsys):
    path = _wf(tmp_path, "2026-12-14")
    with open(path, "a", encoding="utf-8") as fh:
        fh.write("      # ADVISORY-STEPS: none\n")
    assert dp.main(["--file", path, "--today", TODAY]) == 2
    out = capsys.readouterr().out
    assert "not_measured" in out and dp.SENTINEL in out and dp.NONE_LINE in out


def test_the_live_workflow_yields_a_promise_or_states_that_it_has_none():
    text = (ROOT / ".github" / "workflows" / "gates.yml").read_text(encoding="utf-8")
    assert bool(dp.promises(text)) != (dp._NONE.search(text) is not None)
