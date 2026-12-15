#!/usr/bin/env python3
"""techlead.py -- the only one who ever reads the backlog.

Called (cwd = repo) when git meets a merge conflict rerere cannot resolve.
Resolves it according to a 2-tag system given as PROD="a=bc b=a c=aaa",
stages the file, and logs the lesson. `git commit` then lets rerere
record the resolution, after which the tech lead is never asked again
about this particular conflict. Exit status 1 = "I don't know either".
"""
import os, subprocess, sys

P = dict(kv.split("=") for kv in os.environ["PROD"].split())
SEP = "-"

lines = open("backlog").read().split("\n")[:-1]
try:
    lo, mid = lines.index("<<<<<<< HEAD"), lines.index("=======")
    hi = next(i for i, l in enumerate(lines) if l.startswith(">>>>>>> "))
    ours = lines[lo + 2 : mid - 1]  # drop the BEGIN/END fence
    assert lo == 0 and len(ours) == 3 and ours[1] == SEP
    x, y = ours[0], ours[2]
except (ValueError, StopIteration, AssertionError):
    sys.exit(1)


def emit(word):  # first symbol now, the rest as a TODO
    return [word[0]] + (["TODO " + word[1:]] if len(word) > 1 else [])


if x.startswith("TODO "):  # keep working through the TODO; y survives
    out = emit(x[5:]) + [y]
elif x in P and P[x] and not y.startswith("TODO "):  # tag step: eat x, y
    out = emit(P[x])
else:
    sys.exit(1)

res = []
for o in out:
    res += [o, SEP]
res = res[:-1] + lines[hi + 1 :]
open("backlog", "w").write("\n".join(res) + "\n")
subprocess.check_call(["git", "add", "backlog"])
with open(os.environ.get("LESSONS", ".git/lessons"), "a") as fh:
    fh.write("%s\t%s\t%s\n" % (x, y, " ; ".join(out)))
