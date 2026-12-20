"""Prospective decoded-JSON v4 restore boundary, never production code."""
from research.structural_integrity import shape_issues
from research.chronology_integrity_v2 import edges, feasible


def guarded_world(module, chronology=False):
    """Explicit v4-only adapter; legacy migration remains outside this boundary."""
    class CandidateWorld(module.KnowledgeWorld):
        @classmethod
        def restore(cls, snapshot):
            issues = shape_issues(snapshot)
            if issues:
                raise module.KnowledgeError("v4 structural preflight: " + ",".join(issues))
            world = super().restore(snapshot)
            if chronology and not feasible(snapshot['records'], set().union(*edges(snapshot).values())):
                raise module.KnowledgeError("infeasible chronological dependencies")
            return world
    return CandidateWorld
