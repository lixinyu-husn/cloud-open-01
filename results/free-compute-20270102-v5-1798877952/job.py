import concurrent.futures, hashlib, json, os, re, ssl, time, urllib.error, urllib.request
from pathlib import Path

CTX = ssl._create_unverified_context()
UA = "Mozilla/5.0 zhudong-cloud-proxy/5.0"
OUT = Path(os.environ.get("CLOUD_RESULT_DIR", "."))
Q1 = "一个盒子有3个红球2个蓝球，闭眼一次取2个。取到两个同色球的概率是多少？只输出最简分数，不要解释。"
Q2 = "掷一枚公平六面骰子两次，两次点数之和等于7的概率是多少？只输出最简分数，不要解释。"
Q3 = "鸡和兔共20只，共有56条腿。兔子有多少只？只输出一个整数，不要解释。"
BAD1 = r"(?<!\d)(7/10|3/5|1/2|3/10|1/5|1/10|2/3|5/7|0\.7|0\.6)(?!\d)"
BAD2 = r"(?<!\d)(1/12|1/3|1/4|5/36|1/9|1/5|1/2|2/9|1/36|5/12|0\.33|0\.25)(?!\d)"
BAD3 = r"(?<!\d)(12|14|16|6|10|18|20|28|32|40)(?!\d)"
T = [
 ("freeai/qwen-coder","https://api.free.ai/v1","qwen-coder"),
 ("freeai/deepseek-r1","https://api.free.ai/v1","deepseek-r1"),
 ("kilo/particle-1","https://ai-gateway.kilo.ai/api/v1","particle-ai/particle-1:free"),
 ("kilo/lfm-3-1.7b","https://ai-gateway.kilo.ai/api/v1","liquid/lfm-3-1.7b:free"),
 ("kilo/kilo-auto","https://ai-gateway.kilo.ai/api/v1","kilo-auto/free"),
 ("kilo/nemotron35","https://ai-gateway.kilo.ai/api/v1","nvidia/nemotron-3.5-lightning:free"),
 ("apisfreellm/free-ai","https://api.apisfreellm.com/v1","free-ai"),
 ("apillmfree/free-ai","https://api.apillmfree.com/v1","free-ai"),
 ("blockrun/nemotron-ultra","https://blockrun.ai/api/v1","nvidia/nemotron-3-ultra-550b"),
 ("blockrun/minimax-m31","https://blockrun.ai/api/v1","nvidia/minimax-m3.1-flash"),
]
def norm(s):
    s=(s or "").replace(" ","").replace("\\left","").replace("\\right","")
    return s.replace("\\dfrac","").replace("\\tfrac","").replace("\\frac","").replace("$$","").replace("\\(","").replace("\\)","")
def judge(txt,qn):
    s=norm(txt)
    if qn==1:
        return bool(re.search(r"(?<!\d)2[/\}]\{?5\}?(?!\d)",s) or "0.4" in s or "40%" in s) and not re.search(BAD1,s)
    if qn==2:
        return bool(re.search(r"(?<!\d)1[/\}]\{?6\}?(?!\d)",s) or "0.166" in s or "16.67%" in s) and not re.search(BAD2,s)
    s2=re.sub(r"\s+","",txt or "")
    return bool(re.search(r"(?<!\d)8(?!\d)",s2)) and not re.search(BAD3,s2)
def ask(base,model,q,tokens=512):
    body=json.dumps({"model":model,"messages":[{"role":"user","content":q}],"max_tokens":tokens,"stream":False}).encode()
    req=urllib.request.Request(base.rstrip("/")+"/chat/completions",data=body,
        headers={"Content-Type":"application/json","User-Agent":UA},method="POST")
    t0=time.time()
    r=urllib.request.urlopen(req,timeout=16,context=CTX)
    j=json.loads(r.read(8000).decode("utf-8","replace"))
    m=(j.get("choices") or [{}])[0].get("message") or {}
    txt=m.get("content") or m.get("reasoning_content") or ""
    return r.status,txt.strip(),int((time.time()-t0)*1000)
def check(t):
    name,base,model=t
    rec={"name":name,"base":base,"model":model}
    for qn,q in [(1,Q1),(2,Q2),(3,Q3)]:
        try:
            st,txt,ms=ask(base,model,q)
            rec["q%d"%qn]={"status":st,"ms":ms,"judge":bool(txt) and judge(txt,qn),"reply":txt[:80]}
            if st!=200 or not txt: break
        except urllib.error.HTTPError as e:
            rec["q%d"%qn]={"status":e.code,"judge":False,"err":e.read(120).decode("utf-8","replace").replace("\n"," ")[:100]}
            break
        except Exception as e:
            rec["q%d"%qn]={"status":0,"judge":False,"err":str(e)[:100]}
            break
    q=[rec.get("q%d"%i) or {} for i in (1,2,3)]
    rec["triple_pass"]=all(x.get("judge") for x in q)
    rec["dual_pass"]=bool(q[0].get("judge")) and bool(q[1].get("judge"))
    return rec

t0=time.time()
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
    checks=list(ex.map(check,T))
triple=[r for r in checks if r["triple_pass"]]
dual=[r for r in checks if r["dual_pass"]]
print("CLOUD_TRIPLE",[r["name"] for r in triple],"DUAL",[r["name"] for r in dual],flush=True)

# 真正执行本地注入的 prompts（payload.files 注入，不再浪费请求）
prompts=[x.strip() for x in (OUT/"prompts.txt").read_text(encoding="utf-8").splitlines() if x.strip()]
# 三级池：严格三题 -> 双题 -> HTTP200非空文本（仅文本任务兜底，数学判分不参与）
l3=[r for r in checks if r.get("q1",{}).get("status")==200 and r.get("q1",{}).get("reply")]
pool=[r for r in triple]+[r for r in dual if not r["triple_pass"]]+[r for r in l3 if not r["dual_pass"]]
answers=[]
tb=time.time()
sem=concurrent.futures.ThreadPoolExecutor(max_workers=3)
def one(item):
    i,p=item
    if not pool: return {"idx":i,"prompt":p,"ok":False,"err":"no_cloud_live_channel"}
    for k in range(min(9,len(pool))):
        c=pool[(i+k)%len(pool)]
        try:
            st,txt,ms=ask(c["base"],c["model"],p,tokens=600)
            if st==200 and txt:
                return {"idx":i,"prompt":p,"ok":True,"channel":c["name"],"ms":ms,"reply":txt[:400]}
        except Exception as e:
            last=str(e)[:100]
    return {"idx":i,"prompt":p,"ok":False,"err":"all_cloud_channels_failed"}
answers=list(sem.map(one,enumerate(prompts)))
sem.shutdown()
batch_sec=round(time.time()-tb,3)

# CPU 密集真计算：12,000,000 以内埃氏筛
N=12000000
t1=time.time()
sieve=bytearray(b"\x01")*(N+1)
sieve[0:2]=b"\x00\x00"
p=2
while p*p<=N:
    if sieve[p]: sieve[p*p::p]=b"\x00"*(((N-p*p)//p)+1)
    p+=1
prime_count=sum(sieve)
prime_sha16=hashlib.sha256(bytes(sieve)).hexdigest()[:16]
compute_sec=round(time.time()-t1,3)

out={"utc":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),
     "probe_total":len(checks),"triple_pass":len(triple),"dual_pass":len(dual),
     "triple_names":[r["name"] for r in triple],"dual_names":[r["name"] for r in dual],
     "probe_sec":round(time.time()-t0,3),"checks":checks,
     "batch_total":len(prompts),"batch_ok":sum(1 for a in answers if a["ok"]),
     "batch_sec":batch_sec,"answers":answers,
     "cpu_task":"sieve_eratosthenes_12M","prime_count":prime_count,
     "prime_sieve_sha16":prime_sha16,"compute_sec":compute_sec,
     "note":"v5 cloud proxy: cloud runner executes real user batch inference + CPU sieve with separate egress IP"}
(OUT/"cloud_batch_v5.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
print("FREE_COMPUTE_V5_CLOUD_OK",len(triple),len(checks),out["batch_ok"],out["batch_total"],prime_count,prime_sha16)
