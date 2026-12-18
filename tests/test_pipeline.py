"""CPU pipeline test: scores on a known contingency, the AUTO-block refresh, and time conventions."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "analysis"), str(ROOT / "pull")]
import metrics  # noqa: E402
import summary  # noqa: E402
from common import kst_hours  # noqa: E402


def test_scores_known_table():
    s = metrics.scores(np.array([30, 10, 20, 940]))
    assert abs(s["csi"] - 0.5) < 1e-9 and abs(s["pod"] - 0.75) < 1e-9
    assert abs(s["far"] - 0.4) < 1e-9 and abs(s["bias"] - 1.25) < 1e-9


def test_counts_by_day_and_bootstrap():
    obs = np.array([[5.0], [0.0], [12.0], [0.0]])
    fc = np.array([[6.0], [3.0], [0.0], [0.0]])
    c = metrics.counts_by_day(obs, fc, 1, np.array([0, 0, 1, 1]), 2, np.ones_like(obs, bool))
    assert c.sum(1).tolist() == [1, 1, 1, 1]
    lo, hi = metrics.boot_diff(c, c)
    assert lo == hi == 0


def test_kst_hours():
    h = kst_hours([2024])
    assert h[0] == pd.Timestamp("2024-06-01 01:00") and h[-1] == pd.Timestamp("2024-10-01 00:00")
    assert len(h) == 122 * 24


def test_refresh_docs(tmp_path, monkeypatch):
    doc = tmp_path / "results.md"
    doc.write_text("x\n<!-- AUTO:t -->\nold\n<!-- /AUTO:t -->\ny\n")
    monkeypatch.setattr(summary, "DOC", str(doc))
    assert summary.refresh_docs({"t": (["a", "b"], [[1, 2.5]])}) == ["t"]
    assert "| 1 | 2.5 |" in doc.read_text() and "old" not in doc.read_text()


def test_kma_qc_rule(tmp_path, monkeypatch):
    """awsh rows -> QC codes: ok, missing (-99), incomplete (QCM < 55), inconsistent, over bound."""
    import gzip
    import kma_gauges
    monkeypatch.setattr(kma_gauges, "KMA", tmp_path)
    monkeypatch.setattr(kma_gauges, "NPY", tmp_path / "npy")
    (tmp_path / "awsh").mkdir()
    rows = [  # TM STN RE_SUM RE_QCM RN_DAY MI RN_HR1 MI RN_60M_MAX MI QCM RN_15M_MAX MI QCM
        "202208080100 1 0 60 1.0 0 1.5 -60 1.5 0 60 1.0 0 60",
        "202208080100 2 0 60 -99.0 -99 -99.0 -60 -99.0 -99 0 -99.0 -99 0",
        "202208080100 3 0 60 1.0 0 2.0 -60 2.0 0 40 1.0 0 40",
        "202208080100 4 0 60 9.0 0 9.0 -60 3.0 0 60 1.0 0 60",
        "202208080100 5 0 60 200.0 0 160.0 -60 160.0 0 60 50.0 0 60",
        "202208090000 1 0 60 7.0 0 0.5 -60 0.5 0 60 0.5 0 60",
    ]
    with gzip.open(tmp_path / "awsh" / "20220808.txt.gz", "wt") as f:
        f.write("\n".join(rows) + "\n")
    stn, rn, ok = kma_gauges._day(pd.Timestamp("2022-08-08"))
    assert stn.tolist() == [1, 2, 3, 4, 5]
    assert ok[0].tolist() == [1, 0, 2, 3, 4]
    assert rn[0, 0] == 1.5 and rn[23, 0] == 0.5      # 00:00 of the next day is hour-end 24


def test_summary_survives_failed_runs(tmp_path, monkeypatch):
    """A crashed experiment (harness.failed) must reach failures.tsv and not break other tables."""
    import json
    raw = tmp_path / "raw" / "toy"
    raw.mkdir(parents=True)
    for name in ("e0b_asos_check_crash", "e4_latency_crash", "e3_river_crash"):
        (raw / f"{name}.json").write_text(json.dumps({"failed": True, "error": "boom", "_meta": {}}))
    monkeypatch.setattr(summary, "RES", str(tmp_path))
    doc = tmp_path / "results.md"
    doc.write_text("x\n")
    monkeypatch.setattr(summary, "DOC", str(doc))
    summary.main([str(raw)])
    assert (tmp_path / "failures.tsv").read_text().count("boom") + (tmp_path / "failures.tsv").read_text().count("crash") >= 3
