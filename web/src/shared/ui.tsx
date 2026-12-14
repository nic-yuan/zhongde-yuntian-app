import { ReactNode, useEffect, useState } from "react";

export function useAsync<T>(fn: () => Promise<T>, deps: unknown[] = []) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [tick, setTick] = useState(0);

  useEffect(() => {
    let alive = true;
    setLoading(true);
    setError(null);
    fn()
      .then((value) => {
        if (alive) {
          setData(value);
          setLoading(false);
        }
      })
      .catch((err: Error) => {
        if (alive) {
          setError(err.message);
          setLoading(false);
        }
      });
    return () => {
      alive = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, tick]);

  return { data, error, loading, reload: () => setTick((value) => value + 1) };
}

export function Card({
  title,
  extra,
  children,
  tone = "paper",
}: {
  title?: string;
  extra?: ReactNode;
  children: ReactNode;
  tone?: "paper" | "plain";
}) {
  return (
    <section
      className={`rounded-2xl border border-[var(--zy-ink)]/10 p-5 ${
        tone === "paper" ? "bg-white/70" : "bg-transparent"
      }`}
    >
      {(title || extra) && (
        <header className="mb-4 flex items-baseline justify-between gap-4">
          {title && <h2 className="font-serif text-lg text-[var(--zy-ink)]">{title}</h2>}
          {extra}
        </header>
      )}
      {children}
    </section>
  );
}

export function Stat({ label, value, hint }: { label: string; value: ReactNode; hint?: string }) {
  return (
    <div className="rounded-xl border border-[var(--zy-ink)]/10 bg-white/60 px-4 py-3">
      <div className="text-xs text-[var(--zy-ink)]/60">{label}</div>
      <div className="mt-1 font-serif text-2xl text-[var(--zy-leaf)]">{value}</div>
      {hint && <div className="mt-1 text-xs text-[var(--zy-ink)]/55">{hint}</div>}
    </div>
  );
}

export function Tag({ children, tone = "leaf" }: { children: ReactNode; tone?: "leaf" | "amber" | "gray" | "red" }) {
  const tones: Record<string, string> = {
    leaf: "bg-[var(--zy-leaf)]/10 text-[var(--zy-leaf)]",
    amber: "bg-[var(--zy-amber)]/10 text-[var(--zy-amber)]",
    gray: "bg-[var(--zy-ink)]/8 text-[var(--zy-ink)]/75",
    red: "bg-red-500/10 text-red-700",
  };
  return (
    <span className={`inline-flex rounded-full px-2 py-0.5 text-xs ${tones[tone]}`}>{children}</span>
  );
}

export function RealityTag({ value }: { value: string }) {
  const map: Record<string, { text: string; tone: "leaf" | "amber" | "gray" }> = {
    real: { text: "真实", tone: "leaf" },
    derived: { text: "推算", tone: "amber" },
    simulated: { text: "演示", tone: "gray" },
  };
  const item = map[value] ?? { text: value, tone: "gray" as const };
  return <Tag tone={item.tone}>{item.text}</Tag>;
}

export function Button({
  children,
  onClick,
  disabled,
  variant = "solid",
  type = "button",
}: {
  children: ReactNode;
  onClick?: () => void;
  disabled?: boolean;
  variant?: "solid" | "ghost";
  type?: "button" | "submit";
}) {
  const base = "rounded-lg px-4 py-2 text-sm transition disabled:cursor-not-allowed disabled:opacity-40";
  const style =
    variant === "solid"
      ? "bg-[var(--zy-leaf)] text-white hover:bg-[var(--zy-leaf)]/90"
      : "border border-[var(--zy-ink)]/20 text-[var(--zy-ink)]/80 hover:bg-[var(--zy-ink)]/5";
  return (
    <button type={type} onClick={onClick} disabled={disabled} className={`${base} ${style}`}>
      {children}
    </button>
  );
}

export function Table({
  head,
  rows,
  numericCols = [],
}: {
  head: string[];
  rows: ReactNode[][];
  numericCols?: number[];
}) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full table-auto text-left text-sm">
        <thead>
          <tr className="border-b border-[var(--zy-ink)]/10 text-xs text-[var(--zy-ink)]/60">
            {head.map((item, index) => (
              <th
                key={item}
                className={`py-2 pr-4 font-normal ${numericCols.includes(index) ? "text-right" : ""}`}
              >
                {item}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, rowIndex) => (
            <tr key={rowIndex} className="border-b border-[var(--zy-ink)]/5 last:border-0">
              {row.map((cell, cellIndex) => (
                <td
                  key={cellIndex}
                  className={`py-3 pr-4 align-top ${
                    numericCols.includes(cellIndex) ? "text-right tabular-nums" : ""
                  }`}
                >
                  {cell}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function Async({
  loading,
  error,
  children,
}: {
  loading: boolean;
  error: string | null;
  children: ReactNode;
}) {
  if (loading) return <div className="py-10 text-center text-sm text-[var(--zy-ink)]/55">加载中…</div>;
  if (error) return <div className="py-10 text-center text-sm text-red-600">加载失败：{error}</div>;
  return <>{children}</>;
}

export function Empty({ text }: { text: string }) {
  return <div className="py-8 text-center text-sm text-[var(--zy-ink)]/55">{text}</div>;
}

export function Field({
  label,
  children,
  hint,
}: {
  label: string;
  children: ReactNode;
  hint?: string;
}) {
  return (
    <label className="block">
      <span className="mb-1 block text-xs text-[var(--zy-ink)]/65">{label}</span>
      {children}
      {hint && <span className="mt-1 block text-xs text-[var(--zy-ink)]/55">{hint}</span>}
    </label>
  );
}

export const inputClass =
  "w-full rounded-lg border border-[var(--zy-ink)]/15 bg-white/80 px-3 py-2 text-sm outline-none focus:border-[var(--zy-leaf)]";