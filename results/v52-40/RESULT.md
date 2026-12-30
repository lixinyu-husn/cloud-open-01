# Cloud Result: v52-40

- status: **failed**
- finished: 2026-12-30T03:36:54+00:00
- duration: 0.06s
- files: 1

## Files
- `job.py` (11145 bytes)

## Log tail

```

[stderr]
Traceback (most recent call last):
  File "/home/runner/work/cloud-open-01/cloud-open-01/results/v52-40/job.py", line 199, in <module>
    SPEC = {"domain": "software_nix", "category": "software", "base": "https://search.nixos.org/backend/latest-42-nixos-25.05/packages?query={q}&size=100&from={start}", "kind": "json_path", "path": "packages", "regex": {"id": "pname", "title": "pname", "summary": "description", "url": "attribute", "version": "version"}, "fields": {}, "queries": ["artificial intelligence", "machine learning", "open source", "climate change", "quantum computing", "biotechnology", "robotics", "cybersecurity"], "pages": 2, "cloud": true, "bot": false, "prefix": "", "opts": {}, "note": "v51 401，云端重试"}
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     ^^^^
NameError: name 'true' is not defined. Did you mean: 'True'?

```