"""Continue an ended arm64 process on the M92p, then return to a new process."""
import json
import platform
import subprocess
import sys
import struct
from link18 import BASE,MODEL,UP,RESULTS,Chip,ensure,packed,unpacked,REQ_FMT,REP_FMT
from upstream.m92p_llm_client import bpe_encode_pure

def host(prompt, count):
    # The last visible token is still due as input. The worker exits before we return.
    ensure(0<count and len(prompt)+count-1<=255,"host context")
    p=subprocess.run([str(BASE/"build/host"),str(MODEL),str(len(prompt)),str(count-1)],
                     input=" ".join(map(str,prompt)),text=True,check=True,capture_output=True)
    ids,signatures=[list(map(int,l.split())) for l in p.stdout.splitlines()]
    ensure(len(ids)==count and len(signatures)==12,"host response")
    return ids,signatures

def wipe(chip):
    chip.call(21,3,expect=0)
    chip.call(27,expect=0)

def run(chip,prompt,cut,device_count,tail_count,reference=None):
    emitted,source_crc=host(prompt,cut)
    ensure(1 not in emitted,"end before cut")
    # Only the public transcript is used for resumption. No hidden or future ID.
    prefix=prompt+emitted
    n=len(prefix)-1
    data=packed(prefix[:-1])
    wipe(chip)
    replay=chip.replay(unpacked(data,n),9)
    chip.call(27,expect=n)
    recovered_crc=chip.signature()
    records=chip.burst(prefix[-1],device_count)
    middle=[r[0] for r in records]
    chip.call(27,expect=n+len(middle))
    end_crc=chip.signature()
    wipe(chip)
    returned=[]
    if tail_count:
        ensure(len(middle)==device_count and 1 not in middle,"early EOS")
        # Fresh worker gets only the public tokens, including the last visibly emitted ID.
        transcript=prefix+middle
        returned,_=host(unpacked(packed(transcript),len(transcript)),tail_count)
        if 1 in returned: returned=returned[:returned.index(1)+1]
    result=emitted+middle+returned
    # Compute controls afterwards. None of these data is sent to the device.
    continuous,_=host(prompt,len(result))
    if reference is not None: ensure(result==reference,"golden mismatch")
    else: ensure(result[-1]==1,"incomplete story")
    _,at_return=host(prompt,cut+len(middle))
    ensure(continuous==result,"generated IDs differ")
    ensure(source_crc==recovered_crc and end_crc==at_return,"cross-ISA CRC mismatch")
    print("history",n,"bytes",len(data),"KV CRCs",24,"matched; output lengths",
          cut,len(middle),len(returned),"all IDs exact",flush=True)
    return dict(prompt=prompt,emitted=emitted,history=data.hex(),pending=prefix[-1],
                n=n,model_kv_bytes=n*6144,request_bytes=len(data)+2*struct.calcsize(REQ_FMT),
                response_bytes_through_first_token=2*struct.calcsize(REP_FMT),
                source_crc=source_crc,recovered_crc=recovered_crc,
                replay=replay,stream=records,device_end_crc=end_crc,host_end_crc=at_return,
                returned=returned,continuous=continuous)

def main(path):
    chip=Chip()
    chip.ready()
    ensure(chip.call(23,0,1,1)["result"]>0,"calibrate first with benchmark.py")
    report={"system":platform.machine(),"golden":[]}
    try:
        g=json.loads((UP/"golden_eval.json").read_text())
        for item,cut in zip(g,[1,7,30,64,96]):
            y=item["gen_ids"]
            report["golden"].append(run(chip,item["prompt_ids"],cut,len(y)-cut,0,y))
        text="Once upon a time, a little girl found a very old computer in a box."
        prompt=[0]+bpe_encode_pure(UP/"tokenizer.json",text)
        report["relay"]=run(chip,prompt,129-len(prompt),43,255-172+1)
        vocab=json.loads((UP/"vocab_list.json").read_text())
        story=report["relay"]
        segments=[prompt,story["emitted"],[r[0] for r in story["stream"]],story["returned"]]
        story["segments"]=["".join(vocab[t] for t in s) for s in segments]
        print("".join(story["segments"]))
        path.write_text(json.dumps(report,indent=2)+"\n")
    finally:
        wipe(chip)
        chip.ready()

if __name__=="__main__":
    path=RESULTS/sys.argv[1]
    ensure(not path.exists(),"choose a new path")
    main(path)
