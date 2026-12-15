"""Run one original golden regression on the attached 15C node. No weight upload."""
import json, sys, time
from pathlib import Path
from upstream.m92p_llm_client import M92pLLMClient
base=Path(__file__).resolve().parent
def check(c):
    if c.rpc(14)["result"] != 0x2a9820a4: raise RuntimeError("model CRC")
    rows=[]
    for i, g in enumerate(json.loads((base/"upstream/golden_eval.json").read_text())):
        r=c.generate_burst(g["prompt_ids"],len(g["gen_ids"]))
        if r["gen_ids"]!=g["gen_ids"]: raise RuntimeError(f"mismatch {i}")
        print(i, len(r["gen_ids"]), round(r["tok_s_wall"],1), "tok/s",round(r["avg_pkg_mj"],3),"mJ/tok",flush=True)
        rows.append(r)
    if sum(len(r["gen_ids"]) for r in rows)!=593: raise RuntimeError()
    return rows
if __name__=="__main__":
    dest=base/"results"/sys.argv[1]
    if dest.exists(): raise FileExistsError(dest)
    c=M92pLLMClient()
    print(c.ping())
    rows=check(c)
    dest.write_text(json.dumps(dict(date=time.time(),rows=rows),indent=2)+"\n")
