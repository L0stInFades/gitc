#!/bin/sh
# failures.sh <scratchdir> -- three designs that do not work, and why.
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
W=${1:?scratch dir}; rm -rf "$W"; mkdir -p "$W"; cd "$W" || exit 2
new() { rm -rf r; git init -q -b main r; cd r; git config user.name x; git config user.email x@example.com
        git config rerere.enabled true; git config rerere.autoupdate true; }
tape() { for s in "$@"; do echo "$s"; done >f; }
both() {  # both: run edit $1 on branch bob, edit $2 on main, merge
  git checkout -q -B bob main; eval "$1"; git commit -qam bob >/dev/null
  git checkout -q main; eval "$2"; git commit -qam alice >/dev/null || printf "(Alice changed nothing) "
  git merge bob 2>&1 | grep -E 'CONFLICT|Merge made|Fast-forward|previous resolution|Recorded' | tr '\n' ' '; echo; }
wrap() { { echo "# BEGIN $1"; head -n "$2" f; echo "# END $1"; tail -n +$(($2 + 1)) f; } >.t; mv .t f; }

echo "== 1. Destructive developers: Alice rotates line 1 to the end, Bob deletes lines 2-3"
new; tape a b c d e f; git add f; git commit -qm init
printf 'mixed tape   a b c d e f : '
both 'sed -i "" 2,3d f' '{ tail -n +2 f; head -n 1 f; } >.t; mv .t f'
cd ..; new; tape a a a a a a; git add f; git commit -qm init
printf 'uniform tape a a a a a a : '
both 'sed -i "" 2,3d f' '{ tail -n +2 f; head -n 1 f; } >.t; mv .t f'
echo "   result: $(paste -sd' ' f)   (wanted a conflict; got 2 symbols silently deleted)"
cd ..

echo "== 2. Single-spaced tape: rerere replay needs the line AFTER the conflict to match"
new; tape a a x p q r; git add f; git commit -qm init
printf 'teach on   a a|x p q r : '; both 'wrap BOB 2' 'wrap ALICE 2'
{ echo RESOLVED; tail -n +10 f; } >.t; mv .t f; git add f; git commit -q --no-edit 2>/dev/null
tape a a x z z z; git commit -qam t2
printf 'replay on  a a|x z z z : '; both 'wrap BOB 2' 'wrap ALICE 2'; git reset -q --hard
tape a a y p q r; git commit -qam t3
printf 'replay on  a a|y p q r : '; both 'wrap BOB 2' 'wrap ALICE 2'; git reset -q --hard
cd ..

echo "== 3. Conflict at the BOTTOM of a double-spaced tape (append-in-place queue)"
sign() { echo "# signed: $1" >>f; }
new; tape a - b - a -; git add f; git commit -qm init
printf 'teach on   a b a|      : '; both 'sign BOB' 'sign ALICE'
{ grep -v -e '^[<=>]' -e signed f; echo RESOLVED; } >.t; mv .t f; git add f; git commit -q --no-edit 2>/dev/null
tape c - b - a -; git commit -qam t2
printf 'replay on  c b a|      : '; both 'sign BOB' 'sign ALICE'; git reset -q --hard
tape a - b - a - a -; git commit -qam t3
printf 'replay on  a b a a|    : '; both 'sign BOB' 'sign ALICE'; git reset -q --hard
