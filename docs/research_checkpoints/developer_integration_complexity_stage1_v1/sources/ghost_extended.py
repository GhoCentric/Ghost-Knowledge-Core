"""Game-side adapter; unchanged qualified preview API."""
from ghost_knowledge_preview import KnowledgeWorld, KnowledgeError

class Ghost:
    error = KnowledgeError

    def __init__(self, facts):
        self.world = KnowledgeWorld()
        for fact, (subject, predicate, value) in facts.items():
            self.world.fact(fact, subject=subject, predicate=predicate, value=value)

    @staticmethod
    def _corrections(replace, fields):
        return ({k:sorted(v) for k,v in fields.items()} if fields is not None
                else {replace:['direction']} if replace else {})

    def observe(self, actor, details, replace=None, *, fact='route', fields=None):
        return self.world.observe(actor, fact, details=details,
                                  supersedes_fields=self._corrections(replace,fields))

    def report(self, speaker, listener, source, details, replace=None, *, fields=None):
        return self.world.report(speaker, listener, source, details=details,
                                 supersedes_fields=self._corrections(replace,fields))

    def view(self, actor):
        return self.world.view(actor, current_only=True).items

    def history(self, actor):
        return self.world.view(actor, include_status=True).items

    def dump(self):
        return self.world.to_bytes()

    def restore(self, raw):
        self.world = KnowledgeWorld.from_bytes(raw)
