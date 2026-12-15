#!/bin/sh
# newrepo.sh <dir> <word> [rr-cache-to-install]
# Create a repository whose backlog holds <word>, one symbol per record.
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
prog=${3:+$(cd "$3" && pwd)}  # absolute, before we cd away
rm -rf "$1" && mkdir -p "$1" && cd "$1" || exit 2
git init -q -b main .
git config user.name "A. Developer"
git config user.email dev@example.com
git config rerere.enabled true       # remember every fight
git config rerere.autoupdate true    # ...and stage the outcome
git config merge.conflictStyle merge
git config gc.auto 0
echo "$2" | fold -w 1 | while read -r s; do echo "$s"; echo -; done >backlog
git add backlog && git commit -qm "initial backlog"
[ -n "$prog" ] && mkdir -p .git/rr-cache && cp -R "$prog"/. .git/rr-cache/
exit 0
