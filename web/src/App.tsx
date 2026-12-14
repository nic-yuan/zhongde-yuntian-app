import { ComponentType, useState } from "react";
import Dashboard from "./apps/farmer/Dashboard";
import FarmProfile from "./apps/farmer/FarmProfile";
import FarmLogPage from "./apps/farmer/FarmLog";
import FarmSite from "./apps/farmer/FarmSite";
import Listings from "./apps/farmer/Listings";
import ContentStudio from "./apps/farmer/ContentStudio";
import Fulfillment from "./apps/farmer/Fulfillment";
import Trace from "./apps/farmer/Trace";
import SupplyLibrary from "./apps/platform/SupplyLibrary";
import QcDesk from "./apps/platform/QcDesk";
import OpsDispatch from "./apps/platform/OpsDispatch";
import Farmers from "./apps/platform/Farmers";
import { Tag } from "./shared/ui";

type Role = "farmer" | "platform";

const PAGES: Record<string, ComponentType> = {
  dashboard: Dashboard,
  farm: FarmProfile,
  farmlog: FarmLogPage,
  site: FarmSite,
  listings: Listings,
  content: ContentStudio,
  fulfillment: Fulfillment,
  trace: Trace,
  supply: SupplyLibrary,
  qc: QcDesk,
  dispatch: OpsDispatch,
  farmers: Farmers,
};

const ROLES: Record<Role, { label: string; pages: { key: string; label: string; hint: string }[] }> = {
  farmer: {
    label: "新农人",
    pages: [
      { key: "dashboard", label: "今日经营", hint: "该做什么" },
      { key: "farm", label: "我的农场", hint: "建档与积温" },
      { key: "farmlog", label: "农事记录", hint: "拍照留痕" },
      { key: "site", label: "农场主页", hint: "模板上线" },
      { key: "listings", label: "商品上架", hint: "批量生成" },
      { key: "content", label: "内容工坊", hint: "七天选题" },
      { key: "fulfillment", label: "履约看板", hint: "订单与售后" },
      { key: "trace", label: "溯源查询", hint: "一箱的来路" },
    ],
  },
  platform: {
    label: "平台运营",
    pages: [
      { key: "supply", label: "供给库", hint: "SKU 与基准价" },
      { key: "qc", label: "品控台", hint: "分级判定" },
      { key: "dispatch", label: "履约调度", hint: "延误与在途" },
      { key: "farmers", label: "新农人", hint: "农场清单" },
    ],
  },
};

export default function App() {
  const [role, setRole] = useState<Role>("farmer");
  const [page, setPage] = useState("dashboard");
  const Page = PAGES[page] ?? Dashboard;

  const switchRole = (next: Role) => {
    setRole(next);
    setPage(ROLES[next].pages[0].key);
  };

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-20 border-b border-[var(--zy-ink)]/10 bg-[var(--zy-paper)]/95 backdrop-blur">
        <div className="mx-auto flex max-w-[1400px] flex-wrap items-center justify-between gap-4 px-6 py-3">
          <div className="flex items-baseline gap-3">
            <span className="text-xs tracking-[0.3em] text-[var(--zy-amber)]">众得云田</span>
            <span className="font-serif text-lg text-[var(--zy-leaf)]">新农人智营台</span>
          </div>

          <div className="flex items-center gap-3">
            <Tag tone="gray">气象真实 · 积温推算 · 订单演示</Tag>
            <div className="flex overflow-hidden rounded-lg border border-[var(--zy-ink)]/15 text-xs">
              {(Object.keys(ROLES) as Role[]).map((key) => (
                <button
                  key={key}
                  onClick={() => switchRole(key)}
                  className={`px-3 py-1.5 ${role === key ? "bg-[var(--zy-leaf)] text-white" : "text-[var(--zy-ink)]/60"}`}
                >
                  {ROLES[key].label}
                </button>
              ))}
            </div>
          </div>
        </div>
      </header>

      <div className="mx-auto flex max-w-[1400px] gap-8 px-6 py-8">
        <aside className="hidden w-56 shrink-0 lg:block">
          <nav className="space-y-1">
            {ROLES[role].pages.map((item) => (
              <button
                key={item.key}
                onClick={() => setPage(item.key)}
                className={`w-full rounded-xl px-4 py-3 text-left transition ${
                  page === item.key
                    ? "bg-[var(--zy-leaf)] text-white"
                    : "text-[var(--zy-ink)]/70 hover:bg-[var(--zy-ink)]/5"
                }`}
              >
                <div className="text-sm">{item.label}</div>
                <div className={`mt-0.5 text-xs ${page === item.key ? "text-white/75" : "text-[var(--zy-ink)]/60"}`}>
                  {item.hint}
                </div>
              </button>
            ))}
          </nav>

          <div className="mt-6 rounded-xl border border-[var(--zy-ink)]/10 px-4 py-3 text-xs leading-5 text-[var(--zy-ink)]/60">
            确定性主干负责算，
            <br />
            AI 只负责把结果说清楚。
          </div>
        </aside>

        <div className="min-w-0 flex-1">
          <div className="mb-6 flex gap-2 overflow-x-auto lg:hidden">
            {ROLES[role].pages.map((item) => (
              <button
                key={item.key}
                onClick={() => setPage(item.key)}
                className={`whitespace-nowrap rounded-full px-3 py-1.5 text-xs ${
                  page === item.key ? "bg-[var(--zy-leaf)] text-white" : "border border-[var(--zy-ink)]/15"
                }`}
              >
                {item.label}
              </button>
            ))}
          </div>
          <Page />
        </div>
      </div>

      <footer className="mx-auto max-w-[1400px] px-6 pb-10 text-xs text-[var(--zy-ink)]/45">
        众得云田 · 新农人智营台 · 2026-12-12 路演演示版
      </footer>
    </div>
  );
}