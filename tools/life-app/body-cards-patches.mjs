// Life App: two computed Body cards, same strict style as stress-patches.mjs (every anchor must match
// exactly once). Spec: tools/life-app/BODY_CARDS.md.
//   - Body hub: "Body signal" right under the Stress card (nightly skin temperature, breathing, SpO2, resting HR, HRV
//     vs the owner's own previous nights; 14-night strip; not a diagnosis). Data: BODY_SIGNAL.
//   - Body > Sleep: "What changes your nights" right before "Sleep · 7 days" (evening tags vs next-night outcomes,
//     correlations only). Data: NIGHT_FACTORS.
// Run after stressPatches (it extends the stress hub anchor) and after the "sonno mid slot" patch in build.mjs.
import { readFileSync } from "node:fs";
import { join } from "node:path";

export function bodyCardsPatches(patch, here) {
  const src = readFileSync(join(here, "body-cards.fragments.txt"), "utf8");
  const frag = (name) => { const m = new RegExp(`// ==== FRAGMENT: ${name} ====\\n([\\s\\S]*?)(?=// ==== FRAGMENT: |$)`).exec(src); if (!m) throw new Error("fragment " + name); return m[1]; };
  patch("body cards fragment", "\n  const todayHero = (() => {\n", "\n" + frag("bodycards") + "  const todayHero = (() => {\n");
  patch("body signal hub card", "      {stressCard}\n      </>}", "      {stressCard}\n      {bodySignalCard}\n      </>}");
  patch("night factors in sonno", "{props.embed ? props.slots?.sonnoMid ?? null : null}\n", "{props.embed ? props.slots?.sonnoMid ?? null : null}\n      {props.embed ? nightFactorsCard : null}\n");
}
