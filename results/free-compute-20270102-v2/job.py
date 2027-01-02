import hashlib, json, platform, statistics, time
from pathlib import Path
# 真实统计 + CPU 密集计算上云：脱敏通道探测结果（零凭据、零本机路径）
rows = [
 ('kilo_gw/nemotron35','anonymous',200,5748,False),('kilo_gw/kilo-auto','anonymous',200,2072,True),
 ('kilo_gw/openrouter-free','anonymous',503,505,False),('blockrun/nemotron-ultra','anonymous',429,960,False),
 ('blockrun/nemotron35','anonymous',429,1044,False),('blockrun/minimax-m31','anonymous',429,1045,False),
 ('tensornet/qwen3-14b','anonymous',200,1696,False),('ovh/gpt-oss-120b','anonymous',429,921,False),
 ('ovh/qwen35-397b','anonymous',429,1068,False),('horde/L3-8B','anonymous',200,18455,False),
 ('pollinations/nemotron','anonymous',404,1080,False),('grexlabs/auto:free','anonymous',403,877,False),
 ('empero/glm-5.3-flash','anonymous',503,1517,False),('apisfreellm/free-ai','anonymous',200,3440,True),
 ('apillmfree/free-ai','anonymous',200,2947,True),('gw8788/kilo-auto-free','local_gw',200,1849,True),
 ('gw8788/solar-mini-free','local_gw',200,1109,False),('gw8788/openrouter-free','local_gw',503,1734,False),
 ('gw8788/nemotron-3.5-lightning','local_gw',200,5218,True),('llm7/codestral-latest','anonymous',400,822,False),
 ('clod/gemma-4-31b-it','anonymous',403,1344,False),('wapq/gpt-6.2-astra','pool_key',200,3004,True),
 ('ginka/gpt-5.6-luna','pool_key',200,2245,True),('ginka/gpt-6-astra','pool_key',200,1425,True),
 ('ginka/gpt-6.1-sol','pool_key',200,2043,True),('ginka/gpt-6.1-terra','pool_key',200,4189,True),
]
by_kind = {}
for name, kind, st, ms, ok in rows:
    d = by_kind.setdefault(kind, {'total':0,'strict_pass':0,'http200':0,'ms':[]})
    d['total'] += 1
    d['strict_pass'] += int(ok)
    d['http200'] += int(st == 200)
    if st == 200:
        d['ms'].append(ms)
for d in by_kind.values():
    d['median_ms'] = round(statistics.median(d['ms']), 1) if d['ms'] else None
    del d['ms']
# CPU 密集真计算：2,000,000 以内埃氏筛素数统计（把本机 CPU 活搬到云）
t0 = time.time()
N = 2000000
sieve = bytearray(b'\x01') * (N + 1)
sieve[0:2] = b'\x00\x00'
p = 2
while p * p <= N:
    if sieve[p]:
        sieve[p*p::p] = b'\x00' * (((N - p*p) // p) + 1)
    p += 1
prime_count = sum(sieve)
prime_digest = hashlib.sha256(bytes(sieve)).hexdigest()[:16]
out = {
 'runner': platform.platform(),
 'utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
 'channels_total': len(rows),
 'strict_pass': sum(1 for r in rows if r[4]),
 'http200': sum(1 for r in rows if r[2] == 200),
 'by_kind': by_kind,
 'cpu_task': 'sieve_eratosthenes_2M',
 'prime_count': prime_count,
 'prime_sieve_sha16': prime_digest,
 'compute_sec': round(time.time() - t0, 3),
 'policy': '公开无限分钟 Actions runner 承接可共享统计/CPU密集计算，本机只收 _receipt.json 与 RESULT.md',
}
md = ['# 白嫖算力云端分流 v2 真实计算回执','', '```json', json.dumps(out, ensure_ascii=False, indent=2), '```']
Path('RESULT.md').write_text(chr(10).join(md) + chr(10), encoding='utf-8')
print('FREE_COMPUTE_V2_CLOUD_OK', out['strict_pass'], out['prime_count'], prime_digest)
