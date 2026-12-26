// Finances classification. Pure: no personal data, no I/O.
// Two different questions, never one number:
//   1. Compliance: overdue obligations and documented payment anomalies.
//   2. Wealth: not scored here. Assets, liabilities and liquidity are not in the data,
//      an illiquid stake is not cash, and a missing balance sheet is null, never zero.
//
// A regular automatic debit (SDD, RID, direct debit, standing order, "automatic debit",
// "scheduled debit", "on track", "not in arrears", credit line) is the plan working.
// It is not an arrear, not a to-do, and not a score penalty, including when the date is
// soon or a receipt for a future installment is absent. Only a documented anomaly changes
// that: refusal, default, dunning, or a debit that actually failed.
// Status "open" alone is not regularity. A date alone is not a default.
// Paid / closed / cancelled / resolved (the status word, not a nearby "closure")
// beat the date. Rows are never dropped.
// Italian status words are accepted too, so a deadlines table written in either language classifies the same way.

export const AREA_LABEL = "partial assessment";
export const WEALTH_LINE = "Overall wealth and liquidity are not available. The compliance count is not that assessment.";
// Only a documented missed payment moves the compliance number, and only once per position.
// A missing file or an expired signature is shown and is not given that weight.
export const PAYMENT_WEIGHT = 10;
export const RISK_WEIGHT = PAYMENT_WEIGHT;
export const SCORE_FLOOR = 5;

const KINDS = ["missed payment", "to check", "document", "expired signature", "due soon", "open", "on track", "paid", "closed", "cancelled", "resolved"];
const ORDER = Object.fromEntries(KINDS.map((k, i) => [k, i]));

export function addDays(iso, n) {
  const d = new Date(Date.parse(`${iso}T00:00:00Z`) + n * 86400000);
  return d.toISOString().slice(0, 10);
}

export function daysBetween(a, b) {
  return Math.round((Date.parse(`${b}T00:00:00Z`) - Date.parse(`${a}T00:00:00Z`)) / 86400000);
}

// A deadline is a date at the start ("30/11/2026 (to confirm)") or "N days from DATE".
// A date buried later ("chased 10/09/2026") is not the deadline.
export function itDate(t) {
  const s = String(t ?? "").trim();
  const m = /^(\d{2})\/(\d{2})\/(\d{4})/.exec(s);
  if (m) return `${m[3]}-${m[2]}-${m[1]}`;
  const g = /^(\d+)\s+(?:days|giorni)\s+(?:from|dal)\s+(\d{2})\/(\d{2})\/(\d{4})/i.exec(s);
  if (g) return addDays(`${g[4]}-${g[3]}-${g[2]}`, Number(g[1]));
  const iso = /^(\d{4}-\d{2}-\d{2})/.exec(s);
  if (iso) return iso[1];
  return null;
}

function clamp(n, a, b) {
  return Math.max(a, Math.min(b, n));
}

function text(row, keys) {
  return keys.map((k) => String(row?.[k] ?? "")).join(" ");
}

// "not in arrears" is the opposite of an arrear. Strip it before the anomaly scan.
function anomalyBlob(row) {
  return text(row, ["cosa", "chi", "stato", "scadenza"]).replace(/not\s+in\s+arrears|non\s+arretrato/gi, " ");
}

const PAYMENT_ANOMALY = /unpaid|not\s+paid|missed\s+payment|\bdefault|dunning|chas(?:ed|er)|refus|fail(?:ed|ure)|\barrears?\b|non\s+pagat|impagat|\binsolut|sollecit|\bfallit|\brifiutat|\barretr/i;

// "not on track" is not regularity. "open" is not a signal.
function regularBlob(row) {
  return text(row, ["cosa", "chi", "stato"]).replace(/not\s+on\s+track|non\s+in\s+regola/gi, " ");
}

const REGULAR = /\bSDD\b|\bRID\b|direct\s+debit|standing\s+order|automatic\s+debit|scheduled\s+debit|\bon\s+track\b|not\s+in\s+arrears|credit\s*line|addebito\s+automatico|addebito\s+previsto|\bin\s+regola\b|non\s+arretrato|linea\s+di\s+credito/i;

// The status WORD. "closure not confirmed" is not closed. "not closed" is not closed.
function terminalKind(stato) {
  const s = String(stato ?? "").replace(/not\s+closed\b|non\s+chius[aoie]\b/gi, " ");
  if (/\bpaid\b|\bpagat[aoie]\b/i.test(s)) return "paid";
  if (/\bcancell?ed\b|\bannullat[aoie]\b/i.test(s)) return "cancelled";
  if (/\bresolved\b|\brisolt[aoie]\b/i.test(s)) return "resolved";
  if (/\barchived\b|\barchiviat[aoie]\b/i.test(s)) return "closed";
  if (/\bclosed\b|\bchius[aoie]\b/i.test(s)) return "closed";
  return null;
}

function done(row, due, calendar, kind) {
  return { ...row, due, kind, risk: "none", action: false, operational: false, track: "done", calendar };
}

function regular(row, due, calendar) {
  return { ...row, due, kind: "on track", risk: "none", action: false, operational: false, track: "regular", calendar };
}

function norm(s) {
  return String(s ?? "").toLowerCase().normalize("NFD").replace(/\p{M}/gu, "").replace(/[^a-z0-9]+/g, " ").replace(/\s+/g, " ").trim();
}

// "3rd reminder" and "reminder" of the same subject are one position.
function subjectKey(cosa) {
  return norm(cosa)
    .replace(/\b\d+\b/g, " ")
    .replace(/\b(reminder|reminders|notice|notices|sollecito|sollecitata|sollecitato|sollecitati|promemoria|ii|iii|iv|first|second|third|primo|secondo|terzo)\b/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

function positionKey(row, risk) {
  const ent = norm(row.entita) || "party";
  if (risk === "payment" || risk === "to_check") return `${risk}|${ent}|${subjectKey(row.cosa)}`;
  if (risk === "document") return `document|${ent}`;
  if (risk === "signature") return `signature|${ent}|${subjectKey(row.cosa)}`;
  return null;
}

function tagged(row, due, calendar, spec) {
  const risk = spec.risk ?? "none";
  const weight = spec.weight ?? 0;
  return {
    ...row, due, calendar, kind: spec.kind, risk, weight, positionKey: positionKey(row, risk),
    action: spec.action ?? false, operational: spec.operational ?? true, track: spec.track,
    reminder: false, counts: weight > 0, plan: spec.plan ?? false, unscored: spec.unscored ?? null,
  };
}

function anomaly(row, due, calendar) {
  return tagged(row, due, calendar, { kind: "missed payment", risk: "payment", weight: PAYMENT_WEIGHT, action: true, track: "anomaly" });
}

function obligation(row, due, calendar, kind, risk, extra = {}) {
  const payment = risk === "to_check";
  return tagged(row, due, calendar, {
    kind, risk, weight: payment ? PAYMENT_WEIGHT : 0,
    action: payment || kind === "due soon", track: "obligation", ...extra,
  });
}

export function classifyRow(row, today) {
  const scad = String(row?.scadenza ?? "");
  const stato = String(row?.stato ?? "");
  const due = itDate(scad);
  const past = /\boverdue\b|\bscadut/i.test(scad) || /\boverdue\b|\bscadut/i.test(stato) || (due !== null && due < today);
  const imminent = /\b(?:asap|immediately|subito)\b/i.test(scad) || (due !== null && due >= today && daysBetween(today, due) <= 14);
  const calendar = due === null ? (imminent ? "imminent" : past ? "past" : "unknown")
    : due < today ? "past" : daysBetween(today, due) <= 14 ? "imminent" : "future";

  if (PAYMENT_ANOMALY.test(anomalyBlob(row))) return anomaly(row, due, calendar);

  const closed = terminalKind(stato);
  if (closed) return done(row, due, calendar, closed);

  // Regular automatic debit. Missing receipt, a near date, or status "to check"
  // on an otherwise regular line is not an anomaly. "open" alone never qualifies.
  if (REGULAR.test(regularBlob(row))) return regular(row, due, calendar);

  // Missing documents are visible and are not a missed payment. A regular debit never reaches here.
  if (/\bmissing\b|\bmancant/i.test(text(row, ["stato", "cosa"]))) {
    return tagged(row, due, calendar, { kind: "document", risk: "document", weight: 0, action: false, track: "gap" });
  }

  // An expired signature, or a closure that is explicitly not confirmed, is not an unpaid bill.
  const sign = /\bsignature\b|\bfirma\b|closure\s+not\s+confirmed|chiusura\s+non\s+confermata/i.test(text(row, ["cosa", "stato"]));
  if (sign && past) {
    return tagged(row, due, calendar, { kind: "expired signature", risk: "signature", weight: 0, action: false, track: "gap" });
  }

  if (past) return obligation(row, due, calendar, "to check", "to_check");
  if (imminent) return obligation(row, due, calendar, "due soon", "none");
  const plan = /\bplan\b|no\s+plan|\bpiano\b|nessun piano/i.test(text(row, ["cosa", "stato"]));
  // No date and no payment failure: listed, not scored. This includes a collection with no plan.
  // No exposure figure is invented to stand in for the missing date.
  return obligation(row, due, calendar, "open", "none", { plan, unscored: due === null && !past ? "no date" : null });
}

export function classifyScadenze(rows, today) {
  const out = [...(rows ?? [])].map((row) => classifyRow(row, today));
  const seen = new Set();
  for (const row of out) {
    if (!row.positionKey) continue;
    if (seen.has(row.positionKey)) {
      row.reminder = true;
      row.weight = 0;
      row.counts = false;
      row.action = false;
    } else seen.add(row.positionKey);
  }
  return out.sort((a, b) => (ORDER[a.kind] ?? 9) - (ORDER[b.kind] ?? 9) || ((a.due ?? "9") < (b.due ?? "9") ? -1 : 1));
}

// Tips and operational to-dos. Regulars and closed rows never qualify.
// Real risk first, then a non-automatic item that is actually due soon.
export function pickAction(rows, isMine = () => false) {
  const pool = (rows ?? []).filter((r) => r.operational && r.action && !r.reminder && (r.weight || 0) > 0);
  const mineRisk = pool.find((r) => isMine(r));
  if (mineRisk) return mineRisk;
  if (pool[0]) return pool[0];
  const soon = (rows ?? []).filter((r) => r.operational && r.kind === "due soon" && !r.reminder);
  return soon.find((r) => isMine(r)) || soon[0] || null;
}

function positions(list, risk) {
  return new Set(list.filter((r) => r.risk === risk).map((r) => r.positionKey)).size;
}

export function complianceOf(rows) {
  const list = rows ?? [];
  const payN = new Set(list.filter((r) => (r.weight || 0) > 0 && r.risk === "payment").map((r) => r.positionKey)).size;
  const verify = new Set(list.filter((r) => (r.weight || 0) > 0 && r.risk === "to_check").map((r) => r.positionKey)).size;
  const docRows = list.filter((r) => r.risk === "document").length;
  const docN = positions(list, "document");
  const firmaN = positions(list, "signature");
  const plans = list.filter((r) => r.plan).length;
  const soon = list.filter((r) => r.kind === "due soon").length;
  const open = list.filter((r) => r.kind === "open" && !r.plan).length;
  const regulars = list.filter((r) => r.track === "regular").length;
  const penalty = payN * PAYMENT_WEIGHT + verify * PAYMENT_WEIGHT;
  const score = list.length ? clamp(Math.round(100 - penalty), SCORE_FLOOR, 100) : null;
  const bits = [`${payN} missed payment${payN === 1 ? "" : "s"}`];
  if (verify) bits.push(`${verify} overdue to check`);
  if (docN) bits.push(`${docN} missing document${docN === 1 ? "" : "s"} (${docRows} row${docRows === 1 ? "" : "s"})`);
  if (firmaN) bits.push(`${firmaN} expired signature${firmaN === 1 ? "" : "s"}`);
  if (plans) bits.push(`${plans} with no plan, not counted`);
  if (soon) bits.push(`${soon} due soon`);
  if (open) bits.push(`${open} open`);
  if (regulars) bits.push(`${regulars} automatic debit${regulars === 1 ? "" : "s"} on track`);
  return {
    score, risk: payN + verify, payments: payN, anomalies: payN, verify, documents: docN, documentRows: docRows,
    signatures: firmaN, plans, soon, open, regulars, line: list.length ? bits.join(" · ") : "Coming",
    countsInAreaScore: false,
  };
}

// No wealth formula. Partial cash-flow, a runway, or an equity figure do not become a score.
// Null is left out of the aggregate. It is not zero and it is not a high grade.
export function financialHealthScore(_input) {
  return null;
}

export function finanzeModel(rows, today, wealth) {
  const classified = classifyScadenze(rows, today);
  const compliance = complianceOf(classified);
  const areaScore = financialHealthScore(wealth);
  return {
    classified,
    compliance,
    areaScore,
    areaLabel: AREA_LABEL,
    countsInAggregate: areaScore !== null,
    wealthLine: WEALTH_LINE,
  };
}
