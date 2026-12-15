#!/usr/bin/env python3
"""mkpaper.py <workdir> -- turn measurements into paper/gen/*.tex.

Every number in the paper is produced here from results.csv, the trained
program, and the repositories left behind in <workdir>. Nothing is typed in.
"""
import csv, os, subprocess, sys, tempfile, time
import reference as ref

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
GEN = os.path.join(ROOT, "paper", "gen")
WORK = sys.argv[1]
ENV = dict(os.environ, GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_SYSTEM="/dev/null")
os.makedirs(GEN, exist_ok=True)


def sh(*a, **k):
    return subprocess.check_output(a, env=ENV, text=True, **k)


def tt(s):
    return r"\code{%s}" % s.replace("TODO ", r"TODO\,")


def num(x):
    return "{:,}".format(x).replace(",", "{,}")


# --- Table 1: the gate, straight from git merge-file -------------------
def merge(b, o, t):
    with tempfile.TemporaryDirectory() as d:
        for name, v in (("B", b), ("O", o), ("T", t)):
            open(os.path.join(d, name), "w").write("%d\n" % v)
        p = subprocess.run(["git", "merge-file", "-p", "O", "B", "T"], cwd=d,
                           env=ENV, capture_output=True, text=True)
        return p.stdout.strip() if p.returncode == 0 else None


rows = []
order = [(0, 0), (0, 1), (1, 0), (1, 1), (0, 2), (2, 0), (1, 2), (2, 1), (2, 2)]
for o, t in order:
    cells = []
    for b in (0, 1, 2):
        r = merge(b, o, t)
        cells.append(r"\textcolor{mark}{$\bot$}" if r is None else r"\code{%s}" % r)
        if 2 not in (b, o, t):  # Lemma 1, checked rather than trusted
            assert int(r) == int((1 - b) + o + t >= 2), (b, o, t, r)
    rows.append(r"\code{%d} & \code{%d} & %s \\" % (o, t, " & ".join(cells)))
    if (o, t) == (1, 1):
        rows.append(r"\addlinespace")
RULE = "\\bottomrule\n"  # \input must be the last thing in the tabular body
open(os.path.join(GEN, "gate.tex"), "w").write("\n".join(rows) + "\n" + RULE)

# --- Table 2: the program, as taught ------------------------------------
lessons = [l.rstrip("\n").split("\t") for l in
           open(os.path.join(ROOT, "program", "collatz.lessons.tsv"))]
cache = os.path.join(ROOT, "program", "collatz.rr-cache")
assert len(lessons) == len(os.listdir(cache)) == 12
for x, y, out in lessons:  # the tech lead taught what the theorem says
    assert ref.g(x, y) == out.split(" ; ")
open(os.path.join(GEN, "program.tex"), "w").write("".join(
    r"%d & %s & %s & %s \\" % (i + 1, tt(x), tt(y),
                              r"\ \ ".join(tt(o) for o in out.split(" ; "))) + "\n"
    for i, (x, y, out) in enumerate(lessons)) + RULE)
prog_bytes = sum(os.path.getsize(os.path.join(d, f))
                 for d, _, fs in os.walk(cache) for f in fs)

# --- Table 3: evaluation ---------------------------------------------------
R = [r for r in csv.DictReader(open(os.path.join(HERE, "results.csv")))]
full = sorted((r for r in R if ":" not in r["n"]), key=lambda r: int(r["n"]))
ns = [int(r["n"]) for r in full]
assert ns == list(range(1, len(ns) + 1)) and all(r["ok"] == "1" for r in R)
assert all(r["merges"] == r["replayed"] == r["sprints"] for r in full)  # no clean merge
open(os.path.join(GEN, "eval.tex"), "w").write("".join(
    r"%s & %s & %s & %s & %.1f & %d \\" % (
        r["n"], r["tag_steps"], num(int(r["conflicts"])), num(int(r["commits"])),
        float(r["seconds"]), round(int(r["git_bytes"]) / 1000)) + "\n" for r in full) + RULE)
S = lambda k: sum(int(r[k]) for r in full)
secs = sum(float(r["seconds"]) for r in full)
empty = int(full[0]["git_bytes"])  # n=1 performs no sprint
per_sprint = (S("git_bytes") - empty * len(full)) / S("sprints")

t = time.perf_counter()
for _ in range(20):
    for n in ns:
        ref.sprint_run("a" * n)
py_ms = (time.perf_counter() - t) / 20 * 1000

# --- Figure: the n=7 trace, read back from the repository ------------------
repo = os.path.join(WORK, "n7")
revs = sh("git", "-C", repo, "log", "--first-parent", "--reverse", "--format=%H",
          "--grep=^scrum: rotate", "main").split()
lens = [7] + [sh("git", "-C", repo, "show", r + ":backlog").count("\n") // 2 for r in revs]
open(os.path.join(GEN, "trace7.dat"), "w").write(
    "".join("%d %d\n" % p for p in enumerate(lens)))
peak = max(lens)

# --- Figure: what the history of a run looks like ---------------------------
graph = sh("git", "-C", os.path.join(WORK, "n2"), "log", "--graph",
           "--format=%h %s", "main").split("\n")
open(os.path.join(GEN, "gitlog.txt"), "w").write(
    "\n".join(l.rstrip() for l in graph[:13]) + "\n")

# --- training run ----------------------------------------------------------
log = open(os.path.join(WORK, "school", ".git", "standup.log")).read()
train_conf, train_rep = log.count("CONFLICT (content)"), log.count("previous resolution")
assert train_conf - train_rep == len(lessons) + 1  # +1: the halting conflict

big = ref.sprint_run("a" * 27)[1]
cps = S("conflicts") / secs
part = [r for r in R if r["n"].startswith("27:")]
note = ""
if part:
    p = part[-1]
    note = (r"We did run its first %s sprints (%.0f~s), on a backlog that reaches %s "
            r"records in that time; they agree with the reference, and throughput was "
            r"%.1f conflicts per second." % (num(int(p["sprints"])), float(p["seconds"]),
                                             num(int(p["peak_records"])),
                                             int(p["conflicts"]) / float(p["seconds"])))
stress_trials, stress_bad = map(int, open(os.path.join(HERE, "stress.out")).read().split())
assert stress_bad == 0
M = dict(
    StressTrials=num(stress_trials),
    GitVersion=sh("git", "--version").split()[2],
    Machine="2019 laptop (Intel Core i7-9750H, macOS~15)",
    NProg=str(len(lessons)), ProgBytes=num(prog_bytes), MaxN=str(ns[-1]),
    TotalSprints=num(S("sprints")), TotalConflicts=num(S("conflicts")),
    TotalCommits=num(S("commits")), TotalSeconds=num(round(secs)),
    CPS="%.1f" % cps, PyMillis="%.1f" % py_ms,
    Slowdown=num(int(round(secs * 1000 / py_ms, -3))),
    BytesPerSprint=num(int(round(per_sprint, -2))),
    TrainSprints=str(train_conf - 1), TrainReplayed=str(train_rep),
    RefLines=str(sum(1 for l in open(os.path.join(HERE, "reference.py")) if l.strip())),
    TraceLen=str(len(lens) - 1), TracePeakX=str(lens.index(peak)), TracePeakY=str(peak),
    BigSprints=num(len(big)), BigHours="%.1f" % (len(big) / cps / 3600),
    BigCommits=num(int(round(4 * len(big), -3))), BigNote=note,
)
open(os.path.join(GEN, "numbers.tex"), "w").write(
    "".join("\\newcommand{\\%s}{%s}\n" % kv for kv in M.items()))
for k, v in M.items():
    print("%-16s %s" % (k, v))
