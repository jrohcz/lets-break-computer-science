"""Generate a finite experiment. Python 3.10+, no third-party imports."""
from pathlib import Path
import math, json, random

N = 8
S = range(1 << N)
def window(x):
    return tuple((x >> i) & 1 for i in range(N))

# Black-box observations: read now, advance, or change one future answer.
# Integer x labels test histories only; generation uses a scrambled numbering.
def histories():
    names = list(S)
    random.Random(7391).shuffle(names)
    traces = dict(zip(names, map(window, S)))
    back = {v:k for k,v in traces.items()}
    y, graph = [], []
    for u in S:
        w = traces[u]
        y.append(w[0])
        graph.append([back[w[1:]+w[:1]]] +
                     [back[w[:j]+(1-w[j],)+w[j+1:]] for j in range(N)])
    return names, y, graph

def refine(y, graph):
    labels = y[:]
    sizes = [len(set(labels))]
    while True:
        ids = {}
        def split(u):
            key = (labels[u], *(labels[v] for v in graph[u]))
            return ids.setdefault(key, len(ids))
        labels = list(map(split, S))
        if len(ids) == sizes[-1]:
            return sizes
        sizes.append(len(ids))

def gray(i):
    return i ^ (i >> 1)

def cycles(graph):
    unseen, result = set(S), []
    for start in S:
        if start not in unseen: continue
        row, u = [], start
        while u in unseen:
            unseen.remove(u)
            row.append(u)
            u = graph[u][0]
        if u != start or len(row) & (len(row)-1):
            raise ValueError('tick cycles must be dyadic')
        result.append(row)
    return sorted(result, key=len, reverse=True)

def pack(rows):
    code = [None]*len(S)
    offset = 0
    for row in rows:
        assert offset % len(row) == 0
        for k,u in enumerate(row):
            code[u] = offset + gray(k)
        offset += len(row)
    return code

def score(code, graph, actions):
    return sum((code[u]^code[graph[u][a]]).bit_count() for u in S for a in actions)

def tune(code, graph, rows, seed, steps=45000):
    # Reorient a cycle or exchange two blocks of equal length.
    # Every proposal preserves all tick Hamming distances.
    rng = random.Random(seed)
    same = [[q for q in rows if len(q)==len(r)] for r in rows]
    edits = [r[1:] for r in graph]
    cost = best = score(code,graph,range(1,N+1))
    saved = code[:]
    for i in range(steps):
        j = rng.randrange(len(rows))
        a = rows[j]
        b = rng.choice(same[j]) if rng.randrange(2) else a
        vs = a if a is b else a+b
        old = [code[v] for v in vs]
        turns = rng.randrange(len(a))
        way = rng.choice([-1,1])
        new = [code[b[(turns+way*k)%len(b)]] for k in range(len(a))]
        if a is not b: new.extend(old[:len(a)])
        delta = 0
        for v,c in zip(vs,new):
            prev = code[v]
            for w in edits[v]:
                delta += (c^code[w]).bit_count()-(prev^code[w]).bit_count()
            code[v] = c
        # Each undirected edge contributes twice to the full objective.
        delta *= 2
        if delta <= 0 or rng.random() < math.exp(-delta/(24*(0.012**(i/steps)))):
            cost += delta
            if cost < best: best, saved = cost,code[:]
        else:
            for v,c in zip(vs,old): code[v] = c
    assert best == score(saved,graph,range(1,N+1))
    return best,saved

HEADER = '''module top(input clk, input edit, input [2:0] slot, output busy);
reg [7:0] q = 0;
'''
def table(code, names, y, graph):
    offset = code[names[0]]
    code = [c^offset for c in code]
    assert sorted(code)==list(S)
    lines = [HEADER, 'reg [7:0] advance;', 'reg [63:0] changes;', 'reg seen;',
             'assign busy = seen;', 'always @* case(q)']
    for u in sorted(S,key=code.__getitem__):
        nxt = graph[u]
        packed = sum(code[v]<<(8*i) for i,v in enumerate(nxt[1:]))
        lines.append(f"8'd{code[u]}: begin seen={y[u]}; advance=8'd{code[nxt[0]]}; changes=64'h{packed:016x}; end")
    lines += ['endcase', 'always @(posedge clk) q <= edit ? changes[slot*8 +: 8] : advance;', 'endmodule']
    return '\n'.join(lines)+'\n', [code[k] for k in names]

def control(kind):
    if kind=='shift':
        return HEADER+'''assign busy=q[0];
always @(posedge clk) q <= edit ? q ^ (8'b1 << slot) : {q[0], q[7:1]};
endmodule
'''
    decode = 'p' if kind=='binary' else '{p[2], ^p[2:1], ^p}'
    encode = 'inc' if kind=='binary' else 'inc ^ (inc >> 1)'
    return HEADER+f'''reg [2:0] p = 0;
wire [2:0] pos = {decode};
wire [2:0] inc = pos + 3'd1;
wire [2:0] dest = pos + slot;
assign busy=q[pos];
always @(posedge clk)
 if (edit) q <= q ^ (8'b1 << dest);
 else p <= {encode};
endmodule
'''

def main():
    names,y,graph = histories()
    rows = cycles(graph)
    packed = pack(rows)
    attempts = [tune(packed[:],graph,rows,s) for s in (19,41,73)]
    report = dict(classes=refine(y,graph), periods=[len(r) for r in rows],
                  searches=[c for c,_ in attempts])
    for name in ('shift','binary','gray'):
        Path(name+'.v').write_text(control(name))
    for name,c in [('orbit',packed),('tuned',min(attempts)[1])]:
        v,labels = table(c,names,y,graph)
        Path(name+'.v').write_text(v)
        Path(name+'.json').write_text(json.dumps(labels)+'\n')
        report[name]=[score(c,graph,[0]),score(c,graph,range(1,N+1))]
    Path('discovery.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report)
if __name__=='__main__': main()
