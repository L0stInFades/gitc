#!/bin/sh
# sprint.sh REPO [MAX] -- two developers, a Scrum Master, git.
# Nobody in this file reads the backlog. If $TECH_LEAD is
# set it is asked about conflicts git has never seen before
# (training). Otherwise the machine halts there.
export GIT_CONFIG_GLOBAL=/dev/null
export GIT_CONFIG_SYSTEM=/dev/null
cd "$1" || exit 2
f=backlog n=0

claim() {  # fence off the first three lines, unread
  { echo "# BEGIN $1"; head -n 3 $f
    echo "# END $1";   tail -n +4 $f; } >.t && mv .t $f
  git commit -qam "$1: claim top of backlog"
}

while [ $n -lt ${2:-999999999} ]; do
  git checkout -q -B bob main && claim BOB
  git checkout -q main        && claim ALICE
  git merge bob >>.git/standup.log 2>&1  # CONFLICT. Always.
  if [ -n "$(git ls-files -u)" ]; then   # rerere drew a blank
    if [ -z "$TECH_LEAD" ] || ! $TECH_LEAD; then
      git merge --abort; git reset -q --hard HEAD~1
      break                              # HALT: get a human
    fi
  fi
  git commit -q --no-edit                # nobody read the diff
  { tail -n +3 $f; head -n 2 $f; } >.t && mv .t $f
  git commit -qam "scrum: rotate backlog" --allow-empty
  n=$((n + 1))
done
echo $n
