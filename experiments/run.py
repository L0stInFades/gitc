#!/usr/bin/env python3
"""run.py -- train once, then run the git machine unattended and check it.

  run.py train <workdir>            teach Collatz on n=3, save program/
  run.py eval  <workdir> n [n ...]  run without the tech lead, verify
                                    against reference.py, append results.csv
"""
import csv, os, shutil, subprocess, sys, time
import reference as ref

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
M = os.path.join(ROOT, "machine")
PROGRAM = os.path.join(ROOT, "program", "collatz.rr-cache")
ENV = dict(os.environ, GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_SYSTEM="/dev/null")


def git(repo, *a):
    return subprocess.check_output(("git", "-C", repo) + a, env=ENV, text=True)


def du(path):
    return sum(os.lstat(os.path.join(d, f)).st_size
               for d, _, fs in os.walk(path) for f in fs)


def run(repo, word, cache=None, techlead=False, cap=None):
    subprocess.check_call([M + "/newrepo.sh", repo, word] + ([cache] if cache else []))
    env = dict(ENV)
    if techlead:
        env.update(TECH_LEAD=M + "/techlead.py",
                   PROD=" ".join("%s=%s" % kv for kv in ref.COLLATZ.items()))
    t = time.time()
    out = subprocess.check_output([M + "/sprint.sh", repo] + ([str(cap)] if cap else []),
                                  env=env, text=True,
                                  stderr=subprocess.DEVNULL)
    dt = time.time() - t
    sprints = int(out.strip().split("\n")[-1])
    # execution trace = the backlog after every Scrum Master commit
    revs = git(repo, "log", "--first-parent", "--reverse", "--format=%H",
               "--grep=^scrum: rotate", "main").split()
    trace = [[l for l in git(repo, "show", r + ":backlog").split("\n")[:-1][::2]]
             for r in revs]
    log = open(os.path.join(repo, ".git", "standup.log")).read()
    return dict(sprints=sprints, secs=dt, trace=trace,
                final=open(os.path.join(repo, "backlog")).read().split("\n")[:-1][::2],
                conflicts=log.count("CONFLICT (content)"),
                replayed=log.count("using previous resolution"),
                commits=int(git(repo, "rev-list", "--count", "--all")),
                merges=int(git(repo, "rev-list", "--count", "--merges", "--all")),
                bytes=du(os.path.join(repo, ".git")))


def main():
    mode, work = sys.argv[1], sys.argv[2]
    os.makedirs(work, exist_ok=True)
    if mode == "train":
        r = run(os.path.join(work, "school"), "aaa", techlead=True)
        cache = os.path.join(work, "school", ".git", "rr-cache")
        for d in os.listdir(cache):  # keep only what a program needs
            t = os.path.join(cache, d, "thisimage")
            os.path.exists(t) and os.remove(t)
            if not os.path.exists(os.path.join(cache, d, "postimage")):
                shutil.rmtree(os.path.join(cache, d))  # the one nobody solved
        shutil.rmtree(PROGRAM, ignore_errors=True)
        os.makedirs(os.path.dirname(PROGRAM), exist_ok=True)
        shutil.copytree(cache, PROGRAM)
        shutil.copy(os.path.join(work, "school", ".git", "lessons"),
                    os.path.join(ROOT, "program", "collatz.lessons.tsv"))
        print("trained: %d sprints, %d conflicts, %d taught by hand, program = %d bytes in %d resolutions"
              % (r["sprints"], r["conflicts"], len(os.listdir(PROGRAM)),
                 du(PROGRAM), len(os.listdir(PROGRAM))))
        return
    path = os.path.join(HERE, "results.csv")
    new = not os.path.exists(path)
    with open(path, "a", newline="") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow("n tag_steps sprints conflicts replayed commits merges peak_records git_bytes seconds ok".split())
        for arg in sys.argv[3:]:  # "n", or "n:cap" to stop after cap sprints
            n, cap = (int(v) for v in (arg + ":0").split(":")[:2])
            repo = os.path.join(work, "n%d" % n)
            r = run(repo, "a" * n, cache=PROGRAM, cap=cap)
            _, steps = ref.tag_run("a" * n)
            q, trace, _ = ref.sprint_run("a" * n, limit=cap or 10**9)
            ok = (r["final"] == q and (cap or q == ["a"]) and r["trace"] == trace
                  and r["sprints"] == len(trace) and r["replayed"] == r["sprints"])
            peak = max([n] + [len(t) for t in trace])
            w.writerow([arg, steps, r["sprints"], r["conflicts"], r["replayed"], r["commits"],
                        r["merges"], peak, r["bytes"], "%.2f" % r["secs"], int(ok)])
            fh.flush()
            print("n=%d sprints=%d conflicts=%d secs=%.1f ok=%s" %
                  (n, r["sprints"], r["conflicts"], r["secs"], ok), flush=True)
            if n > 16:
                shutil.rmtree(repo, ignore_errors=True)


main()
