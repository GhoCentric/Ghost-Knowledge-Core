"""Inject candidate only in a disposable Python process."""
import os,sys
from pathlib import Path
from types import SimpleNamespace
import pytest
import ghost_knowledge
from ghost_knowledge import core
from research import cycle2_closure_candidate as m
from research import release_contract_finalization_experiment as f
mode=sys.argv[1]
out=Path(os.environ['EVIDENCE'])
if mode in ('frozen','frozen_repeat'):
    f.m=m
    class Facade(m.KnowledgeWorld): SNAPSHOT_VERSION=4
    f.V4Facade=Facade
    f.run(out/('candidate_'+mode+'.json'),out/'release_core.py')
else:
    class Facade(m.KnowledgeWorld): SNAPSHOT_VERSION=4
    if mode=='native_contract':
        # Existing native tests, not copied or edited.
        import research
        research.release_candidate_v5=m
        sys.modules['research.release_candidate_v5']=m
        files=['tests/test_release_contract_v5.py']
    else:
        assert mode in ('v4','v5')
        for name in ('ActorView','KnowledgeWorld','KnowledgeError'):
            value=Facade if name=='KnowledgeWorld' and mode=='v4' else getattr(m,name)
            setattr(ghost_knowledge,name,value);setattr(core,name,value)
        files=['tests/test_'+s+'.py' for s in ('actor_local_corrections','adversarial_sequences','branching','core_basics','downstream_corrections','fast_paths','out_of_order_delivery','partial_supersession','provenance_cycles','reports','snapshots_restore','supersession','validation')]
    sys.exit(pytest.main(['-q','-p','no:cacheprovider','--junitxml='+str(out/(mode+'.xml'))]+files))
