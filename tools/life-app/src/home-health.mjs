// Home Life Health display. The big number is today's total. The mean of closed days stays beside it.
// Closed rows are only read. Nothing here rewrites them. No hardcoded total.

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

export function addDays(iso, n) {
  const d = new Date(Date.parse(`${iso}T00:00:00Z`) + n * 86400000);
  return d.toISOString().slice(0, 10);
}

export function shortDate(iso) {
  if (!iso || !/^\d{4}-\d{2}-\d{2}$/.test(iso)) return null;
  const [y, m, d] = iso.split("-");
  return `${Number(d)} ${MONTHS[Number(m) - 1]} ${y}`;
}

const num = (v) => typeof v === "number" && Number.isFinite(v);

export function homeHealthView({ today, history, todayISO, windowDays = 90 }) {
  const closed = [...(history ?? [])]
    .filter((h) => h && h.date < todayISO && h.date >= addDays(todayISO, -windowDays) && num(h.total))
    .sort((a, b) => (a.date < b.date ? -1 : 1));
  const mean = closed.length ? Math.round(closed.reduce((s, h) => s + h.total, 0) / closed.length) : null;
  const primary = num(today) ? today : null;
  const meanFrom = closed[0]?.date ?? null;
  const meanTo = closed[closed.length - 1]?.date ?? null;
  const meanLine = mean === null
    ? "No closed day saved."
    : `Average ${mean} over ${closed.length} closed day${closed.length === 1 ? "" : "s"}, from ${shortDate(meanFrom)} to ${shortDate(meanTo)}.`;
  return {
    primary,
    primaryCaption: primary === null ? "No total today" : "Today",
    mean,
    meanDays: closed.length,
    meanFrom,
    meanTo,
    meanLine,
    methodNote: "The big number is today's total. The average is the previous method, over days already closed, and is not recalculated.",
  };
}
