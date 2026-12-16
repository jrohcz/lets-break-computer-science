"""Offline proof of the effect of removing exactly one settling point."""
from silicon26 import *
from relay26 import verify_relay
def verify(pending=False):
    report=math26()
    ensure(report==load(RESULT/'proof.json'),'data')
    ensure(len(report['different_pairs'])==6 and report['after_pair']['4']==139,'four distinguishable responses')
    answers=words()
    for a,b,tail,u,v in report['different_pairs']:
        ensure(answers[u]!=answers[v] and (u^v)==(((a^b)>>1)<<11|((a^b)&1)),'pair necessity')
    ensure(answers[512]==284 and answers[513]==364,'late example')
    ensure(digest(E24/'results/and-farmer.u16')==load(R25/'orders.json')['source_sha256'],'E25 stimulus')
    proof26()
    validate26(('arm',) if pending else ('arm','x86'))
    transfer=None if pending else verify_relay()
    return dict(positions=[7,18],marked_bits=8,own_bits=10,marked_peak=249,own_total=1023,transfer=transfer,
                histories_per_design=262144,late_errors_per_design=5827,
                per_device_events=4*17*(1<<18),per_device_stable_register_bits=(8+10)*2*17*(1<<18))
if __name__=='__main__':
    pending='--pending' in sys.argv
    ensure(not(pending and '--record' in sys.argv),'pending')
    data=verify(pending)
    if pending:print('interim check only')
    else:
        p=RESULT/'summary.json'
        if '--record' in sys.argv and not p.exists():save(p,data)
        ensure(load(p)==data,'summary')
        print('E26 OK',data)
