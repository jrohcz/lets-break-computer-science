"""Exhaustive bit-plane evaluation of the registered iCE40 gate networks."""
from functools import lru_cache
from itertools import product
from levels import tables,BOOK,INVALID


def lut(t,args,ones):
    if not t:
        return 0
    if t+1==1<<(1<<len(args)):
        return ones
    assert args
    half=1<<(len(args)-1)
    lo=lut(t&((1<<half)-1),args[:-1],ones)
    hi=lut(t>>half,args[:-1],ones)
    return lo^((lo^hi)&args[-1])


def input_plane(position,width):
    # pattern 0..01..1 repeated over all inputs, little-endian bit order
    if position<3:
        return int.from_bytes(bytes(([0xaa,0xcc,0xf0][position],))*(width//8),'little')
    size=1<<(position-3)
    return int.from_bytes((bytes(size)+b'\xff'*size)*(width//(16*size)),'little')


def evaluate(module,port,out):
    inputs=module['ports'][port]['bits']
    outputs=module['ports'][out]['bits']
    width=1<<len(inputs)
    ones=(1<<width)-1
    cells={}
    for c in module['cells'].values():
        k=c['type']
        pin='O' if k=='SB_LUT4' else 'Q'
        label,=c['connections'][pin]
        assert label not in cells
        cells[label]=c

    @lru_cache(None)
    def wire(net,depth):
        if net=='0':
            return 0
        if net=='1':
            return ones
        if net in inputs:
            # Every variable path crosses both register banks.
            assert depth==0
            return input_plane(inputs.index(net),width)
        # Another data input or an unsupported source must not enter this cone.
        assert net in cells,net
        cell=cells[net]
        k=cell['type']
        def pin(name,age=depth):
            a,=cell['connections'][name]
            return wire(a,age)
        if k=='SB_LUT4':
            args=[pin('I'+str(j)) for j in range(4)]
            return lut(int(cell['parameters']['LUT_INIT'],2),args,ones)
        assert k in ('SB_DFF','SB_DFFSS','SB_DFFSR') and depth>0,k
        assert cell['connections']['C']==module['ports']['clk']['bits']
        value=pin('D',depth-1)
        if k=='SB_DFFSS':
            return value|pin('S',depth-1)
        if k=='SB_DFFSR':
            return value&~pin('R',depth-1)
        return value

    result=[wire(net,2) for net in outputs]
    wire.cache_clear()
    return result


def compare(module,n):
    levels,labels,_=tables(n)
    outputs=evaluate(module,'sense','decoded')
    assert len(outputs)==8
    # Default invalid includes every tuple with at least one index >= 65.
    expected=[bytearray(b'\xff')*(1<<18) for j in range(8)]
    accepted=0
    for a,b,c in product(range(65),repeat=3):
        value=labels.get((levels[a],levels[b],levels[c]),INVALID)
        if value==INVALID:
            continue
        accepted+=1
        byte,bit=divmod(a+(b<<7)+(c<<14),8)
        for k in range(8):
            if not (value>>k)&1:
                expected[k][byte]^=1<<bit
    for i,vector in enumerate(outputs):
        difference=vector^int.from_bytes(expected[i],'little')
        if difference:
            pos=(difference&-difference).bit_length()-1
            raise AssertionError(f'wrong decoded bit {i} on input {pos:06x}')
    settings=evaluate(module,'request','targets')
    assert len(settings)==18
    for x in range(256):
        observed=tuple(sum(((settings[6*i+j]>>x)&1)<<j for j in range(6)) for i in range(3))
        assert observed==(BOOK[n][x] if x<n else (63,63,63)),(x,observed)
    print('netlist: 2097152 read tuples,',accepted,'admitted, 256 write requests, all matched')
