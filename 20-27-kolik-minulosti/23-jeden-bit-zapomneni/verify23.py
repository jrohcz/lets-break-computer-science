"""Pure Python offline checks. The archived bytes are never modified."""
import json, sys
from law import HERE,OUT23,require,CLEAR,simulate,HI,LOW,pop
from silicon23 import verify,starting
from circuit import emit
from net23 import saved,check,check_write,check_read
from family import family

def replay():
    verify()
    prior=json.loads((OUT23/'before.json').read_text())
    loops=HERE.parent/'22-jeden-pohyb'/'results'/'loops.jsonl'
    require(json.loads(loops.read_text().splitlines()[-1])['word']==prior[0]['initial'],'previous endpoint')
    require(prior[0]['words'][-1]==prior[1]['initial'] and prior[1]['words'][-1]==prior[0]['initial'],'cycle')
    require(all(w<=LOW for r in prior for w in r['words']),'old storage')
    require(len(set(starting()))==16 and pop(starting()[0]^starting()[1])==57,'sample')
    require({simulate(w,CLEAR[:-1]) for w in starting()}=={0,HI},'early stop')
    require((HERE/'future23.v').read_text()==emit(),'derived reader and motion')
    network=saved()
    stats=check(network)
    require(stats==json.loads((OUT23/'synthesis.json').read_text()),'netlist replay')
    print(stats)
    for pin,control in [(network['reg'][0],check_write),(network['reg'][-1],check_write),
                        (network['keys']['answer'][0],check_read)]:
        row=network['lut'][str(pin)]
        row[1]^=65535
        try:control(network)
        except RuntimeError as err:print('detected complement',str(err)[:80])
        else:raise RuntimeError('missed injected change')
        finally:row[1]^=65535
    require(family()==json.loads((OUT23/'family.json').read_text()),'family')
    print('E23 OK')

if __name__=='__main__':replay()
