import { useState } from "react";
import { api } from "../../shared/api";
import { Button, Card, Field, Table, Tag, inputClass } from "../../shared/ui";
import { QcItem } from "../../shared/types";
import { qcItemText } from "../../shared/format";

const PRESETS: Record<string, { item: string; label: string; value: number }[]> = {
  柑橘: [
    { item: "sugar_brix", label: "糖度 °Bx", value: 12.6 },
    { item: "fruit_diameter_mm", label: "果径 mm", value: 72 },
    { item: "defect_ratio", label: "缺陷率", value: 0.02 },
  ],
  叶菜: [
    { item: "leaf_width_mm", label: "叶宽 mm", value: 20 },
    { item: "defect_ratio", label: "缺陷率", value: 0.03 },
    { item: "yellow_leaf_ratio", label: "黄叶率", value: 0.02 },
  ],
  禽蛋: [
    { item: "egg_weight_g", label: "蛋重 g", value: 58 },
    { item: "crack_ratio", label: "破损率", value: 0.01 },
  ],
};

export default function QcDesk() {
  const [category, setCategory] = useState("柑橘");
  const [values, setValues] = useState<Record<string, string>>(
    Object.fromEntries(PRESETS["柑橘"].map((item) => [item.item, String(item.value)])),
  );
  const [result, setResult] = useState<{ grade: string; items: QcItem[]; reject_reasons: string[] } | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  const switchCategory = (next: string) => {
    setCategory(next);
    setValues(Object.fromEntries(PRESETS[next].map((item) => [item.item, String(item.value)])));
    setResult(null);
    setMessage(null);
  };

  const submit = async () => {
    setBusy(true);
    setMessage(null);
    try {
      const payload = await api.qcInspect({
        category,
        batch_id: null,
        measurements: Object.fromEntries(Object.entries(values).map(([key, value]) => [key, Number(value)])),
      });
      setResult(payload);
    } catch (err) {
      setResult(null);
      setMessage((err as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <header>
        <p className="text-xs tracking-[0.3em] text-[var(--zy-amber)]">平台 · 品控</p>
        <h1 className="mt-2 font-serif text-3xl text-[var(--zy-ink)]">品控台</h1>
        <p className="mt-2 text-sm text-[var(--zy-ink)]/55">
          缺一项就不出等级。宁可退回，也不按半份数据猜一个等级。
        </p>
      </header>

      <div className="grid gap-6 lg:grid-cols-[1fr_1fr]">
        <Card title="检测录入">
          <div className="mb-4 flex gap-2">
            {Object.keys(PRESETS).map((item) => (
              <button
                key={item}
                onClick={() => switchCategory(item)}
                className={`rounded-full px-3 py-1 text-xs ${
                  category === item ? "bg-[var(--zy-leaf)] text-white" : "border border-[var(--zy-ink)]/15"
                }`}
              >
                {item}
              </button>
            ))}
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            {PRESETS[category].map((item) => (
              <Field key={item.item} label={item.label}>
                <input
                  className={inputClass}
                  value={values[item.item] ?? ""}
                  onChange={(e) => setValues({ ...values, [item.item]: e.target.value })}
                />
              </Field>
            ))}
          </div>

          <div className="mt-5">
            <Button onClick={submit} disabled={busy}>
              {busy ? "判定中…" : "出等级"}
            </Button>
          </div>
          {message && <div className="mt-3 rounded-lg bg-red-500/10 px-3 py-2 text-sm text-red-700">{message}</div>}
        </Card>

        <Card title="判定结果">
          {!result && <div className="py-10 text-center text-sm text-[var(--zy-ink)]/55">录入检测值后出等级</div>}
          {result && (
            <div className="space-y-4">
              <div className="flex items-center gap-3">
                <span className="font-serif text-4xl text-[var(--zy-leaf)]">{result.grade}</span>
                <Tag tone={result.grade === "reject" ? "red" : result.grade === "A" ? "leaf" : "amber"}>
                  {result.grade === "reject" ? "拒收" : "通过"}
                </Tag>
              </div>
              <Table
                head={["检测项", "实测", "标准", "等级"]}
                numericCols={[1, 2]}
                rows={result.items.map((item) => [qcItemText[item.item] ?? item.item, item.value, item.std, item.grade])}
              />
              {result.reject_reasons.length > 0 && (
                <div className="rounded-lg bg-red-500/10 px-3 py-2 text-sm text-red-700">
                  {result.reject_reasons.join("；")}
                </div>
              )}
              <div className="text-xs text-[var(--zy-ink)]/55">
                阈值来自规则表，属于暂行参数，替换参数不需要改代码。
              </div>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}