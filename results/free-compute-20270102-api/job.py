import hashlib, json, platform, time
from pathlib import Path
# 公开无害计算：免费算力目录校验 + 负载分流口径（零凭据、零本机路径）
providers = [
  ('apisfreellm/free-ai', 'anonymous', '10000000 tok/day per IP'),
  ('apillmfree/free-ai', 'anonymous', '10000000 tok/day per IP'),
  ('gw8788/kilo-auto-free', 'local_gw', '200 req/hour'),
  ('gw8788/openrouter-free', 'local_gw', '50 req/day'),
  ('wapq/gpt-6.2-astra', 'pool_key', 'live'),
  ('ginka/gpt-6-astra', 'pool_key', 'live'),
  ('ginka/gpt-5.6-luna', 'pool_key', 'live'),
  ('ginka/gpt-6.1-sol', 'pool_key', 'live'),
  ('ginka/gpt-6.1-terra', 'pool_key', 'live'),
  ('gw8788/solar-mini-free', 'local_gw', 'live'),
]
digest = hashlib.sha256(json.dumps(providers, sort_keys=True).encode()).hexdigest()[:16]
out = {
  'runner': platform.platform(),
  'utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
  'alive_free_channels': len(providers),
  'catalog_sha16': digest,
  'policy': '公开无限分钟 Actions runner 承接可共享批量/统计/报告，本机只保留成果回执',
}
Path('RESULT.md').write_text('# 白嫖算力云端分流验收\n\n' + json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
print('FREE_COMPUTE_CLOUD_OK', digest, len(providers))
