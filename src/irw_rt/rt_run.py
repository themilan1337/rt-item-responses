"""Build, validate, preprocess and score RT-J cells (one cell = one table at one rung).

    HF_HUB_OFFLINE=1 uv run python -m irw_rt.rt_run grid --pass 1     # rungs 0, 8, 32, full
    HF_HUB_OFFLINE=1 uv run python -m irw_rt.rt_run grid --pass 2     # the other rungs
    HF_HUB_OFFLINE=1 uv run python -m irw_rt.rt_run cell condon_2025_caq 8 --ctx 4096

Each cell writes results/rt/<cell>.csv (person, item, resp, prob) and <cell>.json (settings,
revision, seconds). A cell whose CSV exists is skipped, so an interrupted grid resumes.
"""

import argparse
import json
import time
from dataclasses import asdict, dataclass
from pathlib import Path

import pandas as pd

from irw_rt import RT_REVISION, TABLES
from irw_rt.data import check_counts, load
from irw_rt.rt_folder import build_frames, truth_path, write_folder
from irw_rt.split import make_split

ROOT = Path(__file__).resolve().parents[2]
SHORT = {t: t.split("_")[0] for t in TABLES}  # borges, credentialform, condon
BATCH = 32  # rows per evaluator batch at context 2048; a partial last batch is dropped


@dataclass(frozen=True)
class Cell:
    table: str
    k: int  # -1 means the full pool
    seed: int = 0
    ctx: int = 2048
    labels: str = "placeholder"
    prefer_latest: bool = True
    n_test: int = 480
    revision: str = RT_REVISION
    tag: str = ""
    device: str = "cpu"  # "cuda": the released bf16 path, no CPU patch (not run here)

    @property
    def name(self) -> str:
        n = f"{SHORT[self.table]}_k{self.k}_s{self.seed}"
        if self.ctx != 2048:
            n += f"_ctx{self.ctx}"
        if self.labels != "placeholder":
            n += f"_lbl{self.labels}"
        if not self.prefer_latest:
            n += "_random"
        if self.n_test != 480:
            n += f"_n{self.n_test}"
        if self.revision != RT_REVISION:
            n += f"_rev{self.revision[:7]}"
        if self.device != "cpu":
            n += f"_{self.device}"
        return n + self.tag


def tokens_per_batch(ctx: int) -> int:
    """Evaluator tokens per batch: 32 rows up to context 2,048, then 2**16 tokens (8 rows at 8,192)."""
    return min(2**16, BATCH * ctx)


def load_model(cell: Cell):
    if cell.device == "cpu":
        from irw_rt.cpu_patch import load

        return load(cell.revision)
    from rt import RelationalTransformer

    m = RelationalTransformer.from_pretrained(
        "stanford-star/rt-j", device=cell.device, revision=cell.revision
    )
    return m.eval()


def build(cell: Cell, split, n_persons: int, n_items: int) -> Path:
    from relbench.validate import ERROR, validate_dataset

    folder = ROOT / "data" / "rt" / cell.name
    if not (folder / "manifest.yaml").exists():
        db, tasks, truth = build_frames(split, cell.k, n_persons, n_items, labels=cell.labels)
        if cell.n_test < len(truth):
            keep = truth.resp_id.iloc[: cell.n_test]
            db["responses"] = db["responses"][
                (db["responses"].time < pd.Timestamp("2000-01-11"))
                | db["responses"].resp_id.isin(keep)
            ].reset_index(drop=True)
            tasks["test"] = tasks["test"][tasks["test"].resp_id.isin(keep)].reset_index(drop=True)
            truth = truth.iloc[: cell.n_test]
        write_folder(folder, cell.name, db, tasks, truth)
    errors = [i for i in validate_dataset(folder) if i.level == ERROR]
    if errors:
        raise RuntimeError(f"relbench.validate: {len(errors)} errors in {folder}: {errors[:3]}")
    return folder


def score(cell: Cell, folder: Path, model) -> pd.DataFrame:
    from rt.data import get_tasks, read_meta
    from rt.eval import build_evaluator, run_and_report
    from rt.preprocess import one

    pre_root = ROOT / "data" / "cache" / "pre"
    t0 = time.time()
    if not (pre_root / cell.name / "meta.json").exists():
        one(
            dataset=str(folder),
            out_dir=str(pre_root),
            embedder="all-MiniLM-L12-v2",
            batch_size=1024,
            skip_tasks=False,
            embed=True,
            upload_repo=None,
            public=False,
            revision=None,
        )
    t_pre = time.time() - t0
    cfg = model.config
    pairs = [(cell.name, t["name"]) for t in read_meta(str(pre_root), cell.name)["tasks"]]
    tasks = get_tasks(str(pre_root), pairs, ("test",))
    ev = build_evaluator(
        tasks,
        str(pre_root),
        embedder=cfg["embedder"],
        d_text=cfg["d_text"],
        device=cell.device,
        ctx_size_list=[cell.ctx],
        local_ctx_size=256,
        bfs_width=32,
        prefer_latest=cell.prefer_latest,
        num_walks=10_000,
        walk_length=20,
        tokens_per_gpu=tokens_per_batch(cell.ctx),
        items_per_task=cell.n_test,
        num_workers=0,
        prefetch_factor=None,
        shuffle_seed=0,
        context_seed=0,
        mmap_populate=False,
        vector_db_path=None,
        db_cutoff=None,
    )
    out_dir = ROOT / "data" / "cache" / "rt_csv" / cell.name
    t1 = time.time()
    run_and_report(
        model,
        tasks,
        str(pre_root),
        ctx_size=cell.ctx,
        csv_out_dir=out_dir,
        evaluator=ev,
        embedder=cfg["embedder"],
    )
    t_eval = time.time() - t1
    pred = pd.read_csv(out_dir / f"{cell.name}__resp.csv")
    truth = pd.read_parquet(truth_path(folder))
    df = truth.merge(pred[["resp_id", "resp"]].rename(columns={"resp": "prob"}), on="resp_id")
    if len(df) != len(truth):
        raise RuntimeError(f"{cell.name}: {len(df)} of {len(truth)} test rows scored")
    df = df.rename(columns={"person_id": "person", "item_id": "item"})
    df.attrs["seconds"] = {"preprocess": round(t_pre, 1), "eval": round(t_eval, 1)}
    return df[["person", "item", "resp", "prob"]]


def run_cell(cell: Cell, model=None, cache: dict | None = None) -> Path:
    out = ROOT / "results" / "rt" / f"{cell.name}.csv"
    if out.exists():
        print(f"skip {cell.name} (exists)", flush=True)
        return out
    per_batch = tokens_per_batch(cell.ctx) // cell.ctx
    if cell.n_test % per_batch:
        raise ValueError(f"n_test {cell.n_test} is not a multiple of {per_batch} rows per batch")
    cache = {} if cache is None else cache
    key = (cell.table, cell.seed)
    if key not in cache:
        df = load(cell.table, ROOT / "data" / "raw")
        check_counts(cell.table, df)
        cache[key] = (make_split(df, cell.seed), df.person.nunique(), df["item"].nunique())
    split, n_p, n_i = cache[key]
    if cell.k == -1:
        cell = Cell(**{**asdict(cell), "k": split.pool_size})
        out = ROOT / "results" / "rt" / f"{cell.name}.csv"
        if out.exists():
            print(f"skip {cell.name} (exists)", flush=True)
            return out
    folder = build(cell, split, n_p, n_i)
    if model is None:
        model = load_model(cell)
    t0 = time.time()
    df = score(cell, folder, model)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False, float_format="%.6f")
    meta = {
        **asdict(cell),
        "n_rows": len(df),
        **df.attrs["seconds"],
        "total_s": round(time.time() - t0, 1),
        "dtype": "fp32" if cell.device == "cpu" else "bf16 (released)",
        "attention": "sdpa, dense mask (cpu_patch)" if cell.device == "cpu" else "flex_attention",
        "pseudo_time": "synthetic",
    }
    out.with_suffix(".json").write_text(json.dumps(meta, indent=1))
    print(f"done {cell.name}: {len(df)} rows, {meta['total_s']} s", flush=True)
    return out


PASS1 = (0, 8, 32, -1)


def grid(pass_no: int, seed: int = 0, ctx: int = 2048, device: str = "cpu") -> None:
    from irw_rt.split import rungs

    model = load_model(Cell(next(iter(TABLES)), 0, device=device))
    cache: dict = {}
    pools = {
        "borges_brazil_residency_2024_cbt": 100,
        "credentialform_lnirt": 160,
        "condon_2025_caq": 61,
    }
    for table in TABLES:
        ks = (
            PASS1
            if pass_no == 1
            else [k for k in rungs(pools[table]) if k not in (0, 8, 32, pools[table])]
        )
        for k in ks:
            run_cell(Cell(table, k, seed, ctx=ctx, device=device), model, cache)


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("grid")
    g.add_argument("--pass", dest="pass_no", type=int, choices=(1, 2), required=True)
    g.add_argument("--seed", type=int, default=0)
    g.add_argument("--ctx", type=int, default=2048)
    g.add_argument("--device", default="cpu")
    c = sub.add_parser("cell")
    c.add_argument("table")
    c.add_argument("k", type=int)
    c.add_argument("--seed", type=int, default=0)
    c.add_argument("--ctx", type=int, default=2048)
    c.add_argument("--labels", default="placeholder")
    c.add_argument("--random-order", action="store_true")
    c.add_argument("--n-test", type=int, default=480)
    c.add_argument("--revision", default=RT_REVISION)
    c.add_argument("--device", default="cpu")
    a = ap.parse_args()
    if a.cmd == "grid":
        grid(a.pass_no, a.seed, a.ctx, a.device)
    else:
        run_cell(
            Cell(
                a.table,
                a.k,
                a.seed,
                a.ctx,
                a.labels,
                not a.random_order,
                a.n_test,
                a.revision,
                device=a.device,
            )
        )


if __name__ == "__main__":
    main()
