import { useState } from "react";
import type { History, Monitor } from "@/lib/monitor-api";

const reasons: Record<string, string> = {
  timeout: "Тайм-аут", dns: "Ошибка DNS", tls: "Ошибка TLS",
  connection: "Ошибка соединения", address: "Адрес запрещён",
};

const time = new Intl.DateTimeFormat("ru-RU", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });

/** Show the latest observation separately from the selected historical interval. */
export function CheckHistory({ monitor, history }: { monitor: Monitor; history?: History }) {
  const [selection, setSelection] = useState<number | null>(null);
  const buckets = new Map(history?.series[monitor.id]?.map(b => [b.start, b]));
  const times = history ? Array.from({ length: (history.end - history.start) / history.step }, (_, i) => history.start + i * history.step) : [];
  const selected = selection !== null && times.includes(selection) ? selection : times.at(-1);
  const bucket = selected === undefined ? undefined : buckets.get(selected);
  const detail = monitor.check_error ? reasons[monitor.check_error] : monitor.http_status ? "HTTP " + monitor.http_status : "";
  return <section className="mt-4 text-xs text-slate-600" aria-label="История доступности">
    {monitor.checked_at && <p>Последняя проверка · {time.format(new Date(monitor.checked_at))} · {detail}</p>}
    {history && <>
      <div className="mt-3 flex h-12 overflow-hidden rounded bg-slate-100" aria-hidden="true">
        {times.map(t => {
          const b = buckets.get(t);
          return <div key={t} onPointerMove={() => setSelection(t)} onClick={() => setSelection(t)}
            className="flex min-w-0 flex-1 items-end border-r border-white/30"
            style={{ backgroundColor: b ? "#fb7185" : undefined }}>
            {b && <div className="w-full bg-emerald-600" style={{ height: (100 * b.successful / b.total) + "%" }} />}
          </div>;
        })}
      </div>
      <input aria-label="Выбрать интервал графика" className="mt-1 block h-3 w-full accent-indigo-600"
        type="range" min={0} max={times.length - 1} value={times.indexOf(selected!)}
        onChange={event => setSelection(times[Number(event.target.value)])} />
      <p className="mt-2">{selected !== undefined && time.format(selected * 1000)} · {bucket
        ? `${(100 * bucket.successful / bucket.total).toLocaleString("ru-RU", { maximumFractionDigits: 1 })}% · успешно ${bucket.successful} из ${bucket.total}`
        : "Нет данных"}</p>
    </>}
  </section>;
}
