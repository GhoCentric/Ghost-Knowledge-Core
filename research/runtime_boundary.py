"""Research-only reference preflight shared with snapshot structural predicates."""

from collections.abc import Mapping
from research.structural_integrity import identifier, id_list


def reference_issues(operation, arguments):
    """Only reference shapes; no existence, ownership, payload or chronology decisions."""
    issues = []
    if operation in ('observe', 'truth') and not identifier(arguments['fact_id']):
        issues.append('fact_id')
    if operation == 'report' and not identifier(arguments['source_id']):
        issues.append('source_id')
    if operation in ('observe', 'report'):
        whole = arguments.get('supersedes')
        fields = arguments.get('supersedes_fields')
        if whole is not None and not id_list(whole):
            issues.append('supersedes')
        if fields is not None:
            if not isinstance(fields, Mapping):
                issues.append('supersedes_fields')
            else:
                for target, names in fields.items():
                    if not identifier(target) or not id_list(names) or not names:
                        issues.append('supersedes_fields')
                        break
    return tuple(issues)
