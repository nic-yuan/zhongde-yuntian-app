import { useState } from "react";
import { api } from "../../shared/api";
import { Async, Card, Tag, useAsync } from "../../shared/ui";
import { dateOnly, mu } from "../../shared/format";

const FARM_ID = "farm_li";

const TEMPLATES = [
  { id: "tpl-orchard-classic", name: "果园经典版", desc: "地块 + 批次 + 溯源，适合单一果园" },
  { id: "tpl-family-story", name: "家庭农场版", desc: "人物 + 故事 + 产品，适合返乡创业" },
  { id: "tpl-coop-scale", name: "合作社规模型", desc: "多地块 + 品控 + 批量，适合合作社" },
];

const BLOCKS = [
  { key: "hero", name: "农场头图", required: true },
  { key: "plots", name: "地块展示", required: true },
  { key: "batch", name: "本季批次", required: false },
  { key: "trace", name: "溯源入口", required: false },
  { key: "contact", name: "联系方式", required: false },
];

export default function FarmSite() {
  const detail = useAsync(() => api.farm(FARM_ID), []);
  const [template, setTemplate] = useState(TEMPLATES[0].id);
  const [enabled, setEnabled] = useState<string[]>(["hero", "plots", "batch", "trace"]);

  const toggle = (key: string) => {
    const block = BLOCKS.find((item) => item.key === key);
    if (block?.required) return;
    setEnabled((current) => (current.includes(key) ? current.filter((item) => item !== key) : [...current, key]));
  };

  return (
    <div className="space-y-6">
      <header>
        <p className="text-xs tracking-[0.3em] text-[var(--zy-amber)]">农场主页</p>
        <h1 className="mt-2 font-serif text-3xl text-[var(--zy-ink)]">选一个模板，五分钟上线</h1>
        <p className="mt-2 text-sm text-[var(--zy-ink)]/55">
          我们不做拖拽引擎。拖拽解决不了没内容的问题，模板 + 区块开关可以。
        </p>
      </header>

      <div className="grid gap-6 xl:grid-cols-[1fr_1fr]">
        <div className="space-y-6">
          <Card title="场景模板">
            <div className="space-y-2">
              {TEMPLATES.map((item) => (
                <button
                  key={item.id}
                  onClick={() => setTemplate(item.id)}
                  className={`w-full rounded-xl border px-4 py-3 text-left ${
                    template === item.id ? "border-[var(--zy-leaf)]/50 bg-[var(--zy-leaf)]/5" : "border-[var(--zy-ink)]/10"
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="text-sm">{item.name}</span>
                    {template === item.id && <Tag>已选</Tag>}
                  </div>
                  <div className="mt-1 text-xs text-[var(--zy-ink)]/60">{item.desc}</div>
                </button>
              ))}
            </div>
          </Card>

          <Card title="展示区块">
            <div className="space-y-2">
              {BLOCKS.map((block) => (
                <label key={block.key} className="flex items-center justify-between rounded-lg px-2 py-2 text-sm">
                  <span className="flex items-center gap-3">
                    <input
                      type="checkbox"
                      checked={enabled.includes(block.key)}
                      disabled={block.required}
                      onChange={() => toggle(block.key)}
                    />
                    {block.name}
                  </span>
                  {block.required && <span className="text-xs text-[var(--zy-ink)]/55">必选</span>}
                </label>
              ))}
            </div>
          </Card>
        </div>

        <Card title="手机端预览" extra={<span className="text-xs text-[var(--zy-ink)]/55">静态快照思路</span>}>
          <Async loading={detail.loading} error={detail.error}>
            {detail.data && (
              <div className="mx-auto w-[320px] rounded-[28px] border-4 border-[var(--zy-ink)]/15 bg-[var(--zy-paper)] p-4">
                {enabled.includes("hero") && (
                  <div className="rounded-xl bg-[var(--zy-leaf)] px-4 py-8 text-white">
                    <div className="text-xs opacity-70">数字农场</div>
                    <div className="mt-2 font-serif text-xl">{detail.data.farm.name}</div>
                    <div className="mt-3 text-xs opacity-80">
                      {mu(detail.data.farm.total_mu)} · {detail.data.farm.region_code}
                    </div>
                  </div>
                )}

                {enabled.includes("plots") && (
                  <div className="mt-3 rounded-xl bg-white px-4 py-3">
                    <div className="text-xs text-[var(--zy-ink)]/55">地块</div>
                    {detail.data.plots.map((plot) => (
                      <div key={plot.id} className="mt-2 text-sm">
                        {plot.name} · {mu(plot.area_mu)}
                      </div>
                    ))}
                  </div>
                )}

                {enabled.includes("batch") &&
                  detail.data.batches.map((batch) => (
                    <div key={batch.id} className="mt-3 rounded-xl bg-white px-4 py-3 text-sm">
                      <div className="text-xs text-[var(--zy-ink)]/55">本季批次</div>
                      <div className="mt-1">{batch.batch_no}</div>
                      <div className="mt-1 text-xs text-[var(--zy-ink)]/60">
                        采收 {dateOnly(batch.harvest_date)} · 估产 {batch.est_yield_kg} kg
                      </div>
                    </div>
                  ))}

                {enabled.includes("trace") && (
                  <div className="mt-3 rounded-xl bg-[var(--zy-amber)]/10 px-4 py-3 text-sm text-[var(--zy-amber)]">
                    扫码看这一箱的来路 →
                  </div>
                )}

                {enabled.includes("contact") && (
                  <div className="mt-3 rounded-xl bg-white px-4 py-3 text-sm">李响 · 138****0000</div>
                )}

                <div className="mt-4 text-center text-[10px] text-[var(--zy-ink)]/45">众得云田 · 演示快照</div>
              </div>
            )}
          </Async>
        </Card>
      </div>
    </div>
  );
}