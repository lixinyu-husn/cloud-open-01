# Cloud Result: v52-10

- status: **failed**
- finished: 2026-12-30T03:34:50+00:00
- duration: 0.05s
- files: 1

## Files
- `job.py` (10968 bytes)

## Log tail

```

[stderr]
Traceback (most recent call last):
  File "/home/runner/work/cloud-open-01/cloud-open-01/results/v52-10/job.py", line 199, in <module>
    SPEC = {"domain": "knowledge_wikimedia_dumps", "category": "text", "base": "https://dumps.wikimedia.org/enwiki/latest/", "kind": "html_regex", "path": "", "regex": "href=\"([^\"]+\\.xml\\.gz)\"|href=\"([^\"]+\\.sql\\.gz)\"", "fields": {}, "queries": ["dump"], "pages": 1, "cloud": true, "bot": true, "prefix": "https://dumps.wikimedia.org/enwiki/latest/", "opts": {}, "note": "维基媒体官方全量 dump 清单"}
                                                                                                                                                                                                                                                                                             ^^^^
NameError: name 'true' is not defined. Did you mean: 'True'?

```