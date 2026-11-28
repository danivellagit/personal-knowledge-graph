#!/usr/bin/env python3
"""Write OBVIOUSLY FAKE sample data for every Life App area (data/happiness/*.json model), so a fresh clone builds.

    python3 tools/life-app/make_sample_data.py --out tools/life-app/sample-data          # the committed copy
    python3 tools/life-app/make_sample_data.py --out data/happiness --today 2030-01-14   # your local starting point

Dates are relative to --today (default: today), so the app opens on a live-looking week. Every name says "sample";
nothing here describes a real person. Deterministic: the same --today gives the same files.
"""
import argparse
import datetime as dt
import json
import os
import random


def iso(d):
    return d.strftime("%Y-%m-%d")


def hm(m):
    m %= 1440
    return "%02d:%02d" % (m // 60, m % 60)


def corpo(today, R):
    days = []
    for i in range(6, -1, -1):
        d = today - dt.timedelta(days=i)
        live = i == 0
        sleep = R.randint(380, 500)
        bed = 23 * 60 + R.randint(-50, 70)
        meals = [] if live else [
            {"time": "08:00", "name": "Breakfast", "dish": "Yogurt and fruit (sample)", "kcal": 350, "protein": 20.0, "carbs": 45.0, "fat": 8.0, "sugar": 25.0, "fibre": 4.0, "salt": 0.3},
            {"time": "13:00", "name": "Lunch", "dish": "Pasta with tomato sauce (sample)", "kcal": 650, "protein": 25.0, "carbs": 95.0, "fat": 15.0, "sugar": 9.0, "fibre": 7.0, "salt": 1.8},
            {"time": "20:00", "name": "Dinner", "dish": "Chicken and vegetables (sample)", "kcal": 600, "protein": 45.0, "carbs": 40.0, "fat": 22.0, "sugar": 8.0, "fibre": 9.0, "salt": 1.5},
        ]
        workouts = []
        if i in (5, 2):
            workouts.append({"time": "18:30", "name": "Gym (sample)", "status": "fatto", "detail": "Sample workout", "kind": "palestra", "kcal": 320, "durationMin": 55, "avgHr": 118})
        if i == 3:
            workouts.append({"time": "19:00", "name": "Tennis (sample)", "status": "fatto", "detail": "Sample match", "kind": "tennis", "kcal": 480, "durationMin": 75, "avgHr": 132})
        if live:
            workouts.append({"time": "19:00", "name": "Gym (sample)", "status": "pianificato", "detail": "Scheduled", "kind": "palestra"})
        prot = sum(m["protein"] for m in meals) or None
        days.append({
            "date": iso(d), "eatenKcal": sum(m["kcal"] for m in meals) or None, "proteinG": prot,
            "burnedKcal": None if live else 2300 + R.randint(-150, 250), "activeKcal": R.randint(350, 800), "basalKcal": 1750,
            "fitbitTotalKcal": None, "steps": R.randint(4000, 11000) if not live else 3500, "incomplete": live, "note": None,
            "meals": meals, "workouts": workouts,
            "sleepMin": sleep, "deepMin": int(sleep * 0.17), "remMin": int(sleep * 0.22), "inBedMin": sleep + 25, "awakeMin": 25, "wakeups": 2,
            "bedtime": hm(bed), "wakeTime": hm(bed + sleep + 25), "rhr": 56 + R.randint(-3, 4), "hrvMs": round(48 + R.uniform(-8, 8), 1),
            "spo2": round(96 + R.uniform(-1, 1), 1), "spo2Low": 91.0, "breathing": round(14 + R.uniform(-1, 1), 1), "tempDev": round(R.uniform(-0.3, 0.3), 1), "hrSleepMin": 50,
        })
    hist = []
    for i in range(37, 7, -1):
        d = today - dt.timedelta(days=i)
        s = R.randint(380, 500)
        hist.append({"date": iso(d), "sleepMin": s, "deepMin": int(s * 0.17), "remMin": int(s * 0.22), "awakeMin": 25,
                     "bedtime": hm(23 * 60 + R.randint(-40, 60)), "wakeTime": hm(7 * 60 + R.randint(-30, 40)), "rhr": 57 + R.randint(-3, 3),
                     "hrvMs": round(47 + R.uniform(-8, 8), 1), "breathing": 14.0, "spo2": 96.0, "hrSleepMin": 51,
                     "steps": R.randint(4000, 11000), "zoneMin": R.randint(0, 40), "activeKcal": R.randint(300, 800)})
    stages = {x["date"]: "W0+5 L5+60 D65+40 L105+70 R175+30 L205+90 D295+20 L315+60 R375+35 W410+5" for x in days}
    zones = {"rhr": 56, "max": 188, "days": {x["date"]: [R.randint(10, 60), R.randint(0, 25), R.randint(0, 10), 0, 0] for x in days}}
    return {
        "updatedAt": iso(today) + "T08:00", "today": iso(today), "proteinTarget": 120, "stepsGoal": 8000,
        "days": days,
        "upcoming": [{"date": iso(today + dt.timedelta(days=2)), "time": "19:00", "name": "Tennis (sample)", "kind": "tennis", "detail": "Sample match"}],
        "gymWeeklyGoal": 2, "sportWeeklyGoal": {"count": 1, "kinds": ["tennis"]},
        "tomorrowFirst": {"date": iso(today + dt.timedelta(days=1)), "time": "09:00", "title": "Sample appointment"},
        "history": hist, "stages": stages, "zones": zones,
        "bioAge": {"updatedAt": iso(today), "birthDate": "1990-01-01", "heightCm": 175, "weightKg": 75, "weightDate": iso(today - dt.timedelta(days=3)),
                   "vo2max": None, "bodyFatPct": None, "labsDate": iso(today - dt.timedelta(days=120)),
                   "labs": {"totalChol": 180, "ldl": 100, "hdl": 55, "tg": 110, "glucose": 88, "hba1c": 5.2, "uricAcid": 5.5, "kidneyOk": True, "liverOk": True}},
        "coach": {"updatedAt": iso(today) + "T08:00", "headline": "Sample week", "verdict": "Fake data: replace it with yours.",
                  "actions": ["In bed by 23:00 tonight (sample).", "One more protein meal today (sample)."]},
    }


def medico(today):
    lab = iso(today - dt.timedelta(days=120))
    item = lambda n, v, u, ref, lo, hi, mn, mx: {"name": n, "value": str(v), "unit": u, "ref": ref, "status": "ok",
                                                  "bar": {"v": v, "lo": lo, "hi": hi, "min": mn, "max": mx}}
    return {
        "updated": iso(today), "lab": {"name": "Sample lab", "site": "Sample site", "date": lab, "reports": 1, "outOfRange": 0},
        "nextLabs": iso(today + dt.timedelta(days=245)),
        "groups": [{"title": "Metabolism", "items": [item("Glucose", 88, "mg/dL", "70-100", 70, 100, 50, 130)]},
                   {"title": "Lipids", "items": [item("Total cholesterol", 180, "mg/dL", "≤ 190", None, 190, 100, 260),
                                                 item("HDL cholesterol", 55, "mg/dL", "≥ 40", 40, None, 20, 90)]}],
        "watch": "Sample values: replace them with your latest report.",
        "checks": [{"title": "Sample check-up", "sub": "One line for each check-up to do", "due": iso(today + dt.timedelta(days=30)), "dueText": "within a month", "status": "da fare"},
                   {"title": "Dentist (sample)", "sub": "Once a year", "due": None, "dueText": "every year", "status": "proposto"}],
        "meds": [], "visits": [], "family": "Sample: no family history entered.",
    }


def sfera(key, name, status, line, step):
    return {"key": key, "name": name, "status": status, "line": line, "steps": [step]}


BANDS = (("rec", "r", 0.75), ("calm", "c", 1.5), ("act", "a", 2.25), ("press", "h", 99))


def band_of(v):
    return next(b for b in BANDS if v < b[2])


def stress_day(d, R):
    """One FAKE closed day for the Stress card: 216 five-minute buckets 06:00-24:00 (k = state letters, sc = score x10)."""
    k, sc = [], []
    for i in range(216):
        if i < 18 or i >= 214:                          # asleep early morning, a short sleep tail at the end
            k.append("s"); sc.append(None); continue
        if i % 47 in (0, 1, 2):                         # a few moving buckets, then "after moving" while the pulse settles
            k.append("m"); sc.append(None); continue
        if i % 47 in (3, 4):
            k.append("p"); sc.append(None); continue
        v = max(0.0, min(3.0, 1.0 + 0.9 * (1 if 60 <= i <= 100 else 0) + R.uniform(-0.45, 0.6)))
        b = band_of(v)
        k.append(b[1]); sc.append(int(round(v * 10)))
    mins = {b[0]: 0 for b in BANDS}
    scored = [(i, s) for i, s in enumerate(sc) if s is not None]
    for _, s in scored:
        mins[band_of(s / 10)[0]] += 5
    measured = sum(mins.values())
    avg = round(sum(s for _, s in scored) / len(scored) / 10, 1)
    pk_i, pk = max(scored, key=lambda x: x[1])
    pm = 360 + pk_i * 5
    label = ("pressure" if mins["press"] >= 0.25 * measured else "recovery" if mins["rec"] >= 0.25 * measured else "normal")
    norm = round(R.uniform(34, 52), 1)
    rm = round(norm * R.uniform(0.8, 1.25), 1)
    sc_n = round(max(0.0, min(3.0, 1.5 - 0.75 * ((rm - norm) / norm * 4))), 1)
    return {"date": iso(d), "label": label, "measured": measured, "min": mins, "avg": avg, "peak": round(pk / 10, 1), "peakAt": hm(pm),
            "base": {"days": 14}, "night": {"rmssd": rm, "n": 84, "from": "23:20", "to": "07:05", "score": sc_n, "band": band_of(sc_n)[0], "norm": norm},
            "k": "".join(k), "sc": sc}


def stress_history(today, R):
    return [stress_day(today - dt.timedelta(days=i), R) for i in range(14, 0, -1)]


def metric(R, mean, sd, floor, digits, bump=0.0):
    z = round(R.uniform(-0.9, 0.9) + bump, 1)
    v = round(mean + z * max(sd, floor), digits)
    return {"v": v, "norm": mean, "delta": round(v - mean, digits + 1), "z": z, "n": 14}


def body_signal(today, R):
    nights = []
    run = 0
    for j, i in enumerate(range(14, 0, -1)):
        d = today - dt.timedelta(days=i - 1)           # the night ending this morning is dated today
        off = j in (9, 10)                              # two fake off-norm nights in a row, a few days ago
        temp = metric(R, 0.0, 0.1, 0.1, 2, 0.0)
        if off:
            temp["v"], temp["delta"], temp["z"] = 0.7, 0.7, 4.0
        br = metric(R, 14.5, 0.4, 0.2, 1, 1.6 if off else 0.0)
        rhr = metric(R, 58.0, 1.5, 0.5, 0, 1.6 if off else 0.0)
        spo2 = metric(R, 96.0, 0.5, 0.2, 1, -1.6 if off else 0.0)
        hrv = metric(R, 42.0, 5.0, 1.0, 0, -1.6 if off else 0.0)
        wrong = [k for k, m, dr in (("br", br, 1), ("rhr", rhr, 1), ("spo2", spo2, -1), ("hrv", hrv, -1)) if m["z"] * dr >= 1]
        trig = bool(off and len(wrong) >= 2)
        run = run + 1 if trig else 0
        nights.append({"date": iso(d), "temp": temp, "br": br, "spo2": spo2, "rhr": rhr, "hrv": hrv, "tempUp": bool(off), "wrong": wrong,
                       "missing": [], "trig": trig, "run": run, "level": "signal" if run >= 2 else "watch" if run == 1 else "ok"})
    last = nights[-1]
    return {"computedFor": iso(today), "source": "sample", "latest": last["date"], "level": last["level"], "run": last["run"],
            "triggeredDays": sum(1 for n in nights if n["trig"]), "nights": nights}


def night_factors(today, R):
    def eff(diff, pct, z, better):
        return {"diff": diff, "pct": pct, "z": z, "better": better, "nT": 6}
    return {"computedFor": iso(today), "lastNight": iso(today), "nights": 30, "from": iso(today - dt.timedelta(days=30)), "to": iso(today),
            "minN": 5,
            "shown": [{"tag": "lateDinner", "label": "Late dinner (sample)", "n": 7,
                       "effects": {"hrv": eff(-3.0, -7, 1.1, False), "rhr": eff(2.0, None, 0.9, False), "sleep": eff(-18, None, 0.7, False)}},
                      {"tag": "earlyBed", "label": "Early bedtime (sample)", "n": 9,
                       "effects": {"deep": eff(14, None, 1.2, True), "sleep": eff(32, None, 1.0, True)}}],
            "moreData": [{"tag": "lateWorkout", "label": "Late workout (sample)", "n": 3}],
            "unknown": [{"tag": "heavyWork", "label": "Heavy work day (sample)"}]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--today", default=None)
    ap.add_argument("--force", action="store_true", help="overwrite existing files (default: keep them)")
    a = ap.parse_args()
    today = dt.date.fromisoformat(a.today) if a.today else dt.date.today()
    R = random.Random(int(today.strftime("%Y%m%d")))
    R2 = random.Random(int(today.strftime("%Y%m%d")) + 1)   # own stream: adding data files never changes the older ones
    d0 = iso(today)
    files = {
        "corpo": corpo(today, R),
        "medico": medico(today),
        "mente": {"updated": d0, "status": "bene", "line": "Sample: one line on how you are, only what you choose to share.", "tip": None},
        "lavoro": {"updated": d0, "priorita": {"status": "da seguire", "line": "Sample: three clear priorities for the week.", "steps": ["Pick priority number one (sample)."], "source": "sample"},
                   "tip": "Block two hours for priority number one (sample).", "source": "sample",
                   "priorities": [{"rank": 1, "titolo": "Sample project", "status": "da seguire", "line": "In progress", "q4": None, "next": "Sample next step", "quando": iso(today + dt.timedelta(days=4)), "source": "sample"}],
                   "sfere": [sfera("clienti", "Clients", "bene", "Sample: good relationships.", "A sample call."),
                             sfera("team", "Team", "da seguire", "Sample: alignment to improve.", "A sample 1:1.")],
                   "wins": [{"titolo": "Sample win", "data": iso(today - dt.timedelta(days=2)), "source": "sample"}],
                   "soddisfazione": None, "linkedin": None, "openLoops": ["Sample open item"],
                   "events": [{"date": iso(today + dt.timedelta(days=3)), "time": "10:00", "name": "Sample meeting"}]},
        "finanze": {"updated": d0, "spese": None, "margine": None,
                    "verdict": {"status": "bene", "line": "Sample: no urgent deadlines.", "steps": ["Check this month's deadlines (sample)."]}},
        "relazioni": {"updated": d0, "source": "sample",
                      "sfere": [sfera("famiglia", "Family", "bene", "Sample: talked this week.", "A sample phone call."),
                                sfera("amici", "Friends", "da seguire", "Sample: little time together.", "Suggest a dinner (sample).")]},
        "crescita": {"updated": d0, "status": "da seguire", "line": "Sample: one learning goal.", "source": "sample",
                     "sfere": [sfera("studio", "Study", "da seguire", "Sample: 2 hours a week.", "Half an hour today (sample).")]},
        "vita": {"updated": d0, "status": "bene", "line": "Sample: time for yourself.", "source": "sample",
                 "sfere": [sfera("hobby", "Hobbies", "bene", "Sample: one active hobby.", "Plan the weekend (sample).")],
                 "todo": [{"titolo": "Sample to-do", "quando": "this week", "data": iso(today + dt.timedelta(days=5)), "priorita": "media", "fonte": "personal-tasks"}]},
        "stress-history": stress_history(today, R2),
        "body-signal": body_signal(today, R2),
        "night-factors": night_factors(today, R2),
        "corpo-history": [],
        "life-health-history": [],
        "weekly-summary": {"week": today.strftime("%G-W%V"), "from": iso(today - dt.timedelta(days=today.weekday() + 7)),
                           "to": iso(today - dt.timedelta(days=today.weekday() + 1)), "generatedAt": d0 + "T08:00",
                           "conclusion": ["Sample week: these texts are fake.", "Your agent rewrites them every Monday."],
                           "good": ["Sample: regular sleep."], "bad": ["Sample: little movement."], "improve": ["Sample: two workouts."]},
    }
    os.makedirs(a.out, exist_ok=True)
    wrote = 0
    for name, v in files.items():
        p = os.path.join(a.out, name + ".json")
        if os.path.exists(p) and not a.force:
            continue
        with open(p, "w", encoding="utf8") as fh:
            json.dump(v, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
        wrote += 1
    print("sample data: %d file(s) written to %s (today %s)" % (wrote, a.out, d0))


if __name__ == "__main__":
    main()
