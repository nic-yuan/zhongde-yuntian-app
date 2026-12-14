import { useState } from "react";
import { api, OrderRow } from "../../shared/api";
import { Async, Button, Card, Stat, Table, Tag, useAsync } from "../../shared/ui";
import { conclusionText, dt, statusText, yuan } from "../../shared/format";

export default function Fulfillment() {
  const board = useAsync(() => api.board(), []);
  const orders = useAsync(() => api.orders(), []);
  const [diagnosis, setDiagnosis] = useState<{ orderId: string; conclusion: string; reasons: string[] } | null>(null);
  const [busy, setBusy] = useState<string | null>(null);

  const diagnose = async (orderId: string) => {
    setBusy(orderId);
    try {
      const result = await api.diagnose(orderId);
      setDiagnosis({ orderId, conclusion: result.conclusion, reasons: result.reasons });
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="space-y-6">
      <header>
        <p className="text-xs tracking-[0.3em] text-[var(--zy-amber)]">履约</p>
        <h1 className="mt-2 font-serif text-3xl text-[var(--zy-ink)]">平台兜底的不是口号，是这条能查到底的链路</h1>
        <p className="mt-2 text-sm text-[var(--zy-ink)]/55">
          承诺时效按运输方式定，延误事实按时间戳判，归因从最上游开始找。
        </p>
      </header>

      <Async loading={board.loading} error={board.error}>
        {board.data && (
          <div className="grid gap-3 sm:grid-cols-3 lg:grid-cols-6">
            <Stat label="订单总数" value={board.data.orders_total} />
            <Stat label="在途" value={board.data.orders_in_flight} />
            <Stat label="待分拣" value={board.data.pending_pick} />
            <Stat label="延误" value={board.data.delayed} />
            <Stat label="售后" value={board.data.after_sales} />
            <Stat label="已发布商品" value={board.data.listings_published} />
          </div>
        )}
      </Async>

      <Card title="订单与履约">
        <Async loading={orders.loading} error={orders.error}>
          <Table
            head={["订单", "买家", "金额", "订单状态", "履约状态", "承诺到货", "操作"]}
            numericCols={[2]}
            rows={(orders.data ?? []).map((order: OrderRow) => [
              order.id,
              order.buyer_masked,
              `¥${yuan(order.amount_cent)}`,
              <Tag tone={order.status === "after_sale" ? "red" : "gray"}>{statusText[order.status] ?? order.status}</Tag>,
              <Tag tone={order.fulfillment_status === "delayed" ? "red" : "leaf"}>
                {statusText[order.fulfillment_status ?? ""] ?? "—"}
              </Tag>,
              dt(order.promised_at),
              order.status === "after_sale" ? (
                <Button variant="ghost" onClick={() => diagnose(order.id)}>
                  {busy === order.id ? "归因中…" : "售后归因"}
                </Button>
              ) : (
                <span className="text-xs text-[var(--zy-ink)]/45">—</span>
              ),
            ])}
          />
        </Async>
      </Card>

      {diagnosis && (
        <Card title="归因结论" extra={<Tag tone={diagnosis.conclusion === "logistics" ? "amber" : "leaf"}>{conclusionText[diagnosis.conclusion] ?? diagnosis.conclusion}</Tag>}>
          <div className="text-sm text-[var(--zy-ink)]/70">
            订单 {diagnosis.orderId}：{diagnosis.reasons.join("；")}
          </div>
          <div className="mt-3 rounded-lg bg-[var(--zy-ink)]/4 px-3 py-2 text-xs text-[var(--zy-ink)]/60">
            结论由规则算出，可复算；AI 只负责把结论翻译成人话，不参与判断。
          </div>
        </Card>
      )}
    </div>
  );
}