import { api } from "../../shared/api";
import { Async, Card, Stat, Table, Tag, useAsync } from "../../shared/ui";
import { dateOnly, mu, statusText } from "../../shared/format";

export default function Farmers() {
  const farms = useAsync(() => api.farmList(), []);
  const rows = farms.data ?? [];
  const online = rows.filter((farm) => farm.site_status === "online").length;
  const totalMu = rows.reduce((sum, farm) => sum + farm.total_mu, 0);

  return (
    <div className="space-y-6">
      <header>
        <p className="text-xs tracking-[0.3em] text-[var(--zy-amber)]">平台 · 新农人</p>
        <h1 className="mt-2 font-serif text-3xl text-[var(--zy-ink)]">新农人与农场</h1>
        <p className="mt-2 text-sm text-[var(--zy-ink)]/55">
          平台掌握的是供给、品控与履约；新农人掌握的是产地与经营。两边同一份数据。
        </p>
      </header>

      <Async loading={farms.loading} error={farms.error}>
        <div className="grid gap-3 sm:grid-cols-3">
          <Stat label="农场数" value={rows.length} />
          <Stat label="已上线" value={online} />
          <Stat label="覆盖面积" value={mu(totalMu)} />
        </div>

        <Card title="农场清单">
          <Table
            head={["农场", "农户", "面积", "主页状态", "建档时间"]}
            numericCols={[2]}
            rows={rows.map((farm) => [
              farm.name,
              farm.farmer_name ?? farm.farmer_id,
              mu(farm.total_mu),
              <Tag tone={farm.site_status === "online" ? "leaf" : "gray"}>
                {statusText[farm.site_status] ?? farm.site_status}
              </Tag>,
              dateOnly(farm.created_at),
            ])}
          />
        </Card>
      </Async>
    </div>
  );
}