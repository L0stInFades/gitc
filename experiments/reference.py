#!/usr/bin/env python3
"""Reference semantics, in a language that has not been to a standup.

tag_run:    a plain 2-tag system.
sprint_run: the abstract sprint machine (rewrite top two records with g,
            then rotate one record to the back), with g compiled from the
            same productions. Returns the backlog after every sprint.
"""
import sys

COLLATZ = {"a": "bc", "b": "a", "c": "aaa"}


def tag_run(word, P=COLLATZ, limit=10**9):
    steps = 0
    while len(word) >= 2 and word[0] in P and steps < limit:
        word = word[2:] + P[word[0]]
        steps += 1
    return word, steps


def emit(w):
    return [w[0]] + (["TODO " + w[1:]] if len(w) > 1 else [])


def g(x, y, P=COLLATZ):
    if x.startswith("TODO "):
        return emit(x[5:]) + [y]
    if x in P and not y.startswith("TODO "):
        return emit(P[x])
    return None


def sprint_run(word, P=COLLATZ, limit=10**9):
    q, trace, used = list(word), [], set()
    while len(q) >= 2 and len(trace) < limit:
        out = g(q[0], q[1], P)
        if out is None:
            break
        used.add((q[0], q[1]))
        q = out[1:] + q[2:] + out[:1]
        trace.append(list(q))
    return q, trace, used


if __name__ == "__main__":
    print("n  tag_steps  sprints  peak_len  distinct_conflicts")
    for n in [int(a) for a in sys.argv[1:]] or range(1, 33):
        w, steps = tag_run("a" * n)
        q, trace, used = sprint_run("a" * n)
        assert "".join(q) == w == "a", (n, w, q)
        peak = max([n] + [len(t) for t in trace])
        print(n, steps, len(trace), peak, len(used))
