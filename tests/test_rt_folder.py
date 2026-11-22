import numpy as np
import pandas as pd
import pytest
from relbench.validate import ERROR, validate_dataset

from irw_rt.data import LEAKY, clean
from irw_rt.rt_folder import DB_COLUMNS, build_frames, placeholder, truth_path, write_folder
from irw_rt.split import leaked_pairs, make_split


@pytest.fixture(scope="module")
def split(synthetic_small):
    return make_split(synthetic_small, seed=0)


@pytest.mark.parametrize("k", [0, 8, 20])
def test_folder_holds_no_response_value(tmp_path, split, k):
    db, tasks, truth = build_frames(split, k, 500, 40)
    folder = write_folder(tmp_path / f"syn_k{k}", f"syn_k{k}", db, tasks, truth)
    for t, cols in DB_COLUMNS.items():
        got = list(pd.read_parquet(folder / "db" / f"{t}.parquet").columns)
        assert got == cols
        assert not {"resp", *LEAKY} & set(got)
    test = pd.read_parquet(folder / "tasks" / "resp" / "test.parquet")
    assert (test.resp.to_numpy() == placeholder(len(test))).all()
    assert truth_path(folder).exists() and truth_path(folder).parent == folder.parent
    assert not any(p.name.endswith(".truth.parquet") for p in folder.rglob("*"))
    issues = validate_dataset(folder)
    assert [i for i in issues if i.level == ERROR] == []


def test_labels_cover_only_training_rows(split):
    for k in (0, 8, 20):
        db, tasks, truth = build_frames(split, k, 500, 40)
        r = db["responses"].rename(columns={"person_id": "person", "item_id": "item"})
        lab = r.merge(pd.concat([tasks["train"], tasks["val"]]), on="resp_id")
        assert leaked_pairs(lab, split.held_out()) == set()
        assert len(lab) == len(split.train(k))
        # the test rows in the database are exactly the 480 scored pairs, without values
        tst = r[r.resp_id.isin(tasks["test"].resp_id)]
        assert len(tst.merge(split.rt_test()[["person", "item"]])) == 480 == len(tst)
        assert (truth.resp.to_numpy() == tst.merge(split.rt_test()).resp.to_numpy()).all()


def test_pseudo_time_orders_parts(split):
    db, tasks, _ = build_frames(split, 8, 500, 40)
    assert tasks["train"].time.max() < pd.Timestamp("2000-01-10")
    assert (tasks["val"].time == pd.Timestamp("2000-01-10 12:00")).all()
    assert (tasks["test"].time == pd.Timestamp("2000-01-11 12:00")).all()
    assert db["responses"].time.is_monotonic_increasing
    assert (db["responses"].resp_id.to_numpy() == np.arange(len(db["responses"]))).all()


def test_label_variants_differ_only_in_test_labels(split):
    a = build_frames(split, 8, 500, 40, labels="placeholder")
    b = build_frames(split, 8, 500, 40, labels="true")
    pd.testing.assert_frame_equal(a[0]["responses"], b[0]["responses"])
    pd.testing.assert_frame_equal(a[1]["train"], b[1]["train"])
    assert (b[1]["test"].resp.to_numpy() == b[2].resp.to_numpy()).all()


def test_flipped_variant_flips_only_training_and_validation_labels(split):
    a = build_frames(split, 8, 500, 40, labels="placeholder")
    f = build_frames(split, 8, 500, 40, labels="flipped")
    pd.testing.assert_frame_equal(a[0]["responses"], f[0]["responses"])
    for part in ("train", "val"):
        assert (f[1][part].resp.to_numpy() == 1 - a[1][part].resp.to_numpy()).all()
    pd.testing.assert_frame_equal(a[1]["test"], f[1]["test"])
    pd.testing.assert_frame_equal(a[2], f[2])


def test_clean_drops_na_and_leaky_columns():
    raw = pd.DataFrame(
        {
            "id": ["p2", "p1", "p1", "p2"],
            "item": ["i1", "i1", "i2", "i2"],
            "resp": ["1", "0", "NA", "0"],
            "resp_raw": ["A", "B", "C", "D"],
            "rt": ["5", "6", "7", "8"],
        }
    )
    df = clean(raw)
    assert list(df.columns) == ["person", "item", "resp"]
    assert len(df) == 3 and df.resp.tolist() == [0, 1, 0]
    with pytest.raises(ValueError):
        clean(pd.concat([raw, raw.iloc[[0]]]))
