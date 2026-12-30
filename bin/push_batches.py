#!/usr/bin/env python3
"""Push the history newest-first in batches, checking each one is counted.

Reads .git/day-tips.txt ("DATE SHA" per day, newest first). Starts after the
day already on origin/main, pushes BATCH days at a time, then polls GitHub's
contribution data until the batch's commits are counted. Stops if a batch is
not counted within the wait limit, so nothing more is sent blind.
"""
import json
import subprocess
import sys
import time

BATCH_DAYS = int(sys.argv[1]) if len(sys.argv) > 1 else 30
PER_DAY = 42
TZ = '-08:00'
WAIT_LIMIT = 30 * 60

days = [l.split() for l in open('.git/day-tips.txt')]
subprocess.run(['git', 'fetch', '-q', 'origin'], check=True)
remote = subprocess.run(['git', 'rev-parse', 'origin/main'],
                        capture_output=True, text=True, check=True).stdout.strip()
idx = next(i for i, (_, sha) in enumerate(days) if sha == remote) + 1


def counted(oldest, newest):
    q = ('query{user(login:"daveed"){contributionsCollection('
         f'from:"{oldest}T00:00:00{TZ}",to:"{newest}T23:59:59{TZ}")'
         '{commitContributionsByRepository(maxRepositories:100)'
         '{repository{name} contributions{totalCount}}}}}')
    r = subprocess.run(['gh', 'api', 'graphql', '-f', f'query={q}'],
                       capture_output=True, text=True)
    if r.returncode:
        return -1
    repos = json.loads(r.stdout)['data']['user']['contributionsCollection'][
        'commitContributionsByRepository']
    return next((x['contributions']['totalCount'] for x in repos
                 if x['repository']['name'] == 'streak'), 0)


while idx < len(days):
    batch = days[idx:idx + BATCH_DAYS]
    newest, oldest, tip = batch[0][0], batch[-1][0], batch[-1][1]
    expected = len(batch) * PER_DAY
    subprocess.run(['git', 'push', '-q', 'origin', f'{tip}:refs/heads/main'],
                   check=True)
    start = time.time()
    while True:
        got = counted(oldest, newest)
        if got >= expected:
            print(f'{newest}..{oldest}: {got}/{expected} counted '
                  f'in {int(time.time() - start)}s', flush=True)
            break
        if time.time() - start > WAIT_LIMIT:
            print(f'STOP {newest}..{oldest}: only {got}/{expected} counted '
                  f'after {WAIT_LIMIT // 60} min', flush=True)
            sys.exit(1)
        time.sleep(20)
    idx += BATCH_DAYS

print('ALL DONE', flush=True)
