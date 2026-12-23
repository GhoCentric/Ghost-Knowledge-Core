"""Research adapter extension; retain existing reusable ledger."""
from conventional_extended import Conventional as Base, RuleError

class Conventional(Base):
    def register(self, fact, subject, predicate, value):
        if fact in self.facts:
            raise RuleError('fact already exists')
        self.facts[fact] = [subject, predicate, value]

    def scoped_view(self, actor, fact):
        return [r for r in self.view(actor) if self.rows[r['id']]['fact'] == fact]
