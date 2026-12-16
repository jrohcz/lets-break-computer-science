"""No instruction source or clock counter. The next values are fixed
functions of a stable code and one incoming bit. Only 'marked' gets k."""
from arrive import *
import subprocess as sp,os
from collections import Counter
EDA=HERE.parent/'22-jeden-pohyb'/'build'
TYPES={'marked':('best_sum_at_best_peak',9),'own':('smallest_sum',11),'natural':('natural',11)}

def equations(name):
    task,width=TYPES[name]
    order=load(OUT/'orders.json')[task]['order']
    _,edges,off,_=layout(order,words())
    w=width-1
    marked=(name=='marked')
    phase=' input [4:0] stage,' if marked else ''
    arg='{stage, retained, choice}' if marked else '{retained, choice}'
    n=width+1+(5 if marked else 0)
    lines=['// E25. Public order of arrival: '+ ', '.join(map(str,order)),
           f'module bit25(input commit, input choice,{phase} output ready, output had);',
           f"    reg [{w}:0] retained = {width}'d0;",
           f'    reg [{w}:0] updated;',
           '    always @(posedge commit) retained <= updated;',
           '    always @* begin',
           f'        case ({arg})']
    for k,layer in enumerate(edges):
        for i,pair in enumerate(layer):
            for d,y in enumerate(pair):
                address=2*((k<<width)+i if marked else off[k]+i)+d
                out=y if marked else off[min(k+1,18)]+y
                lines.append(f"            {n}'d{address}: updated = {width}'d{out};")
    lines+=[f"            default: updated = {width}'d0;",
            "        endcase","    end"]
    if marked:
        lines+=["    assign ready = (stage == 5'd18);",
                "    assign had = ready & retained[0];"]
    else:
        lines+=[f"    assign had = (retained == 11'd{off[18]+1});",
                f"    assign ready = had | (retained == 11'd{off[18]});"]
    return '\n'.join(lines+['endmodule',''])

def synth(name,folder=HERE,build=BUILD):
    root=EDA/'eda'
    env=os.environ.copy()
    env.update(PYTHONPATH=str(root),YOWASP_CACHE_DIR=str(EDA/'wasm'),
               RAYON_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
    cmd=f'read_verilog {name}.v; synth_ice40 -top bit25 -nobram -json build/{name}.json; stat'
    with (build/(name+'.log')).open('w') as f:
        sp.run([sys.executable,'-B',str(root/'bin'/'yowasp-yosys'),'-p',cmd],cwd=folder,env=env,
               stdout=f,stderr=sp.STDOUT,check=True)
    obj=load(build/(name+'.json'))['modules']['bit25']
    print(name,Counter(c['type'] for c in obj['cells'].values()),obj['netnames']['retained']['bits'],flush=True)

if __name__=='__main__':
    BUILD.mkdir(exist_ok=True)
    for name in TYPES:
        (HERE/(name+'.v')).write_text(equations(name))
        if '--synth' in sys.argv:synth(name)
