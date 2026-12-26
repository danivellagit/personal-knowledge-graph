import test from "node:test";
import assert from "node:assert/strict";
import { classifyRow, classifyScadenze, pickAction, complianceOf, financialHealthScore, finanzeModel, itDate } from "../src/finanze-logic.mjs";

const today = "2026-06-15";
const row = (o) => ({ cosa: "Item", entita: "Office", scadenza: "", importo: "", chi: "Owner", stato: "open", ...o });

test("a date at the start is the deadline; a buried date is not", () => {
  assert.equal(itDate("30/11/2026 (to confirm)"), "2026-11-30");
  assert.equal(itDate("chased 10/09/2026"), null);
  assert.equal(itDate("10 days from 01/06/2026"), "2026-06-11");
});

test("paid, closed, cancelled and resolved beat a past date", () => {
  for (const stato of ["paid", "closed", "cancelled", "resolved"]) {
    const r = classifyRow(row({ scadenza: "01/01/2026", stato }), today);
    assert.equal(r.track, "done", stato);
    assert.equal(r.weight ?? 0, 0, stato);
  }
});

test("an unconfirmed expired signature is not closed and is not an unpaid bill", () => {
  const r = classifyRow(row({ cosa: "Contract signature", scadenza: "01/01/2026", stato: "closure not confirmed" }), today);
  assert.equal(r.kind, "expired signature");
  assert.equal(r.weight ?? 0, 0);
});

test("a future regular automatic debit is not paid, not urgent, and not a to-do", () => {
  const r = classifyRow(row({ cosa: "Installment", scadenza: "01/07/2026", stato: "direct debit on track" }), today);
  assert.equal(r.kind, "on track");
  assert.equal(r.track, "regular");
  assert.equal(r.action, false);
});

test("a missing receipt on a future regular is not an anomaly", () => {
  const r = classifyRow(row({ scadenza: "20/06/2026", stato: "SDD, receipt missing" }), today);
  assert.equal(r.track, "regular");
});

test("status open alone is not regularity", () => {
  const r = classifyRow(row({ scadenza: "01/08/2026", stato: "open" }), today);
  assert.notEqual(r.track, "regular");
  assert.equal(r.kind, "open");
});

test("documented payment anomalies stay operational and penalise, even on an automatic line", () => {
  const r = classifyRow(row({ scadenza: "01/07/2026", stato: "direct debit failed" }), today);
  assert.equal(r.kind, "missed payment");
  assert.equal(r.weight, 10);
});

test("not paid is not read as paid, and not in arrears is not an arrear", () => {
  const unpaid = classifyRow(row({ scadenza: "01/05/2026", stato: "not paid" }), today);
  assert.equal(unpaid.kind, "missed payment");
  const ok = classifyRow(row({ scadenza: "01/05/2026", stato: "not in arrears, direct debit" }), today);
  assert.equal(ok.track, "regular");
});

test("an overdue non-automatic obligation without proof counts as to check", () => {
  const r = classifyRow(row({ scadenza: "01/05/2026", stato: "open" }), today);
  assert.equal(r.kind, "to check");
  assert.equal(r.weight, 10);
});

test("missing documents stay visible and do not weigh like an unpaid bill", () => {
  const r = classifyRow(row({ cosa: "Statement", scadenza: "01/05/2026", stato: "missing" }), today);
  assert.equal(r.kind, "document");
  assert.equal(r.weight ?? 0, 0);
});

test("a manual obligation due soon is visible and is not an arrears penalty", () => {
  const r = classifyRow(row({ scadenza: "20/06/2026", stato: "open" }), today);
  assert.equal(r.kind, "due soon");
  assert.equal(r.weight ?? 0, 0);
});

test("regulars are out of tips; a real anomaly is the to-do", () => {
  const rows = classifyScadenze([
    row({ cosa: "Debit", scadenza: "20/06/2026", stato: "direct debit" }),
    row({ cosa: "Invoice", scadenza: "01/05/2026", stato: "unpaid" }),
  ], today);
  const act = pickAction(rows);
  assert.equal(act.cosa, "Invoice");
});

test("presence of regulars does not change the compliance score", () => {
  const base = classifyScadenze([row({ scadenza: "01/05/2026", stato: "unpaid" })], today);
  const withReg = classifyScadenze([
    row({ scadenza: "01/05/2026", stato: "unpaid" }),
    row({ cosa: "Debit", scadenza: "20/06/2026", stato: "direct debit" }),
  ], today);
  assert.equal(complianceOf(base).score, complianceOf(withReg).score);
});

test("same-position reminders count once", () => {
  const rows = classifyScadenze([
    row({ cosa: "Invoice", entita: "Office", scadenza: "01/05/2026", stato: "unpaid" }),
    row({ cosa: "Invoice reminder", entita: "Office", scadenza: "10/05/2026", stato: "unpaid" }),
  ], today);
  assert.equal(complianceOf(rows).payments, 1);
});

test("the area score stays unevaluated and is not the compliance number", () => {
  const m = finanzeModel([row({ scadenza: "01/05/2026", stato: "unpaid" })], today, { assets: null });
  assert.equal(m.areaScore, null);
  assert.equal(financialHealthScore({ runwayMonths: 6 }), null);
  assert.equal(m.compliance.score !== null, true);
});

test("an empty register is null, not a perfect score and not zero", () => {
  assert.equal(complianceOf([]).score, null);
});

test("Italian status words classify the same way", () => {
  const r = classifyRow(row({ scadenza: "01/07/2026", stato: "SDD in regola, non arretrato" }), today);
  assert.equal(r.track, "regular");
});
