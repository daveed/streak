# streak

42 commits a day, for fun.

- `bin/generate.py` builds the backfill with `git fast-import`, newest day
  first, so pushing a prefix of the chain publishes recent days first.
- `bin/push_batches.py` pushes it in batches under 1,000 commits and waits
  until GitHub has counted each batch. GitHub appears to count at most
  1,000 commits per push; anything past that never shows on the graph.
- `.github/workflows/daily.yml` adds 42 commits every day.
