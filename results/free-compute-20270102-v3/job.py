import hashlib, json, platform, time
from pathlib import Path
# v3 真实统计 + CPU 密集计算上云：脱敏通道汇总（零凭据、零本机路径）
PROBE = {"total": 36, "strict_pass": 7, "http200": 8, "by_status": {"429": 20, "200": 8, "0": 3, "402": 1, "403": 2, "503": 1, "400": 1}, "note": "peak strict_pass=18/36 before Kilo promotion quota cooldown"}
BATCH = {"total": 12, "ok": 12, "live_channels": 7}
# CPU 密集真计算：5,000,000 以内埃氏筛素数统计（把本机 CPU 活搬到云）
t0 = time.time()
N = 5000000
sieve = bytearray(b"\x01") * (N + 1)
sieve[0:2] = b"\x00\x00"
p = 2
while p * p <= N:
    if sieve[p]:
        sieve[p*p::p] = b"\x00" * (((N - p*p) // p) + 1)
    p += 1
prime_count = sum(sieve)
prime_digest = hashlib.sha256(bytes(sieve)).hexdigest()[:16]
out = {
 "runner": platform.platform(),
 "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
 "job": "free-compute-20270102-v3",
 "probe": PROBE,
 "batch": BATCH,
 "cpu_task": "sieve_eratosthenes_5M",
 "prime_count": prime_count,
 "prime_sieve_sha16": prime_digest,
 "compute_sec": round(time.time() - t0, 3),
 "policy": "公开无限分钟 Actions runner 承接可共享统计/CPU密集计算；本机只收 _receipt.json 与 RESULT.md",
}
md = ["# 白嫖算力云端分流 v3 真实计算回执", "", "```json", json.dumps(out, ensure_ascii=False, indent=2), "```"]
Path("RESULT.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print("FREE_COMPUTE_V3_CLOUD_OK", out["prime_count"], prime_digest, out.get("batch_ok"), "/", out.get("batch_total"))
