// Life App: Oura / RingConn / WHOOP style stress.
// Build-time patches on the bundled health App, same strict style as build.mjs (every anchor must match exactly once):
//   - Body hub: "Stress" card right under the live heart-rate card: state + 0-3 score + "x min ago", the day curve 06-24
//     over the four bands (Recovery / Calm / Active / Under pressure), sleep hatched, gaps while moving, time per band,
//     day label
//   - screen { kind: "stress" }: the picked day in full, 7 / 30 days as 100% stacked bars, band averages, the nights
// Data: STRESS_HIST / STRESS_LIVE (gen.ts, from data/happiness/stress-history.json and the optional live file for
// today: the path in env STRESS_LIVE). The template ships fake sample data (tools/life-app/sample-data/) and
// no wearable tool: write the files from your own integration. Run after stepsPatches (it extends the steps anchors).
import { readFileSync } from "node:fs";
import { join } from "node:path";

export function stressPatches(patch, here) {
  const src = readFileSync(join(here, "stress.fragments.txt"), "utf8");
  const frag = (name) => { const m = new RegExp(`// ==== FRAGMENT: ${name} ====\\n([\\s\\S]*?)(?=// ==== FRAGMENT: |$)`).exec(src); if (!m) throw new Error("fragment " + name); return m[1]; };
  patch("stress screen type", 'type Screen = { kind: "steps" } |', 'type Screen = { kind: "stress" } | { kind: "steps" } |');
  patch("stress fragment", "\n  const todayHero = (() => {\n", "\n" + frag("stress") + "  const todayHero = (() => {\n");
  patch("stress hub card", "      {hrNowCard}\n      </>}", "      {hrNowCard}\n      {stressCard}\n      </>}");
  patch("stress screen content", ' screen.kind === "steps" ? stepsScreen() :', ' screen.kind === "steps" ? stepsScreen() : screen.kind === "stress" ? stressScreen() :');
}
