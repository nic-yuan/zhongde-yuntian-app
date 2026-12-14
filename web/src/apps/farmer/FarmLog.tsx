import { useRef, useState } from "react";
import { api, FarmLog } from "../../shared/api";
import { Async, Button, Card, Empty, Field, Tag, useAsync } from "../../shared/ui";

const FARM_ID = "farm_li";

const LOG_TYPES: { key: string; label: string; emoji: string }[] = [
  { key: "fertilize", label: "施肥", emoji: "🌱" },
  { key: "pesticide", label: "打药", emoji: "💧" },
  { key: "irrigate", label: "灌溉", emoji: "🚿" },
  { key: "prune", label: "修剪", emoji: "✂️" },
  { key: "harvest", label: "采收", emoji: "🧺" },
  { key: "other", label: "其他", emoji: "📝" },
];

export default function FarmLogPage() {
  const logs = useAsync(() => api.farmLogs(FARM_ID), []);
  const summary = useAsync(() => api.farmLogSummary(FARM_ID), []);
  const fileRef = useRef<HTMLInputElement>(null);

  const [logType, setLogType] = useState("fertilize");
  const [occurredAt, setOccurredAt] = useState(() => new Date().toISOString().slice(0, 10));
  const [note, setNote] = useState("");
  const [photoName, setPhotoName] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [preview, setPreview] = useState<string | null>(null);

  const pickPhoto = (file?: File | null) => {
    setPhotoName(file ? file.name : null);
    if (preview) URL.revokeObjectURL(preview);
    setPreview(file ? URL.createObjectURL(file) : null);
  };

  const submit = async () => {
    setBusy(true);
    setMessage(null);
    try {
      const form = new FormData();
      form.append("log_type", logType);
      form.append("occurred_at", occurredAt);
      if (note.trim()) form.append("note", note.trim());
      const file = fileRef.current?.files?.[0];
      if (file) form.append("photo", file);

      await api.createFarmLog(FARM_ID, form);
      logs.reload();
      summary.reload();
      setNote("");
      setPhotoName(null);
      if (preview) URL.revokeObjectURL(preview);
      setPreview(null);
      if (fileRef.current) fileRef.current.value = "";
      setMessage("已记下。这条记录会出现在溯源页——消费者扫码能看到。");
    } catch (err) {
      setMessage((err as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <header>
        <p className="text-xs tracking-[0.3em] text-[var(--zy-amber)]">农事</p>
        <h1 className="mt-2 font-serif text-3xl text-[var(--zy-ink)]">拍张照，说一句话</h1>
        <p className="mt-2 text-sm text-[var(--zy-ink)]/55">
          施了什么肥、打了什么药、什么时候灌溉——记下来，扫码的人就能看到。对外是一张会生长的名片，对内是一本能查的账。
        </p>
      </header>

      {summary.data && (
        <div className="flex flex-wrap items-center gap-2 text-xs text-[var(--zy-ink)]/60">
          <span>共 {summary.data.total} 条</span>
          <span className="text-[var(--zy-ink)]/25">|</span>
          {Object.entries(summary.data.by_type).map(([key, count]) => (
            <Tag key={key} tone={count > 0 ? "leaf" : "gray"}>
              {summary.data!.labels[key]} {count}
            </Tag>
          ))}
          {summary.data.last_at && (
            <span className="ml-auto">最近一次：{summary.data.last_at}</span>
          )}
        </div>
      )}

      <div className="grid gap-6 xl:grid-cols-[0.85fr_1.15fr]">
        <Card title="记一条农事">
          <div className="space-y-4">
            <Field label="做了什么">
              <div className="flex flex-wrap gap-2">
                {LOG_TYPES.map((item) => (
                  <button
                    key={item.key}
                    onClick={() => setLogType(item.key)}
                    className={`rounded-lg border px-3 py-1.5 text-xs ${
                      logType === item.key
                        ? "border-[var(--zy-leaf)] bg-[var(--zy-leaf)] text-white"
                        : "border-[var(--zy-ink)]/15 text-[var(--zy-ink)]/65"
                    }`}
                  >
                    {item.emoji} {item.label}
                  </button>
                ))}
              </div>
            </Field>

            <Field label="什么时候" hint="默认为今天">
              <input
                type="date"
                value={occurredAt}
                onChange={(event) => setOccurredAt(event.target.value)}
                className="w-full rounded-lg border border-[var(--zy-ink)]/15 bg-white/70 px-3 py-2 text-sm"
              />
            </Field>

            <Field label="说一句话" hint="选填，写清用量/配比更好">
              <textarea
                value={note}
                onChange={(event) => setNote(event.target.value)}
                rows={3}
                placeholder="例：施了一次复合肥，每亩 40 斤，雨前撒施"
                className="w-full rounded-lg border border-[var(--zy-ink)]/15 bg-white/70 px-3 py-2 text-sm"
              />
            </Field>

            <Field label="拍张照" hint="JPG / PNG / WebP，≤5 MB">
              <input
                ref={fileRef}
                type="file"
                accept="image/jpeg,image/png,image/webp"
                onChange={(event) => pickPhoto(event.target.files?.[0])}
                className="w-full text-xs text-[var(--zy-ink)]/60"
              />
              {preview && (
                <div className="mt-2 flex items-center gap-3">
                  <img src={preview} alt="待上传" className="h-16 w-16 rounded-lg object-cover" />
                  <span className="text-xs text-[var(--zy-ink)]/50">{photoName}</span>
                </div>
              )}
            </Field>

            <div className="flex items-center gap-3">
              <Button onClick={submit} disabled={busy}>
                {busy ? "记录中…" : "记下这一条"}
              </Button>
              <span className="text-xs text-[var(--zy-ink)]/45">不需要登录，农户点两下就记完</span>
            </div>

            {message && (
              <div className="rounded-lg bg-[var(--zy-leaf)]/8 px-3 py-2 text-xs text-[var(--zy-leaf)]">{message}</div>
            )}
          </div>
        </Card>

        <Card title="农事时间线" extra={<span className="text-xs text-[var(--zy-ink)]/55">最新的在最上面</span>}>
          <Async loading={logs.loading} error={logs.error}>
            {logs.data && logs.data.length === 0 && <Empty text="还没有记录。左边记一条，这里就会长出来。" />}
            <div className="space-y-3">
              {(logs.data ?? []).map((log: FarmLog) => (
                <div key={log.id} className="flex gap-3 rounded-xl border border-[var(--zy-ink)]/10 bg-white/50 p-3">
                  {log.photo_path ? (
                    <a href={log.photo_path} target="_blank" rel="noreferrer" className="shrink-0">
                      <img
                        src={log.photo_path}
                        alt={log.log_type_label}
                        className="h-16 w-16 rounded-lg object-cover"
                      />
                    </a>
                  ) : (
                    <div className="flex h-16 w-16 shrink-0 items-center justify-center rounded-lg bg-[var(--zy-ink)]/5 text-xs text-[var(--zy-ink)]/35">
                      无照片
                    </div>
                  )}
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2">
                      <Tag tone="leaf">{log.log_type_label}</Tag>
                      <span className="text-xs text-[var(--zy-ink)]/50">{log.occurred_at}</span>
                    </div>
                    <p className="mt-1 text-sm leading-6 text-[var(--zy-ink)]/80">
                      {log.note || <span className="text-[var(--zy-ink)]/35">（没写备注）</span>}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </Async>
        </Card>
      </div>
    </div>
  );
}
