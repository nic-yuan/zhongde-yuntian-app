import { useState } from "react";
import { api, SupplySku } from "../../shared/api";
import { Async, Card, RealityTag, Stat, Table, Tag, useAsync } from "../../shared/ui";
import { yuan } from "../../shared/format";

const CATEGORIES = ["柑橘", "叶菜", "禽蛋"];

export default function SupplyLibrary() {
  const [category, setCategory] = useState<string>("柑橘");
  const skus = useAsync(() => api.supplySkus(category), [category]);
  const rows = skus.data ?? [];
  const avg = rows.length ? Math.round(rows.reduce((sum, item) => sum + item.base_price_cent, 0) / rows.length) : 0;

  return (
    <div className="space-y-6">
      <header>
        <p className="text-xs tracking-[0.3em] text-[var(--zy-amber)]">平台 · 供给</p>
        <h1 className="mt-2 font-serif text-3xl text-[var(--zy-ink)]">供给库</h1>
        <p className="mt-2 text-sm text-[var(--zy-ink)]/55">新农人上架时从这里取货与基准价，前台后台同一份数据。</p>
      </header>

      <div className="flex gap-2">
        {CATEGORIES.map((item) => (
          <button
            key={item}
            onClick={() => setCategory(item)}
            className={`rounded-full px-4 py-1.5 text-sm ${
              category === item ? "bg-[var(--zy-leaf)] text-white" : "border border-[var(--zy-ink)]/15 text-[var(--zy-ink)]/60"
            }`}
          >
            {item}
          </button>
        ))}
      </div>

      <Async loading={skus.loading} error={skus.error}>
        <div className="grid gap-3 sm:grid-cols-3">
          <Stat label="在库 SKU" value={rows.length} />
          <Stat label="平均基准价" value={`¥${yuan(avg)}`} hint="以供给库标价为准" />
          <Stat label="价格系数" value="A 1.0 / B 0.85 / C 0.70" hint="等级系数在规则表中" />
        </div>

        <Card title="SKU 明细" extra={<RealityTag value="simulated" />}>
          <Table
            head={["名称", "规格", "基准价", "等级标准", "冷链"]}
            numericCols={[2]}
            rows={rows.map((sku: SupplySku) => [
              sku.name,
              sku.spec,
              `¥${yuan(sku.base_price_cent)}`,
              <Tag tone="gray">{sku.grade_std}</Tag>,
              sku.cold_chain ? <Tag tone="amber">冷链</Tag> : <span className="text-xs text-[var(--zy-ink)]/55">常规</span>,
            ])}
          />
        </Card>
      </Async>
    </div>
  );
}