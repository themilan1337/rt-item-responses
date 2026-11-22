// Every number on the page comes from here: results/summary.json, copied in by scripts/sync-results.mjs.
import raw from '@/data/summary.json'

export type MetricId = 'auc' | 'logloss' | 'accuracy'
export type MethodId = 'rt' | '2pl' | '1pl' | 'item_person' | 'item' | 'person' | 'global'

export interface Interval {
  value: number
  lo: number
  hi: number
}
export interface TableInfo {
  id: string
  short: string
  name: string
  persons: number
  items: number
  responses: number
  share_1: number
  pool: number
  rungs: number[]
  licence: string
  source_label: string
  source_url: string
  calibration_persons: number
  evaluation_persons: number
  held_out_rows: number
  test_share_1: number
}
export interface CurvePoint {
  table: string
  method: MethodId
  k: number
  metric: MetricId
  value: number | null
  lo: number | null
  hi: number | null
  n_rows: number
  ran: boolean
}
export interface DiffPoint {
  table: string
  k: number
  metric: MetricId
  value: number
  lo: number
  hi: number
}
export interface Headline {
  table: string
  method: MethodId
  label: string
  auc: Interval
  logloss: Interval
  accuracy: Interval
}
export interface SubsetRow {
  table: string
  method: MethodId
  metric: MetricId
  subset_value: number
  all_value: number
  all_lo: number
  all_hi: number
  all_rows: number
  seed_min: number
  seed_max: number
  seeds: number
}
export interface Ablation {
  table: string
  k: number
  setting: string
  suffix: string
  auc: Interval
  logloss: Interval
  accuracy: Interval
  eval_s: number | null
}
export interface Summary {
  meta: {
    date: string
    rt_revision: string
    context: number
    n_boot: number
    rows_per_table: number
    persons_in_subset: number
    cells_ran: number
    cells_total: number
    missing: { table: string; k: number }[]
    rt_rows_scored: number
    rt_seconds_per_row: number | null
    rt_eval_hours: number | null
  }
  split: {
    calibration_share: number
    held_out_per_person: number
    rt_persons: number
    rt_rows_per_person: number
    seed: number
    baseline_seeds: number
  }
  tables: TableInfo[]
  methods: { id: MethodId; label: string }[]
  metrics: { id: MetricId; label: string; higher_is_better: boolean }[]
  headline: Headline[]
  curves: CurvePoint[]
  diffs: DiffPoint[]
  subset_check: SubsetRow[]
  ablations: Ablation[]
  prior_sensitivity_max_auc_change: { '1pl': number; '2pl': number }
  checks: {
    leakage_check: {
      k: number
      n_rows: number
      max_abs_diff: number
      tables: Record<string, { max_abs_diff_vs_true: number; max_abs_diff_vs_permuted: number }>
    } | null
    bf16_check: { rows: number; ctx: number; max_abs_diff: number; mean_abs_diff: number } | null
    pytest: { passed: number; failed: number; line: string } | null
    label_sensitivity: { k: number; n_rows: number } | null
  }
  sentences: { result: string; context: string; trend: string; status: string; rt_change: string; calibration: string; calibration_short: string; label_sensitivity: string }
}

export const summary = raw as unknown as Summary

export const METHOD_ORDER: MethodId[] = ['rt', '2pl', '1pl', 'item_person', 'item', 'person', 'global']
export const METHOD_LABEL = Object.fromEntries(summary.methods.map((m) => [m.id, m.label])) as Record<MethodId, string>
export const METRIC_LABEL: Record<MetricId, string> = { auc: 'AUC', logloss: 'Log loss', accuracy: 'Accuracy' }
export const METRIC_AXIS: Record<MetricId, string> = {
  auc: 'AUC (higher is better)',
  logloss: 'Log loss (lower is better)',
  accuracy: 'Accuracy (higher is better)',
}

export function curve(table: string, method: MethodId, metric: MetricId): CurvePoint[] {
  return summary.curves
    .filter((c) => c.table === table && c.method === method && c.metric === metric)
    .sort((a, b) => a.k - b.k)
}

export function diffs(table: string, metric: MetricId): DiffPoint[] {
  return summary.diffs.filter((d) => d.table === table && d.metric === metric).sort((a, b) => a.k - b.k)
}

export function headline(table: string, method: MethodId): Headline | undefined {
  return summary.headline.find((h) => h.table === table && h.method === method)
}
