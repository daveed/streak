#!/usr/bin/env python3
"""Build a commit history with a fixed number of commits per day.

Newest day first: the root commit is the newest date and each later commit
goes back in time. Pushing a prefix of the chain therefore publishes the most
recent days first.

Usage: generate.py START END [--per-day 42] [--tz -0800]
  START is the newest date, END the oldest (YYYY-MM-DD), inclusive.
Writes the commits with git fast-import onto refs/heads/main and prints
"DATE SHA" for the last commit of each day to stdout.
"""
import argparse
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone


def main():
    p = argparse.ArgumentParser()
    p.add_argument('start')
    p.add_argument('end')
    p.add_argument('--per-day', type=int, default=42)
    p.add_argument('--tz', default='-0800')
    p.add_argument('--name', required=True)
    p.add_argument('--email', required=True)
    a = p.parse_args()

    start = date.fromisoformat(a.start)
    end = date.fromisoformat(a.end)
    sign = -1 if a.tz[0] == '-' else 1
    tz = timezone(sign * timedelta(hours=int(a.tz[1:3]),
                                   minutes=int(a.tz[3:5])))

    out = []
    mark = 0
    day_marks = []
    day = start
    while day >= end:
        # Commits between 11:40 and 12:21 local time, well inside the day.
        for i in range(a.per_day):
            mark += 1
            ts = int(datetime(day.year, day.month, day.day, 11, 40, tzinfo=tz)
                     .timestamp()) + i * 60
            content = f'{day.isoformat()} #{i + 1}\n'.encode()
            msg = f'{day.isoformat()} #{i + 1}'.encode()
            ident = f'{a.name} <{a.email}> {ts} {a.tz}'.encode()
            out.append(b'commit refs/heads/main\n')
            out.append(b'mark :%d\n' % mark)
            out.append(b'author ' + ident + b'\n')
            out.append(b'committer ' + ident + b'\n')
            out.append(b'data %d\n%s\n' % (len(msg), msg))
            if mark > 1:
                out.append(b'from :%d\n' % (mark - 1))
            out.append(b'M 100644 inline streak.txt\n')
            out.append(b'data %d\n%s\n' % (len(content), content))
        day_marks.append((day, mark))
        day -= timedelta(days=1)

    marks_file = '.git/streak-marks'
    subprocess.run(['git', 'fast-import', '--quiet',
                    f'--export-marks={marks_file}'],
                   input=b''.join(out), check=True)
    marks = dict(line.split() for line in open(marks_file))
    for d, m in day_marks:
        print(d.isoformat(), marks[f':{m}'])


if __name__ == '__main__':
    sys.exit(main())
