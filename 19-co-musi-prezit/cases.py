"""Stable inputs, including a dense control and edits late in the original story."""
from common import ROOT,UP,old_decode,read_json
import random

def cases():
    ids=old_decode((ROOT/'reference/1-mac.e18').read_bytes())
    yield 'story',ids
    for i,g in enumerate(read_json(UP/'golden_eval.json')):
        yield 'gold-'+str(i),g['prompt_ids']+g['gen_ids'][:96]
    # Keep the real continuation as a teacher-forced suffix after three interventions.
    edited=ids.copy()
    for i in [31,76,114]:
        edited[i]=4+(edited[i]-4+137)%2044
    yield 'edited',edited
    rng=random.Random(243193)
    yield 'random',[0]+[rng.randrange(4,2048) for _ in range(128)]
