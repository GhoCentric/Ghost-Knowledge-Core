"""Admit exactly the stale README assertion; repair only the isolated test."""
import difflib
import hashlib
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

TEST = 'tests/test_product_entrypoint_docs.py'
OLD_SHA = '825e16d5b72890cdf6605ac5979bfc43d06ad913ebaa1821f1b1decc02695ae2'
README_SHA = 'efe0ab8ba46ec79597c6449881cb3860c7e42efb78fc623862491b58368b4318'
OLD = '''    assert lines[0] == "# Ghost Knowledge Core"
    assert "https://ghocentric.github.io/Ghost-Knowledge-Core/" in "\\n".join(lines[:8])
    assert "Try the live interactive demo" in "\\n".join(lines[:8])
'''
NEW = '''    assert lines[0] == "# Ghost Knowledge Core"
    top = lines[:14]
    game = "### [GhoCore - Signal Run II (playable game)](https://ghocentric.github.io/Ghost-Knowledge-Core/signal-run/)"
    visualizer = "### [Ghost Knowledge Core - Causal Information Demo (interactive visualizer)](https://ghocentric.github.io/Ghost-Knowledge-Core/)"
    assert top.count("## Live browser demonstrations") == 1
    assert top.count(game) == top.count(visualizer) == 1
    assert top.index("## Live browser demonstrations") < top.index(game) < top.index(visualizer)
    game_description = "\\n".join(top[top.index(game)+1:top.index(visualizer)])
    visualizer_description = "\\n".join(top[top.index(visualizer)+1:])
    assert "tactical stealth game" in game_description
    assert "conventional knowledge ledger" in game_description
    assert "not a playable stealth game" in visualizer_description
    assert "not a production SDK" in visualizer_description
'''

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def original_failure(file):
    root = ET.parse(file).getroot()
    suites = list(root.iter('testsuite'))
    assert len(suites) == 1
    suite = suites[0]
    assert tuple(int(suite.attrib[k]) for k in ('tests','failures','errors','skipped')) == (402,1,0,0)
    cases = list(suite.iter('testcase'))
    assert len(cases) == 402
    failed = [c for c in cases if c.find('failure') is not None]
    assert len(failed) == 1
    case = failed[0]
    assert case.attrib['classname'] == 'tests.test_product_entrypoint_docs'
    assert case.attrib['name'] == 'test_readme_puts_live_demo_near_top'
    failure = case.find('failure')
    assert 'AssertionError: assert' in failure.attrib['message']
    assert 'Try the live interactive demo' in failure.attrib['message']
    assert 'assert "Try the live interactive demo"' in (failure.text or '')
    assert 'tests/test_product_entrypoint_docs.py:14' in (failure.text or '')
    print('ORIGINAL_BASELINE=401/402 EXACT_STALE_DOC_FAILURE=CONFIRMED')

def main(repo, evidence):
    original_failure(evidence/'baseline_original.xml')
    path = repo/TEST
    assert sha(path) == OLD_SHA
    assert sha(repo/'README.md') == README_SHA
    before = path.read_text(encoding='utf-8')
    assert before.count(OLD) == 1
    after = before.replace(OLD, NEW, 1)
    compile(after, str(path), 'exec')
    path.write_text(after, encoding='utf-8')
    patch = ''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
                    fromfile='a/'+TEST,tofile='b/'+TEST))
    (evidence/'isolated_doc_contract.patch').write_text(patch, encoding='utf-8')
    (evidence/'doc_contract_repair.json').write_text(json.dumps({
        'scope':'isolated_git_archive_only', 'path':TEST, 'original_sha256':OLD_SHA,
        'corrected_sha256':sha(path), 'readme_sha256':README_SHA,
        'original_passed':401, 'original_failed':1, 'repository_repair_pending':True
    },sort_keys=True,indent=2)+'\n')
    print('ISOLATED_DOC_CONTRACT_PATCH=APPLIED REPOSITORY_UNCHANGED')

if __name__ == '__main__':
    main(Path(sys.argv[1]), Path(sys.argv[2]))
