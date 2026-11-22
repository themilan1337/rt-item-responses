import numpy as np
import pandas as pd

from irw_rt.run_baselines import predictions_frame
from irw_rt.summarize import label_sensitivity_sentence, result_sentence, side, trend_sentence

NAMES = {"a": "Residency exam", "b": "Credentialing exam", "c": "Creative achievement"}


def test_prediction_columns_never_overwrite_identifiers():
    rows = pd.DataFrame({"person": [7, 9], "item": [3, 4], "resp": [1, 0]})
    out = predictions_frame(rows, 8, {"item": [0.2, 0.3], "person": [0.6, 0.7], "2pl": [0.1, 0.9]})
    assert out.person.tolist() == [7, 9] and out["item"].tolist() == [3, 4]
    assert list(out.columns) == [
        "person",
        "item",
        "resp",
        "k",
        "pred_item",
        "pred_person",
        "pred_2pl",
    ]
    assert np.allclose(out.pred_item, [0.2, 0.3])


def _head(gaps):
    out = []
    for t, g in gaps.items():
        out.append({"table": t, "method": "2pl", "auc": {"value": 0.75}})
        out.append({"table": t, "method": "rt", "auc": {"value": 0.75 + g}})
    return out


def test_result_sentence_follows_the_data():
    s = result_sentence(_head({"a": -0.10, "b": -0.02, "c": -0.05}), NAMES)
    assert "lower than the 2PL model's on all three tables, by 0.020 to 0.100" in s
    s = result_sentence(_head({"a": 0.01, "b": 0.03, "c": 0.02}), NAMES)
    assert "higher" in s and "lower" not in s
    s = result_sentence(_head({"a": -0.10, "b": 0.03, "c": -0.05}), NAMES)
    assert "lower on residency exam and creative achievement (by 0.050 to 0.100)" in s
    assert "higher on credentialing exam (by 0.030)" in s
    s = result_sentence(_head({"a": -0.1}), NAMES)
    assert "on the one table where it ran, by 0.100" in s


def test_trend_sentence_reads_the_interval_side():
    assert side(-0.2, -0.01) == "below zero"
    assert side(0.01, 0.2) == "above zero"
    assert side(-0.01, 0.2) == "across zero"
    tables = [{"id": "a", "name": "Residency exam", "pool": 100}]
    diffs = [
        {"table": "a", "metric": "auc", "k": 0, "lo": -0.2, "hi": -0.1},
        {"table": "a", "metric": "auc", "k": 100, "lo": -0.05, "hi": 0.01},
    ]
    s = trend_sentence(diffs, tables)
    assert s == (
        "Paired 95% intervals of RT-J minus 2PL in AUC: residency exam, below zero with no "
        "history and across zero with the full history."
    )


def test_cell_names_are_stable_and_batches_divide():
    from irw_rt.rt_run import Cell, tokens_per_batch

    assert Cell("condon_2025_caq", 8).name == "condon_k8_s0"
    assert Cell("borges_brazil_residency_2024_cbt", 100, ctx=4096).name == "borges_k100_s0_ctx4096"
    assert Cell("credentialform_lnirt", 8, labels="true", n_test=96).name == (
        "credentialform_k8_s0_lbltrue_n96"
    )
    assert Cell("condon_2025_caq", 8, ctx=8192, device="cuda").name == "condon_k8_s0_ctx8192_cuda"
    for ctx in (1024, 2048, 4096, 8192):
        assert 480 % (tokens_per_batch(ctx) // ctx) == 0


def test_rt_change_and_calibration_sentences():
    from irw_rt.summarize import calibration_sentence, rt_change_sentence

    rows = [{"table": "a", "from": 0.63, "to": 0.55, "change": -0.08, "lo": -0.13, "hi": -0.01}]
    s = rt_change_sentence(rows, NAMES)
    assert "residency exam 0.630 to 0.550 (falls;" in s and "[−0.130, −0.010]" in s
    rows[0].update(lo=-0.05, hi=0.06)
    assert "does not change clearly" in rt_change_sentence(rows, NAMES)
    cal = [{"table": "c", "rt_sd": 0.02, "twopl_sd": 0.22, "rt_mean": 0.46, "share_1": 0.179}]
    s = calibration_sentence(cal, NAMES)
    assert s.startswith("RT-J's predicted probabilities vary far less than the 2PL's")
    assert "creative achievement 0.460 against 17.9%" in s
    cal[0]["rt_sd"] = 0.2
    assert calibration_sentence(cal, NAMES).startswith("Spread of the predicted probabilities")


def test_calibration_short_names_the_worst_table():
    from irw_rt.summarize import calibration_short

    rows = [
        {"table": "a", "rt_sd": 0.06, "twopl_sd": 0.24, "rt_mean": 0.556, "share_1": 0.571},
        {"table": "c", "rt_sd": 0.02, "twopl_sd": 0.22, "rt_mean": 0.462, "share_1": 0.179},
    ]
    s = calibration_short(rows, NAMES)
    assert "0.020 to 0.060, against 0.220 to 0.240" in s
    assert "creative achievement they average 0.462 while 17.9%" in s


def test_context_sentence_counts_tables_where_4096_helps():
    from irw_rt.summarize import context_sentence

    def ab(table, suffix, v):
        return {"table": table, "suffix": suffix, "auc": {"value": v}}

    rows = [ab("a", "_ctx1024", 0.60), ab("a", "", 0.64), ab("a", "_ctx4096", 0.66)]
    rows += [ab("b", "_ctx1024", 0.55), ab("b", "", 0.56), ab("b", "_ctx4096", 0.50)]
    rows += [ab("c", "", 0.70)]  # only the main run: left out
    s = context_sentence(rows, NAMES)
    assert s.startswith("A context of 4,096 cells gave a higher AUC than 2,048 on 1 of 2 tables")
    assert "residency exam 0.600, 0.640, 0.660" in s and "creative" not in s
    rows[2]["auc"]["value"] = 0.63
    assert "did not give a higher AUC than 2,048 on any of 2 tables" in context_sentence(
        rows, NAMES
    )
    assert context_sentence([], NAMES) == ""


def test_rt_change_short_groups_tables_by_direction():
    from irw_rt.summarize import rt_change_short

    rows = [
        {"table": "a", "from": 0.634, "to": 0.642, "lo": -0.05, "hi": 0.06},
        {"table": "b", "from": 0.626, "to": 0.556, "lo": -0.14, "hi": -0.01},
        {"table": "c", "from": 0.793, "to": 0.677, "lo": -0.18, "hi": -0.05},
    ]
    s = rt_change_short(rows, NAMES)
    assert "does not change clearly on residency exam (0.634 to 0.642)" in s
    assert "falls on credentialing exam (0.626 to 0.556) and creative achievement (0.793" in s
    rows[0].update(lo=0.01)
    assert "rises on residency exam" in rt_change_short(rows, NAMES)
    assert rt_change_short([], NAMES) == ""


def test_trend_sentence_collapses_when_every_table_agrees():
    tables = [{"id": t, "name": NAMES[t], "pool": 10} for t in NAMES]
    below = [
        {"table": t, "metric": "auc", "k": k, "lo": -0.3, "hi": -0.1}
        for t in NAMES
        for k in (0, 10)
    ]
    assert trend_sentence(below, tables) == (
        "On all three tables the paired 95% interval of RT-J minus 2PL in AUC lies below zero "
        "both with no history and with the full history."
    )
    mixed = [d if d["table"] != "c" or d["k"] == 0 else {**d, "lo": -0.1, "hi": 0.1} for d in below]
    s = trend_sentence(mixed, tables)
    assert s.startswith("Paired 95% intervals of RT-J minus 2PL in AUC: residency exam, below zero")
    assert (
        "creative achievement, below zero with no history and across zero with the full history"
        in s
    )


def test_label_sensitivity_sentence_follows_the_data():
    ls = {
        "k": 8,
        "n_rows": 96,
        "tables": {
            "a": {"auc_placeholder": 0.6, "auc_flipped": 0.4},
            "c": {"auc_placeholder": 0.861, "auc_flipped": 0.152},
        },
    }
    s = label_sensitivity_sentence(ls, NAMES)
    assert (
        "AUC falls on every table (residency exam 0.600 to 0.400; creative achievement 0.861 to "
        "0.152), so it does read the labelled history." in s
    )
    assert s.endswith("so it does read the labelled history.")
    ls["tables"]["a"]["auc_flipped"] = 0.7
    assert "barely reaches it" in label_sensitivity_sentence(ls, NAMES)
    assert label_sensitivity_sentence(None, NAMES) == ""
