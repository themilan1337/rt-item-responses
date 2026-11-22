import itertools

import pandas as pd
import pytest

from irw_rt.split import leaked_pairs, make_split, rungs


@pytest.fixture(scope="module")
def split(synthetic_small):
    return make_split(synthetic_small, seed=3)


def test_rungs_match_spec():
    assert rungs(100) == [0, 1, 2, 4, 8, 16, 32, 64, 100]
    assert rungs(160) == [0, 1, 2, 4, 8, 16, 32, 64, 128, 160]
    assert rungs(61) == [0, 1, 2, 4, 8, 16, 32, 61]
    assert len(rungs(100) + rungs(160) + rungs(61)) == 27


def test_no_held_out_pair_in_any_training_set(split):
    held = split.held_out()
    for k in split.rungs():
        assert leaked_pairs(split.train(k), held) == set()


def test_history_size_per_evaluation_person(split):
    ev = set(split.eval_persons().tolist())
    for k in split.rungs():
        tr = split.train(k)
        sizes = tr[tr.person.isin(ev)].groupby("person").size()
        if k == 0:
            assert sizes.empty
        else:
            assert len(sizes) == len(ev) and (sizes == min(k, split.pool_size)).all()


def test_rungs_are_nested(split):
    ks = split.rungs()
    for small, big in itertools.pairwise(ks):
        a = split.train(small).merge(split.train(big), how="left", indicator=True)
        assert (a["_merge"] == "both").all()


def test_test_rows_fixed_across_rungs_and_held_out(split):
    t = split.rt_test()
    assert len(t) == 480 and t.person.nunique() == 120
    assert (t.groupby("person").size() == 4).all()
    held = split.held_out()
    assert len(t.merge(held)) == 480
    assert len(held) == 20 * len(split.eval_persons())
    # the split is a pure function of the data and the seed
    again = make_split(split.rows[["person", "item", "resp"]], seed=3)
    pd.testing.assert_frame_equal(again.rt_test(), t)


def test_calibration_and_evaluation_disjoint(split):
    r = split.rows
    cal = set(r.loc[r.role == "calib", "person"])
    ev = set(r.loc[r.role == "eval", "person"])
    assert cal.isdisjoint(ev) and len(cal) == 350 and len(ev) == 150


def test_rows_unique(split):
    for k in split.rungs():
        assert not split.train(k).duplicated(["person", "item"]).any()


def test_leak_check_can_fail(split):
    """Positive control: copy one held-out pair into training and the check must catch it."""
    held = split.held_out()
    bad = pd.concat([split.train(8), held.iloc[[0]]], ignore_index=True)
    assert leaked_pairs(bad, held) == {(int(held.person.iat[0]), int(held["item"].iat[0]))}
