"""Build the standalone Czech lab; data from the generated certificates and mapping."""
from pathlib import Path
import csv,json
def load(stem): return json.loads(Path(stem+'.json').read_text())
data={k:load(k) for k in ('orbit','tuned','certificate')}
with open('results.csv') as f: data['runs']=list(csv.DictReader(f))
html=Path('template.html').read_text()
assert html.count('@@DATA@@')==1
Path('kalendar.html').write_text(html.replace('@@DATA@@',json.dumps(data,separators=(',',':'))))
