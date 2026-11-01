#!/bin/bash
# 2-player duels on the LOCAL server: each pair plays N games concurrently.
cd "$(dirname "$0")/.."
N=${N:-4}; EXP=${EXP:-corpera}
for pair in "$@"; do TM_TIMEOUT=900 python3 tests/tournament.py $N "$pair" $EXP > /tmp/ladder_$pair.json 2>&1 & done
wait
for pair in "$@"; do python3 -c "import json;d=json.load(open('/tmp/ladder_$pair.json'));print('$pair', {k:(v['wins'],v['avg_vp']) for k,v in d['table'].items()}, 'err' if d['errors'] else '')"; done
