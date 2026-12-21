"""T-MY-01 - `scripts/dated_promises.py` reads the clock ahead of the door.

Since D-89 the live `gates.yml` holds no promise and declares `# ADVISORY-NONE:`, so the reading
of the live file is "no dated promise", stated by the file - and a file that states nothing at all
is still not_measured.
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


def _wf(tmp_path, stamp: str | None, *, none_marker: bool = False) -> str:
    body = "      - name: mypy\n"
    if none_marker:
        body += "        # ADVISORY-NONE: D-89 - no step of this workflow is advisory\n"
    body += "        run: |\n"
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


def test_no_sentinel_with_the_advisory_none_marker_is_a_stated_absence(tmp_path, capsys):
    rc = dp.main(["--file", _wf(tmp_path, None, none_marker=True), "--today", TODAY])
    out = capsys.readouterr().out
    assert rc == 0 and "no dated promise (declared ADVISORY-NONE)" in out


def test_the_marker_does_not_hide_a_promise_that_is_still_there(tmp_path, capsys):
    rc = dp.main(["--file", _wf(tmp_path, "2026-10-15", none_marker=True), "--today", TODAY])
    assert rc == 1 and "stage=EXPIRED" in capsys.readouterr().out


def test_an_unreadable_file_is_exit_2(tmp_path, capsys):
    assert dp.main(["--file", str(tmp_path / "absent.yml"), "--today", TODAY]) == 2
    assert "not_measured" in capsys.readouterr().out


def test_the_live_workflow_declares_that_it_holds_no_promise(capsys):
    live = ROOT / ".github" / "workflows" / "gates.yml"
    assert dp.promises(live.read_text(encoding="utf-8")) == []
    assert dp.main(["--file", str(live), "--today", TODAY]) == 0
    assert "declared ADVISORY-NONE" in capsys.readouterr().out
