import { useState } from "react";
import { api } from "../../shared/api";
import { Button, Card, Empty, RealityTag, Stat, Table, inputClass } from "../../shared/ui";
import { qcItemText } from "../../shared/format";

const SAMPLE_CODE = "TR-DEMO0001";

export default function Trace() {
  const [code, setCode] = useState("");
  const [data, setData] = useState<Record<string, unknown> | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const query = async (value?: string) => {
    const target = (value ?? code).trim();
    if (!target) {
      setError("请输入溯源码");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      setData(await api.trace(target));
    } catch (err) {
      setData(null);
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <header>
        <p className="text-xs tracking-[0.3em] text-[var(--zy-amber)]">溯源</p>
        <h1 className="mt-2 font-serif text-3xl text-[var(--zy-ink)]">扫一下，看到这一箱的前半生</h1>
        <p className="mt-2 text-sm text-[var(--zy-ink)]/60">
          只展示白名单字段：批次、采收日、分级、检测项、物流状态。地块坐标与农户电话不外露。
        </p>
      </header>

      <Card>
        <div className="flex flex-wrap gap-3">
          <input
            className={`${inputClass} max-w-md`}
            value={code}
            onChange={(event) => setCode(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter") query();
            }}
            placeholder="输入溯源码，如 TR-DEMO0001"
          />
          <Button onClick={() => query()} disabled={busy}>
            {busy ? "查询中…" : "查询"}
          </Button>
          <Button
            variant="ghost"
            onClick={() => {
              setCode(SAMPLE_CODE);
              query(SAMPLE_CODE);
            }}
          >
            用示例码试试
          </Button>
        </div>
        {error && <div className="mt-3 rounded-lg bg-red-500/10 px-3 py-2 text-sm text-red-700">{error}</div>}
      </Card>

      {!data && !error && (
        <Card>
          <Empty text="输入溯源码后点击查询。结果会显示批次、采收日、分级、检测项与物流状态。" />
        </Card>
      )}

      {data && (
        <>
          <div className="grid gap-3 sm:grid-cols-4">
            <Stat label="批次" value={String(data.batch_no)} />
            <Stat label="采收日" value={String(data.harvest_date ?? "—")} />
            <Stat label="分级" value={String(data.grade ?? "待检")} />
            <Stat label="被查询" value={`${data.verify_count} 次`} hint="溯源码访问计数" />
          </div>

          <Card title="品控检测项" extra={<RealityTag value="real" />}>
            <Table
              head={["检测项", "实测值", "标准", "等级"]}
              numericCols={[1, 2]}
              rows={(data.qc_items as Record<string, unknown>[]).map((item) => [
                qcItemText[String(item.item)] ?? String(item.item),
                String(item.value),
                String(item.std),
                String(item.grade),
              ])}
            />
          </Card>

          <Card title="流转">
            <div className="grid gap-3 sm:grid-cols-3 text-sm">
              <div className="rounded-xl bg-white/60 px-4 py-3">
                <div className="text-xs text-[var(--zy-ink)]/60">产地</div>
                <div className="mt-1">{String(data.origin_region_name)}</div>
              </div>
              <div className="rounded-xl bg-white/60 px-4 py-3">
                <div className="text-xs text-[var(--zy-ink)]/60">物流状态</div>
                <div className="mt-1">{String(data.logistics_status ?? "未发货")}</div>
              </div>
              <div className="rounded-xl bg-white/60 px-4 py-3">
                <div className="text-xs text-[var(--zy-ink)]/60">数据口径</div>
                <div className="mt-1">气象真实 · 推算式 · 演示批次</div>
              </div>
            </div>
          </Card>
        </>
      )}
    </div>
  );
}