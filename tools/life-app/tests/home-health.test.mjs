import test from "node:test";
import assert from "node:assert/strict";
import { homeHealthView } from "../src/home-health.mjs";

test("the big number is today's total, and the closed-day mean stays beside it", () => {
  const v = homeHealthView({
    today: 70,
    todayISO: "2026-06-15",
    history: [
      { date: "2026-06-13", total: 60 },
      { date: "2026-06-14", total: 80 },
      { date: "2026-06-15", total: 10 },
    ],
  });
  assert.equal(v.primary, 70);
  assert.equal(v.primaryCaption, "Today");
  assert.equal(v.mean, 70);
  assert.equal(v.meanDays, 2);
  assert.match(v.meanLine, /Average 70/);
});

test("no closed day leaves the mean null", () => {
  const v = homeHealthView({ today: 55, todayISO: "2026-06-15", history: [] });
  assert.equal(v.mean, null);
  assert.equal(v.meanLine, "No closed day saved.");
});
