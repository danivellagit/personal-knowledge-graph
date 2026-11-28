"""activity_lib.py: shared code for the activity capture hook and the nightly backfill.

Part of the Agent OS standard (agents/README.md, "The activity log").

Reads and edits activity files (agents/<slug>/log/activities/YYYY/MM/*.md, agents/README.md, "The activity log")
without losing anything an agent or a person wrote by hand: a field is only written when it is
missing, empty or UNKNOWN, or when it still holds the exact value this code wrote last time. Lists
(`links`, `files_touched`, `commits`) are only ever extended, never shortened.

Standard library only.
"""
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone

try:  # times are written in AGENT_OS_TZ (an IANA name, e.g. "Europe/London"); default: the machine's zone
    from zoneinfo import ZoneInfo
    ROME = ZoneInfo(os.environ["AGENT_OS_TZ"]) if os.environ.get("AGENT_OS_TZ") else None
except Exception:
    ROME = None

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import agent_os as A  # noqa: E402

A.ROOT = ROOT
EMPTY = (None, "", [], "UNKNOWN", "unknown")
ACT_NAME = re.compile(r"^(\d{4}-\d{2}-\d{2})_(\d{4})_.+\.md$")
HEX = re.compile(r"\b(?=[0-9a-f]*[a-f])[0-9a-f]{7,40}\b")  # at least one letter: a token count is not a hash


def is_empty(v):
    return v in EMPTY or (isinstance(v, list) and all(x in EMPTY for x in v))


def git(*args, root=None):
    try:
        out = subprocess.run(["git", "-C", root or ROOT, *args], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout if out.returncode == 0 else None


def agents(root=None):
    adir = os.path.join(root or ROOT, "agents")
    return sorted(s for s in os.listdir(adir)
                  if not s.startswith("_") and os.path.isdir(os.path.join(adir, s))
                  and os.path.isfile(os.path.join(adir, s, "AGENT.md")))


def agent_node(slug, root=None):
    """The agent's person node from its AGENT.md (`node:`), as a [[link]]; UNKNOWN when it has none."""
    p = os.path.join(root or ROOT, "agents", slug, "AGENT.md")
    try:
        meta = A.parse_frontmatter(open(p, encoding="utf-8").read())[0]
    except OSError:
        return "UNKNOWN"
    nodes = A.slugs(meta.get("node"))
    if nodes:
        return f"[[{nodes[0]}]]"
    return meta.get("persona") or slug  # the personal agents have no node: their name


def person_by_email(email, root=None):
    """One user in this repo: every commit and session is the owner's, data/_me.md."""
    return "_me" if email else ""


# ---------------------------------------------------------------- time

def parse_ts(s):
    if not s or not isinstance(s, str) or s in EMPTY:
        return None
    try:
        d = datetime.fromisoformat(s.strip().strip("\"'").replace("Z", "+00:00"))
    except ValueError:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=ROME or timezone.utc)
    return d


def rome(d):
    return d.astimezone(ROME) if ROME else d.astimezone()


def iso(d):
    return rome(d).replace(microsecond=0).isoformat()


# ---------------------------------------------------------------- frontmatter editing

def split(text):
    """(frontmatter lines, body) or (None, text) when the file has no frontmatter."""
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
    if not m:
        return None, text
    return m.group(1).split("\n"), m.group(2)


def _block(lines, key):
    """Index range [i, j) of a top-level key and its indented continuation lines, or None."""
    for i, ln in enumerate(lines):
        if re.match(rf"^{re.escape(key)}\s*:", ln):
            j = i + 1
            while j < len(lines) and (lines[j].startswith((" ", "\t")) or (not lines[j].strip() and j + 1 < len(lines) and lines[j + 1].startswith((" ", "\t")))):
                j += 1
            return i, j
    return None


def _q(v):
    s = str(v)
    if s in ("UNKNOWN",) or re.fullmatch(r"-?\d+", s) or re.fullmatch(r"\d{4}-\d{2}-\d{2}T[\d:]+(\.\d+)?([+-]\d{2}:\d{2}|Z)?", s) \
            or re.fullmatch(r"[A-Za-z0-9_.:/-]+", s):
        return s
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def render(key, value):
    if isinstance(value, list):
        if not value:
            return [f"{key}: []"]
        return [f"{key}:"] + [f"  - {_q(x)}" for x in value]
    return [f"{key}: {_q(value)}"]


def set_field(lines, key, value):
    b = _block(lines, key)
    new = render(key, value)
    if b:
        lines[b[0]:b[1]] = new
    else:
        lines.extend(new)
    return lines


def dump(lines, body):
    return "---\n" + "\n".join(lines) + "\n---\n" + body


# ---------------------------------------------------------------- activities on disk

def activity_files(slug, root=None):
    base = os.path.join(root or ROOT, "agents", slug, "log", "activities")
    out = []
    for dirpath, _, files in os.walk(base):
        for f in files:
            if ACT_NAME.match(f):
                out.append(os.path.join(dirpath, f))
    return sorted(out)


def read(path):
    try:
        text = open(path, encoding="utf-8").read()
    except OSError:
        return {}, "", ""
    return A.parse_frontmatter(text)[0], text, path


def find_by_session(slug, sid, root=None):
    hits = []
    for p in activity_files(slug, root):
        fm, _, _ = read(p)
        if str(fm.get("source_session") or "").strip() == sid:
            hits.append(p)
    return hits


def merge_fields(path, values, lists, last=None):
    """Upsert `values` (scalars) and extend `lists` in the activity at `path`, keeping hand-filled values.

    A scalar is written when the file's value is empty / UNKNOWN, or when it equals `last[key]`,
    the value this code wrote on its previous run (so cumulative numbers like tokens can grow
    without ever overwriting a value somebody typed). Returns the scalars actually written.
    """
    last = last or {}
    text = open(path, encoding="utf-8").read()
    lines, body = split(text)
    if lines is None:
        return {}
    fm = A.parse_frontmatter(text)[0]
    written = {}
    for k, v in values.items():
        if v in (None, ""):
            continue
        cur = fm.get(k)
        if is_empty(cur) or (k in last and str(cur) == str(last[k])):
            if str(cur) != str(v):
                set_field(lines, k, v)
            written[k] = v
    for k, items in lists.items():
        cur = A.as_list(fm.get(k))
        cur = [c for c in cur if c not in EMPTY]
        add = [x for x in items if x and x not in cur]
        if add:
            set_field(lines, k, cur + add)
    new = dump(lines, body)
    if new != text:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(new)
    return written


def referenced_hashes(paths):
    """Every hex token of 7+ chars mentioned in these files (commit hashes in links, bodies, tables)."""
    seen = set()
    for p in paths:
        try:
            text = open(p, encoding="utf-8").read()
        except OSError:
            continue
        seen.update(HEX.findall(text))
        # A hash made only of digits (it happens) counts when it is listed in `commits` or `links`.
        fm = A.parse_frontmatter(text)[0]
        for k in ("commits", "links"):
            for v in A.as_list(fm.get(k)):
                seen.update(re.findall(r"\b[0-9a-f]{7,40}\b", str(v)))
        seen.update(re.findall(r"`([0-9a-f]{7,40})`", text))
    return seen


def covered_by_hash(sha, tokens):
    return any(sha.startswith(t) for t in tokens if len(t) >= 7)


def activity_windows(slug, root=None, include_reconstructed=False):
    """(start, end, path) for every activity whose start is known. No end: the rest of that day (Rome)."""
    out = []
    for p in activity_files(slug, root):
        fm, _, _ = read(p)
        if not include_reconstructed and str(fm.get("source") or "") == "reconstructed-from-git":
            continue
        s = parse_ts(fm.get("started_at"))
        if not s:
            m = ACT_NAME.match(os.path.basename(p))
            try:
                s = datetime.strptime(m.group(1) + m.group(2), "%Y-%m-%d%H%M").replace(tzinfo=ROME or timezone.utc)
            except Exception:
                continue
        e = parse_ts(fm.get("ended_at"))
        if not e or e < s:
            e = rome(s).replace(hour=23, minute=59, second=59)
        out.append((s, e, p))
    return out


def activity_days(slug, root=None):
    return {ACT_NAME.match(os.path.basename(p)).group(1) for p in activity_files(slug, root)}


def agent_commits(slug, since=None, root=None):
    """Non-merge commits that touched agents/<slug>/ outside log/ (a log-only commit is not work), oldest first.

    Each: {sha, at (datetime), author, email, subject, files (only the agent's)}.
    """
    args = ["log", "--no-merges", "--reverse", "--name-only", "--format=%x1e%H%x1f%aI%x1f%an%x1f%ae%x1f%s"]
    if since:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", since):
            since += "T00:00:00"  # a bare date would mean "that date at the current time of day" to git
        args.append(f"--since={since}")
    out = git(*args, "--", f"agents/{slug}", f":(exclude)agents/{slug}/log", root=root) or ""
    # Here most of an agent's work lands in data/ (a meal, a deadline, a lab result), committed with
    # its name as the prefix ("fitness-coach: ...", "Rowan: ..."). Those commits are its work too.
    prefixes = commit_prefixes(slug, root)
    if prefixes:
        rx = "^(" + "|".join(re.escape(x) for x in prefixes) + ")( [^:]{0,30})?:"
        out += git(*args, "-i", "-E", f"--grep={rx}", root=root) or ""
    commits, seen = [], set()
    for rec in out.split("\x1e"):
        rec = rec.strip("\n")
        if not rec:
            continue
        head, _, files = rec.partition("\n")
        parts = head.split("\x1f")
        if len(parts) < 5:
            continue
        sha, at, an, ae, subj = parts[:5]
        if sha in seen:
            continue
        seen.add(sha)
        commits.append({"sha": sha, "at": parse_ts(at), "author": an, "email": ae, "subject": subj,
                        "files": [f for f in files.split("\n") if f.strip()]})
    commits.sort(key=lambda c: c["at"] or datetime.min.replace(tzinfo=timezone.utc))
    return commits


def commit_prefixes(slug, root=None):
    """The slug, the call names and `commit_prefixes:` of the manifest: what its commits start with."""
    p = os.path.join(root or ROOT, "agents", slug, "AGENT.md")
    try:
        meta = A.parse_frontmatter(open(p, encoding="utf-8").read())[0]
    except OSError:
        return [slug]
    out = [slug] + [n for n in A.as_list(meta.get("names")) if n and " " not in n.strip()]
    out += A.as_list(meta.get("commit_prefixes"))
    return sorted({x.strip() for x in out if x and x.strip()})


def uncovered(slug, commits, root=None, slack_min=30):
    """The commits no activity covers: not referenced by hash and outside every activity's time window."""
    files = activity_files(slug, root)
    tokens = referenced_hashes(files)
    wins = activity_windows(slug, root)
    slack = timedelta(minutes=slack_min)
    out = []
    for c in commits:
        if covered_by_hash(c["sha"], tokens):
            continue
        if c["at"] and any(s - slack <= c["at"] <= e + slack for s, e, _ in wins):
            continue
        out.append(c)
    return out
