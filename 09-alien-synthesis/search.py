"""Bounded SSA search. An UNSAT sample problem is a lower bound."""
import json
import time
import z3 as z

X, Y = z.BitVecs("x y", 32)
B = lambda n: z.BitVecVal(n, 32)
flag = lambda c: z.If(c, B(1), B(0))
spec = {
    "ahead": flag(z.And(X != Y, z.ULT(X-Y, 1 << 31))),
    "mid": z.Extract(32, 1, z.ZeroExt(1, X) + z.ZeroExt(1, Y)),
    "busy": (~X & (X+1))-1,
    "clip": z.If(z.ULT(X, 255), X, B(255)),
    "crc": z.LShR(X, 1) ^ z.If(X & 1 == 1, B(140), B(0)),
}
# Binary ops or unary ops with one fixed immediate per token.
ops = {
    "add": lambda a,b: a+b, "sub": lambda a,b: a-b,
    "and": lambda a,b: a&b, "or": lambda a,b: a|b, "xor": lambda a,b: a^b,
    "slt": lambda a,b: flag(a<b), "sltu": lambda a,b: flag(z.ULT(a,b)),
    "srli": z.LShR, "slli": lambda a,b: a<<b, "srai": lambda a,b: a>>b,
    "addi": lambda a,b: a+b, "xori": lambda a,b: a^b, "andi": lambda a,b: a&b,
    "sltiu": lambda a,b: flag(z.ULT(a,b)), "slti": lambda a,b: flag(a<b),
}
menus = {
    "ahead": "sub add xor and or slt sltu",
    "mid": "add sub xor and or srli:1 andi:1",
    "busy": "add sub xor and or addi:1 addi:-1 xori:-1",
    "clip": "add sub xor and or sltu sltiu:255 addi:-1 andi:255",
    "crc": "sub xor andi:1 andi:140 srli:1",
}
seeds = [(0,0),(1,0),(0,1),(3,3),(7,5),(2,6),(254,1),(255,2),(256,257),
         (0xffffffff,0),(0xfffffffe,0xffffffff),(0x80000000,0),(0,0x80000001),
         (0x7fffffff,0),(0x12345678,0xabcdef01)]

def apply(token, a, b):
    op, *imm = token.split(":")
    return ops[op](a, int(imm[0]) if imm else b)

def pick(i, values):
    out = values[-1]
    for j in reversed(range(len(values)-1)):
        out = z.If(i == j, values[j], out)
    return out

def solve(name, n, menu, budget):
    start = time.monotonic()
    def check(s):
        s.set(timeout=max(1, int(1000*(budget-time.monotonic()+start))))
        return s.check()
    s = z.SolverFor("QF_BV")
    arity = 3 if name in ("ahead","mid") else 2  # zero, x, [y]
    slots = [z.BitVecs(f"op{i} a{i} b{i}", 8) for i in range(n)]
    for i,(op,a,b) in enumerate(slots):
        s.add(z.ULT(op,len(menu)), z.ULT(a,arity+i), z.ULT(b,arity+i))
        for j,t in enumerate(menu):
            if ":" in t:
                s.add(z.Implies(op==j, b==0))
            if t in ("add","and","or","xor"):
                s.add(z.Implies(op==j, z.ULE(a,b)))
        if i:
            s.add(z.Or(*[v==arity+i-1 for row in slots[i:] for v in row[1:]]))

    def sample(x,y):
        r = [B(0),B(x),B(y)][:arity]
        for op,a,b in slots:
            l,h = pick(a,r),pick(b,r)
            r.append(pick(op,[apply(t,l,h) for t in menu]))
        s.add(r[-1] == z.simplify(z.substitute(spec[name], (X,B(x)), (Y,B(y)))))

    for pair in seeds:
        sample(*pair)
    examples = 0
    while True:
        status = check(s)
        if status != z.sat:
            return str(status), examples, None
        m = s.model()
        r = [B(0), X, Y][:arity]
        program = []
        for slot in slots:
            op,a,b = [m.eval(v).as_long() for v in slot]
            program.append([menu[op],a,b])
            r.append(apply(menu[op],r[a],r[b]))
        test = z.SolverFor("QF_BV")
        test.add(r[-1] != spec[name])
        status = check(test)
        if status == z.unsat:
            return "proved", examples, program
        if status != z.sat or time.monotonic()-start >= budget:
            return "unknown", examples, None
        examples += 1
        sample(*(test.model().eval(v,model_completion=True).as_long() for v in (X,Y)))

if __name__ == "__main__":
    results = {}
    for name,menu in menus.items():
        # No zero-instruction identity implements any target.
        for value in [B(0),X,Y]:
            assert any(z.is_false(z.simplify(z.substitute(value==spec[name],
                       (X,B(x)), (Y,B(y))))) for x,y in seeds)
        for n in range(1,6):
            t = time.monotonic()
            status, count, program = solve(name,n,menu.split(),30)
            print(name,n,status,count,round(time.monotonic()-t,3),program,flush=True)
            if status != "unsat":
                if program:
                    results[name] = program
                break
    with open("solutions.json","w") as f:
        print(json.dumps(results,indent=2),file=f)
    # Stress test: remove most of the domain hints, with a tighter time cap.
    broad = sorted(set(" ".join(menus.values()).split()) | {"slli:31","srai:31"})
    print("broad crc depth 4, 2 s:",solve("crc",4,broad,2),flush=True)
