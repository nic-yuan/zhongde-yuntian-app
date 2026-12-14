import type { ContentItem, QcItem, TaskRow } from "./types";

export type Reality = "real" | "derived" | "simulated";

export interface Farm {
  id: string;
  farmer_id: string;
  farmer_name?: string;
  name: string;
  region_code: string;
  total_mu: number;
  site_status: string;
  status: string;
  created_at: string;
}

export interface Plot {
  id: string;
  name: string;
  area_mu: number;
  plant_date: string | null;
  expected_harvest_date: string | null;
}

export interface Batch {
  id: string;
  batch_no: string;
  sow_date: string;
  harvest_date: string | null;
  est_yield_kg: number;
  grade: string | null;
  status: string;
  reality: Reality;
}

export interface SupplySku {
  id: string;
  name: string;
  category: string;
  spec: string;
  unit: string;
  base_price_cent: number;
  grade_std: string;
  cold_chain: boolean;
  reality: Reality;
}

export interface Listing {
  id: string;
  farm_id: string;
  batch_id: string;
  supply_sku_id: string;
  title: string;
  price_cent: number;
  stock: number;
  status: string;
  created_at: string;
}

export interface OrderRow {
  id: string;
  listing_id: string;
  buyer_masked: string;
  qty: number;
  amount_cent: number;
  status: string;
  promised_at: string;
  created_at: string;
  fulfillment_status: string | null;
  delay_reason: string | null;
  arrive_at: string | null;
}

const BASE = "/api";

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(BASE + path, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    const message = body?.detail?.message ?? body?.detail ?? res.statusText;
    const error = new Error(typeof message === "string" ? message : JSON.stringify(message));
    // 保留结构化 detail，页面才能逐条展示违规原因（合规预检靠这个）
    (error as Error & { payload?: unknown }).payload = body?.detail ?? body;
    throw error;
  }
  return res.json() as Promise<T>;
}

export interface ComplianceViolation {
  kind: "absolute" | "efficacy" | "qualification" | "confirmation" | string;
  term: string;
  message: string;
  cert_type?: string;
  cert_label?: string;
  excerpt?: string;
}

export interface MatchedCertificate {
  cert_type: string;
  cert_label: string;
  cert_no: string | null;
  valid_to: string;
  term: string;
}

export interface ComplianceResult {
  passed: boolean;
  violations: ComplianceViolation[];
  matched_certificates: MatchedCertificate[];
  farm_id?: string | null;
  checked_at?: string;
}

export interface FarmLog {
  id: string;
  farm_id: string;
  batch_id: string | null;
  log_type: string;
  log_type_label: string;
  note: string | null;
  photo_path: string | null;
  occurred_at: string;
  actor: string | null;
  created_at: string;
}

export interface Certificate {  id: string;
  farm_id: string;
  cert_type: string;
  cert_no: string | null;
  issuer: string | null;
  valid_from: string | null;
  valid_to: string;
  status: string;
  is_valid_now?: boolean;
  cert_label?: string;
}

export const api = {
  farmList: () => req<Farm[]>("/farms"),
  farm: (id: string) =>
    req<{ farm: Farm; plots: Plot[]; batches: Batch[]; monitor_days: number }>(`/farms/${id}`),
  createFarm: (body: Record<string, unknown>) =>
    req<Record<string, unknown>>("/farms", { method: "POST", body: JSON.stringify(body) }),

  supplySkus: (category?: string) =>
    req<SupplySku[]>(`/supply-skus${category ? `?category=${encodeURIComponent(category)}` : ""}`),

  listings: (farmId?: string) =>
    req<Listing[]>(`/listings${farmId ? `?farm_id=${encodeURIComponent(farmId)}` : ""}`),
  listing: (id: string) =>
    req<{
      listing: Listing;
      content: { text: string; points: string[]; source: string; ai_trace_id: string | null };
      slots: Record<string, string>;
    }>(`/listings/${id}`),
  batchListings: (body: Record<string, unknown>) =>
    req<{ trace_id: string; generated: number; skipped: number; items: Record<string, unknown>[] }>(
      "/listings/batch",
      { method: "POST", body: JSON.stringify(body) },
    ),
  publish: (id: string, confirm?: Record<string, boolean>) =>
    req<{ listing_id: string; status: string; changed: boolean; matched_certificates?: MatchedCertificate[] }>(
      `/listings/${id}/publish`,
      { method: "POST", body: JSON.stringify({ confirm: confirm ?? {} }) },
    ),

  complianceCheck: (text: string, farmId?: string) =>    req<ComplianceResult>("/compliance/check", {
      method: "POST",
      body: JSON.stringify({ text, farm_id: farmId }),
    }),
  certificates: (farmId?: string) =>
    req<Certificate[]>(`/certificates${farmId ? `?farm_id=${encodeURIComponent(farmId)}` : ""}`),

  // S2 农事记录
  farmLogs: (farmId: string) => req<FarmLog[]>(`/farms/${farmId}/logs`),
  farmLogSummary: (farmId: string) =>
    req<{ farm_id: string; total: number; by_type: Record<string, number>; labels: Record<string, string>; last_at: string | null }>(
      `/farms/${farmId}/logs/summary`,
    ),
  createFarmLog: async (farmId: string, form: FormData): Promise<FarmLog> => {
    const res = await fetch(`${BASE}/farms/${farmId}/logs`, { method: "POST", body: form });
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      const message = body?.detail?.message ?? body?.detail ?? res.statusText;
      throw new Error(typeof message === "string" ? message : JSON.stringify(message));
    }
    return res.json() as Promise<FarmLog>;
  },

  qcInspect: (body: Record<string, unknown>) =>
    req<{ grade: string; items: QcItem[]; reject_reasons: string[] }>("/ops/qc/inspect", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  board: () => req<Record<string, number>>("/ops/board"),
  orders: () => req<OrderRow[]>("/ops/orders"),
  diagnose: (orderId: string) =>
    req<{ conclusion: string; reasons: string[]; evidence: Record<string, unknown> }>(
      `/ops/after-sales/${orderId}/diagnose`,
      { method: "POST" },
    ),

  tasks: (farmerId: string) =>
    req<{ farmer_id: string; biz_date: string; tasks: TaskRow[] }>(
      `/tasks/daily?farmer_id=${encodeURIComponent(farmerId)}`,
    ),
  contentPlan: (farmId: string) =>
    req<{ farm_name: string; batch_no: string; items: ContentItem[]; notice: string }>(
      `/content/plan?farm_id=${encodeURIComponent(farmId)}`,
    ),
  trace: (code: string) => req<Record<string, unknown>>(`/trace/${code}`),
  logs: (traceId: string) => req<{ count: number; entries: Record<string, unknown>[] }>(`/logs/${traceId}`),
};