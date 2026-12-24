# Cloud Result: eff-20261224T164101-2

- status: **ok**
- finished: 2026-12-24T08:41:24+00:00
- duration: 0.06s
- files: 2

## Files
- `RESULT.json` (70 bytes)
- `job.py` (234 bytes)

## Log tail

```
{"n": 20000, "sum": 2666466670000, "at": "2026-12-24T08:41:24.596047"}

[stderr]
/home/runner/work/cloud-open-01/cloud-open-01/results/eff-20261224T164101-2/job.py:3: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
  out={'n':len(rows),'sum':sum(r['sq'] for r in rows),'at':datetime.datetime.utcnow().isoformat()}

```