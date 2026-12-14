"""Verify the restricted policy and its address layout using only the archived data."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent))
from memory import build,layouts,load,demo,verify


def check(later, rebuild=False):
    policy=load(ROOT/('second.json.gz' if later else 'policy.json.gz'))
    allowed={0,1,16,17,19,21,22,28,31,34,37,44,46,52,59}
    assert all(slot%60 in allowed for nodes in policy.values() for _,runs in nodes for slot,n in runs)
    verify(policy)
    layout=layouts(ROOT/('second-layout.json.gz' if later else 'layout.json.gz'))
    if rebuild:
        from pack import compile_all
        assert compile_all(policy)==layout
    root=build(policy,layout)
    assert root.width==(9334 if later else 8178)
    demo(root)


if __name__=='__main__':
    if not __debug__: sys.exit('Use assertions')
    for later in (False,True):
        check(later,'--rebuild' in sys.argv[1:])
