"""Source side of the transfer. No hardware connection is opened."""
from common import RESULTS,ensure,save
from oracle import inference
from codec import variants,best_split,recipe
from cases import cases

def selected(name,blobs):
    js={0,len(blobs)-1,best_split(blobs)}
    if name=='story':js.update([19,43,75,107])
    return sorted(js)

def prepare(folder):
    folder.mkdir(exist_ok=False)
    report={}
    for name,ids in cases():
        pred=inference('T',ids[:-1])
        blobs=variants(ids,pred)
        j=best_split(blobs)
        events=[i for i in range(1,len(ids)) if ids[i]!=pred[i-1]]
        picked=selected(name,blobs)
        report[name]=dict(n=len(ids)-1,split=j,sizes=[len(b) for b in blobs],
                          events=events,observed=[ids[i] for i in events],
                          predicted=[pred[i-1] for i in events],selected=picked)
        for t in picked:
            f=folder/f'{name}-{t}.e19'
            f.write_bytes(blobs[t])
            ensure(recipe(blobs[t]).j==t,'split')
        print(name,len(ids)-1,'changes',len(events),'best split',j,'bytes',len(blobs[j]))
    save(folder/'sizes.json',report)

if __name__=='__main__':
    import sys
    prepare(RESULTS/sys.argv[1])
