from ghost_stage2 import Ghost as Base
from ghost_knowledge_native import KnowledgeWorld, KnowledgeError

class Native(Base):
    error=KnowledgeError

    def __init__(self,facts):
        self.world=KnowledgeWorld()
        for fact,(subject,predicate,value) in facts.items():
            self.world.fact(fact,subject=subject,predicate=predicate,value=value)

    def restore(self,raw):
        self.world=KnowledgeWorld.from_bytes(raw)

    def scoped_view(self,actor,fact):
        return list(self.world.view(actor,current_only=True,fact_id=fact).items)
