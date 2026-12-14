import { api } from "../../shared/api";
import { Async, Card, Empty, Tag, useAsync } from "../../shared/ui";
import { taskTypeText } from "../../shared/format";

const FARMER_ID = "farmer_li";

const TIERS = [
  { min: 150, label: "高", tone: "red" as const, bar: "bg-red-500/70" },
  { min: 80, label: "中", tone: "amber" as const, bar: "bg-[var(--zy-amber)]/80" },
  { min: 0, label: "低", tone: "gray" as const, bar: "bg-[var(--zy-ink)]/30" },
];

function tierOf(priority: number) {
  return TIERS.find((tier) => priority >= tier.min) ?? TIERS[TIERS.length - 1];
}

export default function Dashboard() {
  const { data, error, loading } = useAsync(() => api.tasks(FARMER_ID), []);
  const tasks = data?.tasks ?? [];
  const maxPriority = Math.max(...tasks.map((task) => task.priority), 1);

  return (
    <div className="space-y-6">
      <header>
        <p className="text-xs tracking-[0.3em] text-[var(--zy-amber)]">今日经营</p>
        <h1 className="mt-2 font-serif text-3xl text-[var(--zy-ink)]">李响，今天有 {tasks.length} 件事</h1>
        <p className="mt-2 text-sm text-[var(--zy-ink)]/65">
          顺序由规则算出，不看心情，也不看模型脸色。
        </p>
      </header>

      <Async loading={loading} error={error}>
        {data && tasks.length === 0 && <Empty text="今天没有待办，去果园转转。" />}
        <div className="space-y-3">
          {tasks.map((task, index) => {
            const tier = tierOf(task.priority);
            return (
              <Card key={task.id}>
                <div className="flex items-center justify-between gap-4">
                  <div className="flex items-center gap-3">
                    <span className="grid h-8 w-8 shrink-0 place-items-center rounded-lg bg-[var(--zy-leaf)]/10 font-serif text-lg text-[var(--zy-leaf)]">
                      {index + 1}
                    </span>
                    <div>
                      <div className="text-sm text-[var(--zy-ink)]">{task.title}</div>
                      <div className="mt-1 text-xs text-[var(--zy-ink)]/60">
                        {taskTypeText[task.type] ?? task.type} · 紧急度 {tier.label} · 分值 {task.priority}
                      </div>
                    </div>
                  </div>
                  <Tag tone={tier.tone}>{tier.label}</Tag>
                </div>
                <div className="mt-3 flex items-center gap-3">
                  <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-[var(--zy-ink)]/8">
                    <div
                      className={`h-full rounded-full ${tier.bar}`}
                      style={{ width: `${(task.priority / maxPriority) * 100}%` }}
                    />
                  </div>
                  <span className="w-10 text-right text-xs tabular-nums text-[var(--zy-ink)]/55">
                    {Math.round((task.priority / maxPriority) * 100)}%
                  </span>
                </div>
              </Card>
            );
          })}
        </div>
      </Async>
    </div>
  );
}