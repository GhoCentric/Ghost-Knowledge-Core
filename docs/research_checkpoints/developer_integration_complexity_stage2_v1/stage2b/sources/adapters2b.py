from native_adapter import Native
from ghost_knowledge_boundary import KnowledgeWorld as BoundaryWorld
from ghost_knowledge_copy import KnowledgeWorld as CopyWorld
from ghost_knowledge_combined import KnowledgeWorld as CombinedWorld
from ghost_knowledge_boundary import KnowledgeError as BoundaryError
from ghost_knowledge_copy import KnowledgeError as CopyError
from ghost_knowledge_combined import KnowledgeError as CombinedError

class Candidate(Native):
    def __init__(self,facts):
        self.world=self.world_cls()
        for fact,(subject,predicate,value) in facts.items():
            self.world.fact(fact,subject=subject,predicate=predicate,value=value)

    def restore(self,raw):
        self.world=self.world_cls.from_bytes(raw)

class Boundary(Candidate):
    world_cls=BoundaryWorld
    error=BoundaryError
class Copy(Candidate):
    world_cls=CopyWorld
    error=CopyError
class Combined(Candidate):
    world_cls=CombinedWorld
    error=CombinedError
