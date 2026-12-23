"""Research adapter extension; no change to Ghost's public API."""
from ghost_extended import Ghost as Base

class Ghost(Base):
    def register(self, fact, subject, predicate, value):
        self.world.fact(fact, subject=subject, predicate=predicate, value=value)

    def scoped_view(self, actor, fact):
        # Public actor views omit fact_ref. Use the detached host snapshot;
        # never expose its world truth or records owned by another actor.
        records = self.world.snapshot()['records']
        return [r for r in self.view(actor) if records[r['id']]['fact_ref'] == fact]
