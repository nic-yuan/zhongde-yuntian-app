import { api, OrderRow } from "../../shared/api";
import { Async, Card, Stat, Table, Tag, useAsync } from "../../shared/ui";
import { dt, statusText, yuan } from "../../shared/format";

export default function OpsDispatch() {
  const board = useAsync(() => api.board(), []);
  const orders = useAsync(() => api.orders(), []);

  const delayed = (orders.data ?? []).filter((order) => order.fulfillment_status === "delayed");

  return (
    <div className="space-y-6">
      <header>
        <p className="text-xs tracking-[0.3em] text-[var(--zy-amber)]">平台 · 履约</p>
        <h1 className="mt-2 font-serif text-3xl text-[var(--zy-ink)]">履约调度</h1>
        <p className="mt-2 text-sm text-[var(--zy-ink)]/55">
          分拣、发货、到货、售后，一条链路；延误原因用规则判定，不靠感觉。
        </p>
      </header>

      <Async loading={board.loading} error={board.error}>
        {board.data && (
          <div className="grid gap-3 sm:grid-cols-3 lg:grid-cols-6">
            <Stat label="订单" value={board.data.orders_total} />
            <Stat label="在途" value={board.data.orders_in_flight} />
            <Stat label="待分拣" value={board.data.pending_pick} />
            <Stat label="延误" value={board.data.delayed} hint="需要今天跟进" />
            <Stat label="售后" value={board.data.after_sales} />
            <Stat label="品控记录" value={board.data.qc_events} />
          </div>
        )}
      </Async>

      {delayed.length > 0 && (
        <Card title="延误预警">
          <div className="space-y-2">
            {delayed.map((order) => (
              <div key={order.id} className="flex items-center justify-between rounded-xl border border-red-500/20 bg-red-500/5 px-4 py-3 text-sm">
                <span>
                  {order.id} · 承诺 {dt(order.promised_at)} · 实际 {dt(order.arrive_at)}
                </span>
                <Tag tone="red">{order.delay_reason ?? "延误"}</Tag>
              </div>
            ))}
          </div>
        </Card>
      )}

      <Card title="全部订单">
        <Async loading={orders.loading} error={orders.error}>
          <Table
            head={["订单", "商品", "买家", "金额", "状态", "履约", "承诺到货"]}
            numericCols={[3]}
            rows={(orders.data ?? []).map((order: OrderRow) => [
              order.id,
              order.listing_id,
              order.buyer_masked,
              `¥${yuan(order.amount_cent)}`,
              <Tag tone="gray">{statusText[order.status] ?? order.status}</Tag>,
              <Tag tone={order.fulfillment_status === "delayed" ? "red" : "leaf"}>
                {statusText[order.fulfillment_status ?? ""] ?? "—"}
              </Tag>,
              dt(order.promised_at),
            ])}
          />
        </Async>
      </Card>
    </div>
  );
}