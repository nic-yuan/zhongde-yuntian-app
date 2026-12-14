import { useState } from "react";
import { api } from "../../shared/api";
import { FarmBuildResult } from "../../shared/types";
import { Async, Button, Card, Field, RealityTag, Stat, Table, inputClass, useAsync } from "../../shared/ui";
import { dateOnly, mu, statusText } from "../../shared/format";

const MAIN_FARM = "farm_li";

export default function FarmProfile() {
  const farms = useAsync(() => api.farmList(), []);
  const detail = useAsync(() => api.farm(MAIN_FARM), []);
  const [form, setForm] = useState({
    farmer_name: "王小明",
    farm_name: "王小明的柑橘园",
    total_mu: "6",
    season_start: "2025-03-01",
  });
  const [result, setResult] = useState<FarmBuildResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  const submit = async () => {
    setBusy(true);
    setMessage(null);
    try {
      const payload = await api.createFarm({
        farmer_name: form.farmer_name,
        farm_name: form.farm_name,
        region_code: "360703",
        lng: 114.76,
        lat: 25.66,
        total_mu: Number(form.total_mu),
        crop_category: "柑橘",
        season_start: form.season_start,
      });
      setResult(payload as unknown as FarmBuildResult);
    } catch (err) {
      setMessage((err as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <header>
        <p className="text-xs tracking-[0.3em] text-[var(--zy-amber)]">建档</p>
        <h1 className="mt-2 font-serif text-3xl text-[var(--zy-ink)]">把田间的事，说成一句话就行</h1>
        <p className="mt-2 text-sm text-[var(--zy-ink)]/55">
          填四个字段，系统自己去取气象、算积温、推采收期。不需要懂数据。
        </p>
      </header>

      <div className="grid gap-6 lg:grid-cols-[1.1fr_1fr]">
        <Card title="新建数字农场">
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="农户姓名">
              <input className={inputClass} value={form.farmer_name} onChange={(e) => setForm({ ...form, farmer_name: e.target.value })} />
            </Field>
            <Field label="农场名称">
              <input className={inputClass} value={form.farm_name} onChange={(e) => setForm({ ...form, farm_name: e.target.value })} />
            </Field>
            <Field label="面积（亩）">
              <input className={inputClass} value={form.total_mu} onChange={(e) => setForm({ ...form, total_mu: e.target.value })} />
            </Field>
            <Field label="生长期起点" hint="柑橘按当年生长期起算">
              <input className={inputClass} value={form.season_start} onChange={(e) => setForm({ ...form, season_start: e.target.value })} />
            </Field>
          </div>
          <div className="mt-5 flex items-center gap-3">
            <Button onClick={submit} disabled={busy}>
              {busy ? "建档中…" : "生成农机档案"}
            </Button>
            <span className="text-xs text-[var(--zy-ink)]/55">气象真实 · 积温推算 · 批次推算</span>
          </div>
          {message && <div className="mt-4 rounded-lg bg-red-500/10 px-3 py-2 text-sm text-red-700">{message}</div>}
          {result && (
            <div className="mt-5 grid gap-3 sm:grid-cols-2">
              <Stat label="生长期积温" value={`${result.gdd_from_season_start} ℃`} hint={`需求 ${result.gdd_required} ℃`} />
              <Stat label="推算采收日" value={result.expected_harvest_date ?? "数据不足"} hint={result.harvest_inferred ? "积温已达阈值" : "不外推"} />
              <Stat label="估产" value={`${result.est_yield_kg} kg`} hint="按暂行亩产参数推算" />
              <Stat label="监测天数" value={result.coverage_days} hint={`写入 ${result.monitor_rows} 行`} />
            </div>
          )}
        </Card>

        <Card title="李响的柑橘园" extra={<span className="text-xs text-[var(--zy-ink)]/55">{MAIN_FARM}</span>}>
          <Async loading={detail.loading} error={detail.error}>
            {detail.data && (
              <div className="space-y-5">
                <div className="grid grid-cols-2 gap-3">
                  <Stat label="总面积" value={mu(detail.data.farm.total_mu)} />
                  <Stat label="监测天数" value={detail.data.monitor_days} hint="真实观测" />
                </div>
                <Table
                  head={["地块", "面积", "生长期起点", "预计采收"]}
                  numericCols={[1]}
                  rows={detail.data.plots.map((plot) => [
                    plot.name,
                    mu(plot.area_mu),
                    dateOnly(plot.plant_date),
                    dateOnly(plot.expected_harvest_date),
                  ])}
                />
                {detail.data.batches.map((batch) => (
                  <div key={batch.id} className="rounded-xl border border-[var(--zy-ink)]/10 px-4 py-3 text-sm">
                    <div className="flex items-center justify-between">
                      <span>批次 {batch.batch_no}</span>
                      <span className="flex items-center gap-2">
                        <RealityTag value={batch.reality} />
                        <span className="text-xs text-[var(--zy-ink)]/60">{statusText[batch.status] ?? batch.status}</span>
                      </span>
                    </div>
                    <div className="mt-2 text-xs text-[var(--zy-ink)]/60">
                      采收 {dateOnly(batch.harvest_date)} · 估产 {batch.est_yield_kg} kg · 等级 {batch.grade ?? "待检"}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Async>
        </Card>
      </div>

      <Card title="已有农场">
        <Async loading={farms.loading} error={farms.error}>
          <Table
            head={["农场", "农户", "面积", "状态", "建档时间"]}
            numericCols={[2]}
            rows={(farms.data ?? []).map((farm) => [
              farm.name,
              farm.farmer_name ?? farm.farmer_id,
              mu(farm.total_mu),
              statusText[farm.site_status] ?? farm.site_status,
              dateOnly(farm.created_at),
            ])}
          />
        </Async>
      </Card>
    </div>
  );
}