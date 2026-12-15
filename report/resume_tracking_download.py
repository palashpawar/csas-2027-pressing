# Same download as scripts/01_download.py --tracking, eight at a time, leagues interleaved. Prints ids and status only.
import sys, itertools, time, threading
sys.path.insert(0, ".")
from concurrent.futures import ThreadPoolExecutor
from csas import api
from csas.config import RAW
local=threading.local()
def one(i):
    if not hasattr(local,"c"): local.c=api.client()
    t=time.time(); s=api.download_match(local.c,i,tracking=True); print(i,s["tracking.jsonl"],f"{time.time()-t:.0f}s",flush=True)
c=api.client(); L=[[m["id"] for m in api.matches(c,e)] for e in (892,1093)]
order=[i for pair in itertools.zip_longest(*L) for i in pair if i]
has=lambda i:(RAW/str(i)/"dynamic_events.csv").exists(); todo=lambda: [i for i in order if has(i) and not (RAW/str(i)/"tracking.jsonl").exists()]
for _ in range(2):   # second pass picks up matches whose events arrived meanwhile
    q=todo(); print("to download:",len(q),flush=True)
    with ThreadPoolExecutor(6) as ex: list(ex.map(one,q))
print("finished; missing:",len(todo()))
