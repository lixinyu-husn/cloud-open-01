import concurrent.futures, hashlib, json, os, re, ssl, time, urllib.error, urllib.request
from pathlib import Path

CTX = ssl._create_unverified_context()
UA = "Mozilla/5.0 zhudong-cloud-probe/4.0"
Q1 = "一个盒子有3个红球2个蓝球，闭眼一次取2个。取到两个同色球的概率是多少？只输出最简分数，不要解释。"
Q2 = "掷一枚公平六面骰子两次，两次点数之和等于7的概率是多少？只输出最简分数，不要解释。"
BAD1 = r"(?<!\d)(7/10|3/5|1/2|3/10|1/5|1/10|2/3|5/7|0\.7|0\.6)(?!\d)"
BAD2 = r"(?<!\d)(1/12|1/3|1/4|5/36|1/9|1/5|1/2|2/9|1/36|5/12|0\.33|0\.25)(?!\d)"
T = [
 ("freeai/mistral","https://api.free.ai/v1","mistral"),
 ("freeai/qwen3-8b","https://api.free.ai/v1","qwen3-8b"),
 ("freeai/qwen-coder","https://api.free.ai/v1","qwen-coder"),
 ("freeai/deepseek-r1","https://api.free.ai/v1","deepseek-r1"),
 ("kilo/intellect-4","https://ai-gateway.kilo.ai/api/v1","prime-intellect/intellect-4:free"),
 ("kilo/particle-1","https://ai-gateway.kilo.ai/api/v1","particle-ai/particle-1:free"),
 ("kilo/lfm-3-1.7b","https://ai-gateway.kilo.ai/api/v1","liquid/lfm-3-1.7b:free"),
 ("kilo/kilo-auto","https://ai-gateway.kilo.ai/api/v1","kilo-auto/free"),
 ("kilo/nemotron35","https://ai-gateway.kilo.ai/api/v1","nvidia/nemotron-3.5-lightning:free"),
 ("apisfreellm/free-ai","https://api.apisfreellm.com/v1","free-ai"),
 ("apillmfree/free-ai","https://api.apillmfree.com/v1","free-ai"),
 ("blockrun/nemotron-ultra","https://blockrun.ai/api/v1","nvidia/nemotron-3-ultra-550b"),
 ("blockrun/minimax-m31","https://blockrun.ai/api/v1","nvidia/minimax-m3.1-flash"),
 ("ovh/gpt-oss-20b","https://oai.endpoints.kepler.ai.cloud.ovh.net/v1","gpt-oss-20b"),
]
def norm(s):
    s=(s or "").replace(" ","").replace("\\left","").replace("\\right","")
    return s.replace("\\dfrac","").replace("\\tfrac","").replace("\\frac","").replace("$$","").replace("\\(","").replace("\\)","")
def judge(txt,qn):
    s=norm(txt)
    if qn==1:
        return bool(re.search(r"(?<!\d)2[/\}]\{?5\}?(?!\d)",s) or "0.4" in s or "40%" in s) and not re.search(BAD1,s)
    return bool(re.search(r"(?<!\d)1[/\}]\{?6\}?(?!\d)",s) or "0.166" in s or "16.67%" in s) and not re.search(BAD2,s)
def ask(base,model,q):
    body=json.dumps({"model":model,"messages":[{"role":"user","content":q}],"max_tokens":512,"stream":False}).encode()
    req=urllib.request.Request(base+"/chat/completions",data=body,
        headers={"Content-Type":"application/json","User-Agent":UA},method="POST")
    t0=time.time()
    r=urllib.request.urlopen(req,timeout=14,context=CTX)
    j=json.loads(r.read(6000).decode("utf-8","replace"))
    m=(j.get("choices") or [{}])[0].get("message") or {}
    txt=m.get("content") or m.get("reasoning_content") or ""
    return r.status,txt.strip(),int((time.time()-t0)*1000)
def run(t):
    name,base,model=t
    rec={"name":name,"base":base,"model":model}
    for qn,q in [(1,Q1),(2,Q2)]:
        try:
            st,txt,ms=ask(base,model,q)
            rec["q%d"%qn]={"status":st,"ms":ms,"judge":bool(txt) and judge(txt,qn),"reply":txt[:90]}
            if st!=200 or not txt: break
        except urllib.error.HTTPError as e:
            rec["q%d"%qn]={"status":e.code,"judge":False,"err":e.read(120).decode("utf-8","replace").replace("\n"," ")[:100]}
            break
        except Exception as e:
            rec["q%d"%qn]={"status":0,"judge":False,"err":str(e)[:100]}
            break
    a,b=rec.get("q1") or {},rec.get("q2") or {}
    rec["dual_pass"]=bool(a.get("judge")) and bool(b.get("judge"))
    rec["single_pass"]=bool(a.get("judge")) or bool(b.get("judge"))
    return rec

t0=time.time()
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
    rows=list(ex.map(run,T))
dual=[r["name"] for r in rows if r["dual_pass"]]
# CPU 密集真计算：8,000,000 以内埃氏筛
t1=time.time()
N=8000000
sieve=bytearray(b"\x01")*(N+1)
sieve[0:2]=b"\x00\x00"
p=2
while p*p<=N:
    if sieve[p]: sieve[p*p::p]=b"\x00"*(((N-p*p)//p)+1)
    p+=1
prime_count=sum(sieve)
prime_sha16=hashlib.sha256(bytes(sieve)).hexdigest()[:16]
out={"job":"free-compute-20270102-v4","utc":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),
     "probe_total":len(rows),"dual_pass":len(dual),"single_pass":sum(1 for r in rows if r["single_pass"]),
     "dual_names":dual,"probe_sec":round(time.time()-t0,3),
     "cpu_task":"sieve_eratosthenes_8M","prime_count":prime_count,
     "prime_sieve_sha16":prime_sha16,"compute_sec":round(time.time()-t1,3),
     "note":"cloud runner egress IP differs from local; cross-IP keyless availability check + CPU offload"}
out_dir=os.environ.get("CLOUD_RESULT_DIR")
if out_dir:
    Path(out_dir,"cloud_probe_v4.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
print("CLOUD_V4_DUAL",[ (r["name"],r["q1"].get("status"),r.get("q2",{}).get("status")) for r in rows])
print("FREE_COMPUTE_V4_CLOUD_OK",len(dual),len(rows),prime_count,prime_sha16)
