import { useEffect, useRef, useState } from "react";
import { api, Certificate, ComplianceResult, ComplianceViolation, Listing, SupplySku } from "../../shared/api";
import { Async, Button, Card, Empty, RealityTag, Table, Tag, useAsync } from "../../shared/ui";
import { statusText, yuan } from "../../shared/format";

const FARM_ID = "farm_li";

// 底线 2：这四项必须由人逐项确认，AI 只能建议
const CONFIRM_ITEMS = [
  { key: "price", label: "价格", hint: "报价与成本已核对" },
  { key: "stock", label: "库存", hint: "可售数量已确认" },
  { key: "qualification", label: "资质宣称", hint: "文案里的资质说法有证书支撑" },
  { key: "qc", label: "检测结论", hint: "糖度/果径等检测结论已核对" },
] as const;

const VIOLATION_LABEL: Record<string, string> = {
  absolute: "绝对化用语",
  efficacy: "功效宣称",
  qualification: "资质缺证书",
  confirmation: "缺人工确认",
};

export default function Listings() {
  const skus = useAsync(() => api.supplySkus("柑橘"), []);
  const listings = useAsync(() => api.listings(FARM_ID), []);
  const [selected, setSelected] = useState<string[]>([]);
  const [mode, setMode] = useState<"ai" | "rule">("rule");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<{ generated: number; skipped: number; items: Record<string, unknown>[] } | null>(null);
  const [detail, setDetail] = useState<Awaited<ReturnType<typeof api.listing>> | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [check, setCheck] = useState<ComplianceResult | null>(null);
  const [certificates, setCertificates] = useState<Certificate[]>([]);
  const [confirm, setConfirm] = useState<Record<string, boolean>>({});
  const [publishError, setPublishError] = useState<{ message: string; violations: ComplianceViolation[] } | null>(null);

  const initialized = useRef(false);

  useEffect(() => {
    if (skus.data && !initialized.current) {
      initialized.current = true;
      setSelected(skus.data.slice(0, 3).map((sku) => sku.id));
    }
  }, [skus.data]);

  const toggle = (id: string) => {
    setSelected((current) => (current.includes(id) ? current.filter((item) => item !== id) : [...current, id]));
  };

  const generate = async () => {
    setBusy(true);
    setMessage(null);
    try {
      const payload = await api.batchListings({ farm_id: FARM_ID, supply_sku_ids: selected, channel: "community", mode });
      setResult(payload);
      listings.reload();
    } catch (err) {
      setMessage((err as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const open = async (id: string) => {
    const data = await api.listing(id);
    setDetail(data);
    setConfirm({});
    setPublishError(null);
    setCheck(null);
    const text = [data.listing.title, data.content.text, ...data.content.points].filter(Boolean).join(" ");
    try {
      setCheck(await api.complianceCheck(text, FARM_ID));
      setCertificates(await api.certificates(FARM_ID));
    } catch {
      setCheck(null);
    }
  };

  const publish = async (id: string) => {
    setPublishError(null);
    try {
      await api.publish(id, confirm);
      listings.reload();
      if (detail) setDetail(await api.listing(detail.listing.id));
    } catch (err) {
      const payload = (err as Error & { payload?: { detail?: { violations?: ComplianceViolation[] } } }).payload;
      setPublishError({ message: (err as Error).message, violations: payload?.detail?.violations ?? [] });
    }
  };

  const allConfirmed = CONFIRM_ITEMS.every((item) => confirm[item.key]);

  return (
    <div className="space-y-6">
      <header>
        <p className="text-xs tracking-[0.3em] text-[var(--zy-amber)]">上架</p>
        <h1 className="mt-2 font-serif text-3xl text-[var(--zy-ink)]">一次选二十个，一起上架</h1>
        <p className="mt-2 text-sm text-[var(--zy-ink)]/55">
          AI 写的每句话都有出处；没有出处的数字，一句也出不来。
        </p>
      </header>

      <div className="grid gap-6 xl:grid-cols-[1fr_1.1fr]">
        <Card
          title="供给库匹配"
          extra={<span className="text-xs text-[var(--zy-ink)]/55">已选 {selected.length} / {skus.data?.length ?? 0}</span>}
        >
          <div className="mb-4 flex items-center gap-3">
            <span className="text-xs text-[var(--zy-ink)]/60">文案模式</span>
            <div className="flex overflow-hidden rounded-lg border border-[var(--zy-ink)]/15 text-xs">
              {(["rule", "ai"] as const).map((item) => (
                <button
                  key={item}
                  onClick={() => setMode(item)}
                  className={`px-3 py-1.5 ${mode === item ? "bg-[var(--zy-leaf)] text-white" : "text-[var(--zy-ink)]/60"}`}
                >
                  {item === "rule" ? "规则文案" : "AI 文案"}
                </button>
              ))}
            </div>
            {mode === "ai" && <Tag tone="amber">需要 .env 凭证</Tag>}
          </div>

          <Async loading={skus.loading} error={skus.error}>
            <div className="max-h-[420px] space-y-2 overflow-y-auto pr-1">
              {(skus.data ?? []).map((sku: SupplySku) => (
                <label
                  key={sku.id}
                  className={`flex cursor-pointer items-center justify-between rounded-xl border px-3 py-2 text-sm ${
                    selected.includes(sku.id)
                      ? "border-[var(--zy-leaf)]/40 bg-[var(--zy-leaf)]/5"
                      : "border-[var(--zy-ink)]/10"
                  }`}
                >
                  <span className="flex items-center gap-3">
                    <input type="checkbox" checked={selected.includes(sku.id)} onChange={() => toggle(sku.id)} />
                    <span>
                      {sku.name} · {sku.spec}
                    </span>
                  </span>
                  <span className="flex items-center gap-2 text-xs text-[var(--zy-ink)]/60">
                    ¥{yuan(sku.base_price_cent)}
                    <RealityTag value={sku.reality} />
                  </span>
                </label>
              ))}
            </div>
          </Async>

          <div className="mt-4 flex items-center gap-3">
            <Button onClick={generate} disabled={busy || selected.length === 0}>
              {busy ? "生成中…" : `批量生成（${selected.length}）`}
            </Button>
            <Button variant="ghost" onClick={() => setSelected((skus.data ?? []).map((sku) => sku.id))}>
              全选
            </Button>
          </div>

          {message && <div className="mt-3 rounded-lg bg-red-500/10 px-3 py-2 text-sm text-red-700">{message}</div>}
          {result && (
            <div className="mt-3 rounded-lg bg-[var(--zy-leaf)]/8 px-3 py-2 text-sm text-[var(--zy-leaf)]">
              生成 {result.generated} 个，跳过 {result.skipped} 个
            </div>
          )}
        </Card>

        <Card title="商品列表" extra={<span className="text-xs text-[var(--zy-ink)]/55">点击查看文案与出处</span>}>
          <Async loading={listings.loading} error={listings.error}>
            {listings.data && listings.data.length === 0 && <Empty text="还没有商品，先在左侧生成。" />}
            {listings.data && listings.data.length > 0 && (
              <Table
                head={["商品", "价格", "库存", "状态", ""]}
                numericCols={[1, 2]}
                rows={listings.data.map((listing: Listing) => [
                  listing.title,
                  `¥${yuan(listing.price_cent)}`,
                  listing.stock,
                  <Tag tone={listing.status === "published" ? "leaf" : "gray"}>
                    {statusText[listing.status] ?? listing.status}
                  </Tag>,
                  <button className="text-xs text-[var(--zy-leaf)] underline" onClick={() => open(listing.id)}>
                    查看
                  </button>,
                ])}
              />
            )}
          </Async>

          {detail && (
            <div className="mt-5 rounded-xl border border-[var(--zy-ink)]/10 bg-white/60 p-4">
              <div className="flex items-center justify-between">
                <span className="text-sm">{detail.listing.title}</span>
                <Tag tone={detail.content.source === "ai" ? "leaf" : "amber"}>
                  {detail.content.source === "ai" ? "AI 文案" : "规则文案"}
                </Tag>
              </div>
              <p className="mt-3 text-sm leading-6 text-[var(--zy-ink)]/80">{detail.content.text}</p>
              <div className="mt-3 flex flex-wrap gap-2">
                {detail.content.points.map((point) => (
                  <Tag key={point} tone="gray">
                    {point}
                  </Tag>
                ))}
              </div>
              <div className="mt-4 rounded-lg bg-[var(--zy-ink)]/4 px-3 py-2 text-xs text-[var(--zy-ink)]/60">
                槽位出处：{Object.entries(detail.slots).map(([key, value]) => `${key}=${value}`).join(" · ")}
              </div>

              {/* 底线 3：合规预检。没有证书的资质说法、绝对化用语、功效宣称，在这里就被拦住 */}
              {check && (
                <div
                  className={`mt-4 rounded-xl border px-3 py-3 ${
                    check.passed
                      ? "border-[var(--zy-leaf)]/30 bg-[var(--zy-leaf)]/6"
                      : "border-red-400/40 bg-red-500/6"
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-medium">
                      合规预检 · {check.passed ? "通过" : `${check.violations.length} 处不合规`}
                    </span>
                    <Tag tone={check.passed ? "leaf" : "amber"}>{check.passed ? "可上架" : "禁止上架"}</Tag>
                  </div>

                  {check.violations.length > 0 && (
                    <ul className="mt-2 space-y-1.5">
                      {check.violations.map((item, index) => (
                        <li key={`${item.kind}-${item.term}-${index}`} className="text-xs leading-5 text-red-800">
                          <span className="mr-1 rounded bg-red-500/12 px-1.5 py-0.5 text-[10px]">
                            {VIOLATION_LABEL[item.kind] ?? item.kind}
                          </span>
                          {item.message}
                        </li>
                      ))}
                    </ul>
                  )}

                  {check.matched_certificates.length > 0 && (
                    <div className="mt-2 text-xs leading-5 text-[var(--zy-ink)]/70">
                      已用有效证书豁免：
                      {check.matched_certificates
                        .map((cert) => `${cert.term}（${cert.cert_no ?? "无编号"}，至 ${cert.valid_to}）`)
                        .join("；")}
                    </div>
                  )}

                  <div className="mt-2 text-[11px] text-[var(--zy-ink)]/50">
                    农场现有证书：
                    {certificates.length === 0
                      ? "无（涉及有机/绿色/地理标志/无农残的说法都会被拦下）"
                      : certificates
                          .map((cert) => `${cert.cert_label ?? cert.cert_type}${cert.is_valid_now ? "有效" : "已过期"}`)
                          .join(" · ")}
                  </div>
                </div>
              )}

              {/* 底线 2：四项人工确认。AI 只能建议，不能代填 */}
              <div className="mt-4 rounded-xl border border-[var(--zy-ink)]/10 px-3 py-3">
                <div className="text-xs font-medium text-[var(--zy-ink)]/70">
                  上架前逐项确认（AI 不能代填）
                </div>
                <div className="mt-2 grid gap-2 sm:grid-cols-2">
                  {CONFIRM_ITEMS.map((item) => (
                    <label key={item.key} className="flex cursor-pointer items-start gap-2 text-xs leading-5">
                      <input
                        type="checkbox"
                        className="mt-0.5"
                        checked={confirm[item.key] === true}
                        onChange={(event) =>
                          setConfirm((current) => ({ ...current, [item.key]: event.target.checked }))
                        }
                      />
                      <span>
                        <span className="text-[var(--zy-ink)]/80">{item.label}</span>
                        <span className="ml-1 text-[var(--zy-ink)]/45">{item.hint}</span>
                      </span>
                    </label>
                  ))}
                </div>
              </div>

              {publishError && (
                <div className="mt-3 rounded-lg bg-red-500/10 px-3 py-2 text-xs leading-5 text-red-800">
                  <div className="font-medium">{publishError.message}</div>
                  {publishError.violations.length > 0 && (
                    <ul className="mt-1 list-disc pl-4">
                      {publishError.violations.map((item, index) => (
                        <li key={`${item.term}-${index}`}>{item.message}</li>
                      ))}
                    </ul>
                  )}
                </div>
              )}

              <div className="mt-4 flex flex-wrap items-center gap-2">
                <Button
                  onClick={() => publish(detail.listing.id)}
                  disabled={detail.listing.status === "published" || !allConfirmed || check?.passed === false}
                >
                  {detail.listing.status === "published" ? "已上架" : "发布上架"}
                </Button>
                {!allConfirmed && detail.listing.status !== "published" && (
                  <span className="text-xs text-[var(--zy-ink)]/45">四项确认未完成</span>
                )}
                <Button variant="ghost" onClick={() => setDetail(null)}>
                  收起
                </Button>
              </div>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}