"""Public API only. Single owner; all writes/restores go through this adapter."""
from ghost_stage2 import Ghost as Base
from ghost_knowledge_preview import KnowledgeWorld

class Indexed(Base):
    def __init__(self,facts):
        super().__init__(facts)
        self._record_facts={}

    def observe(self,actor,details,replace=None,*,fact='route',fields=None):
        rid=super().observe(actor,details,replace,fact=fact,fields=fields)
        self._record_facts[rid]=fact
        return rid

    def report(self,speaker,listener,source,details,replace=None,*,fields=None):
        rid=super().report(speaker,listener,source,details,replace,fields=fields)
        self._record_facts[rid]=self._record_facts[source]
        return rid

    def scoped_view(self,actor,fact):
        return [r for r in self.view(actor) if self._record_facts[r['id']]==fact]

    def restore(self,raw):
        world=KnowledgeWorld.from_bytes(raw)
        index={rid:r['fact_ref'] for rid,r in world.snapshot()['records'].items()}
        self.world,self._record_facts=world,index
