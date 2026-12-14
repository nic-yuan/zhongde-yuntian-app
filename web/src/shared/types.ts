export interface TaskRow {
  id: string;
  type: string;
  title: string;
  priority: number;
  reason: Record<string, unknown>;
}

export interface FarmBuildResult {
  farm_id: string;
  plot_id: string;
  batch_id: string;
  monitor_rows: number;
  coverage_days: number;
  gdd_from_season_start: number;
  gdd_required: number;
  expected_harvest_date: string | null;
  est_yield_kg: number;
  harvest_inferred: boolean;
  trace_id: string;
}

export interface QcItem {
  item: string;
  value: number;
  grade: string;
  std: string;
}

export interface Diagnosis {
  conclusion: string;
  reasons: string[];
  evidence: Record<string, unknown>;
}
export interface ContentItem {
  day: number;
  topic: string;
  channel: string;
  script: string;
  source: string;
}