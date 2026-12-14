import { api } from "../../shared/api";
import { Async, Card, Tag, useAsync } from "../../shared/ui";

const FARM_ID = "farm_li";


export default function ContentStudio() {
  const plan = useAsync(() => api.contentPlan(FARM_ID), []);
  const items = plan.data?.items ?? [];

  return (
    <div className="space-y-6">
      <header>
        <p className="text-xs tracking-[0.3em] text-[var(--zy-amber)]">起号</p>
        <h1 className="mt-2 font-serif text-3xl text-[var(--zy-ink)]">一周的内容，先有骨架再说话</h1>
        <p className="mt-2 text-sm text-[var(--zy-ink)]/55">
          选题来自节气与批次状态，不是热点猜测。需要润色时再交给 AI，骨架始终可复算。
        </p>
      </header>

      <Card
        title={plan.data ? `${plan.data.farm_name} · 七天内容包` : "七天内容包"}
        extra={plan.data && <Tag tone="amber">{plan.data.notice}</Tag>}
      >
        <Async loading={plan.loading} error={plan.error}>
          <div className="grid gap-4 md:grid-cols-2">
            {items.map((item) => (
              <div key={item.day} className="rounded-xl border border-[var(--zy-ink)]/10 bg-white/70 p-4">
                <div className="flex items-center justify-between">
                  <span className="font-serif text-lg text-[var(--zy-leaf)]">第 {item.day} 天</span>
                  <Tag tone={item.channel === "video_script" ? "amber" : "gray"}>
                    {item.channel === "video_script" ? "短视频脚本" : "朋友圈"}
                  </Tag>
                </div>
                <div className="mt-2 text-sm">{item.topic}</div>
                <p className="mt-2 text-xs leading-5 text-[var(--zy-ink)]/60">{item.script}</p>
              </div>
            ))}
          </div>
        </Async>
      </Card>
    </div>
  );
}