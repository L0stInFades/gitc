#!/usr/bin/env python3
"""stress.py <workdir> [trials] [seed] -- does rerere really not care about
the rest of the file?

Each trial puts one of the twelve taught pairs on top of a random backlog
(random length, random symbols, heavily repetitive, including symbols and
arrangements the Collatz system can never produce), runs ONE unattended
sprint with the program trained on n=3, and checks the result against the
abstract machine.
"""
import os, random, subprocess, sys
import reference as ref

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
M = os.path.join(ROOT, "machine")
PROGRAM = os.path.join(ROOT, "program", "collatz.rr-cache")
ENV = dict(os.environ, GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_SYSTEM="/dev/null")
work = sys.argv[1]
trials = int(sys.argv[2]) if len(sys.argv) > 2 else 200
rng = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 1)

pairs = [tuple(l.split("\t")[:2]) for l in open(os.path.join(ROOT, "program", "collatz.lessons.tsv"))]
GAMMA = ["a", "b", "c", "TODO c", "TODO aa", "TODO a"]


def remainder():
    kind, n = rng.randrange(4), rng.choice([0, 0, 1, 1, 2, 3, 4, 5, 8, 13, 40])
    if kind == 0:  # uniform
        return [rng.choice(GAMMA)] * n
    if kind == 1:  # periodic
        unit = [rng.choice(GAMMA) for _ in range(rng.randint(1, 3))]
        return (unit * n)[:n]
    if kind == 2:  # two symbols
        ab = rng.sample(GAMMA, 2)
        return [rng.choice(ab) for _ in range(n)]
    return [rng.choice(GAMMA) for _ in range(n)]


bad = 0
for i in range(trials):
    x, y = rng.choice(pairs)
    q = [x, y] + remainder()
    repo = os.path.join(work, "s")
    subprocess.check_call([M + "/newrepo.sh", repo, "a", PROGRAM])
    open(os.path.join(repo, "backlog"), "w").write("".join(s + "\n-\n" for s in q))
    subprocess.check_call(["git", "-C", repo, "commit", "-qam", "a random backlog"], env=ENV)
    n = subprocess.check_output([M + "/sprint.sh", repo, "1"], env=ENV, text=True,
                                stderr=subprocess.DEVNULL).strip()
    got = open(os.path.join(repo, "backlog")).read().split("\n")[:-1][::2]
    out = ref.g(x, y)
    want = out[1:] + q[2:] + out[:1]
    if n != "1" or got != want:
        bad += 1
        print("FAIL", q, "->", got, "wanted", want, flush=True)
print("%d trials, %d failures" % (trials, bad))
open(os.path.join(HERE, "stress.out"), "w").write("%d %d\n" % (trials, bad))
