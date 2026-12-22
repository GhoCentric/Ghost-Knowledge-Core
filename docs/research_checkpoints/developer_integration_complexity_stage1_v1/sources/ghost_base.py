from ghost_knowledge_preview import KnowledgeWorld, KnowledgeError

class Ghost:
    def __init__(self):
        self.world=KnowledgeWorld()
        self.world.fact('route',subject='courier',predicate='sector',value='east')
    def observe(self,actor,details,replace=None):
        return self.world.observe(actor,'route',details=details,supersedes_fields={replace:['direction']} if replace else None)
    def report(self,speaker,listener,source,details,replace=None):
        return self.world.report(speaker,listener,source,details=details,supersedes_fields={replace:['direction']} if replace else None)
    def view(self,actor):return self.world.view(actor,current_only=True).items
    def history(self,actor):return self.world.view(actor,include_status=True).items
    def dump(self):return self.world.to_bytes()
    def restore(self,raw):self.world=KnowledgeWorld.from_bytes(raw)
