#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

NAME="GHOST KNOWLEDGE CORE v0.0.12 — INSTALL + VERIFY"
TARGET="$HOME/Ghost-Knowledge-Core"
ZIP_DIR="ghost_knowledge_core_v0_0_12"
TMP="${TMPDIR:-$HOME/.tmp}/ghost_knowledge_core_v0012_install_$$"
ARCHIVE="/storage/emulated/0/Download/ghost_knowledge_core_v0_0_12.zip"

printf '%s\n' "$NAME"
printf '%s\n' "================================================"
mkdir -p "$TMP"
trap 'rm -rf "$TMP"' EXIT

if [ ! -f "$ARCHIVE" ]; then
  echo "ERROR: archive not found: $ARCHIVE"
  exit 1
fi

unzip -q "$ARCHIVE" -d "$TMP"
SRC="$TMP/$ZIP_DIR"
if [ ! -f "$SRC/pyproject.toml" ]; then
  echo "ERROR: package payload missing"
  exit 1
fi

if [ -e "$TARGET" ]; then
  BACKUP="$HOME/Ghost-Knowledge-Core_backup_$(date +%Y%m%d_%H%M%S)"
  mv "$TARGET" "$BACKUP"
  echo "PREVIOUS_BUILD_BACKUP=$BACKUP"
fi
cp -R "$SRC" "$TARGET"
cd "$TARGET"

python -m compileall -q ghost_knowledge demo tests
python - <<'PY2'
from ghost_knowledge import KnowledgeError, KnowledgeWorld, __version__
assert __version__ == "0.0.12"

w = KnowledgeWorld()
w.fact("f", subject="vault", predicate="entered_by", value="player")
o = w.observe("a", "f", details={"description": "blue"})
r = w.report("a", "police", o)

# Conflict must coexist unless the host explicitly supersedes.
o2 = w.observe("b", "f", details={"description": "gray"})
r2 = w.report("b", "police", o2)
assert len(w.view("police", current_only=True).items) == 2

# Explicit correction keeps history but changes the current view.
corrected = w.observe(
    "police",
    "f",
    details={"description": "navy", "basis": "direct"},
    supersedes=[r, r2],
)
assert [item["id"] for item in w.view("police", current_only=True).items] == [corrected]
assert len(w.view("police").items) == 3

# Partial correction replaces only named fields.
w2 = KnowledgeWorld()
w2.fact("f2", subject="suspect", predicate="seen", value=True)
o = w2.observe("a", "f2", details={"shirt_color": "blue", "direction": "west"})
old = w2.report("a", "police", o)
w2.observe(
    "police", "f2", details={"shirt_color": "gray"},
    supersedes_fields={old: ["shirt_color"]},
)
parts = [item["details"] for item in w2.view("police", current_only=True).items]
assert parts == [{"direction": "west"}, {"shirt_color": "gray"}]

# Cycle prevention still holds.
relay = w.report("police", "backup", corrected)
try:
    w.report("backup", "police", relay)
except KnowledgeError:
    pass
else:
    raise AssertionError("telephone loop was not rejected")

restored = KnowledgeWorld.restore(w.snapshot())
assert restored.snapshot() == w.snapshot()
assert restored.view("police", current_only=True).items == w.view("police", current_only=True).items

print("IMPORT_SMOKE=PASS")
print("CONFLICT_COEXISTS=PASS")
print("EXPLICIT_SUPERSESSION=PASS")
print("PARTIAL_SUPERSESSION=PASS")
print("HISTORY_PRESERVED=PASS")
print("CURRENT_VIEW_FILTER=PASS")
print("CYCLE_PREVENTION=PASS")
# Downstream correction must not propagate until it is explicitly reported.
w3 = KnowledgeWorld()
w3.fact("f3", subject="suspect", predicate="description", value={"shirt_color": "navy", "direction": "west"})
a_old = w3.observe("a", "f3", details={"shirt_color": "blue", "direction": "west"})
b_old = w3.report("a", "b", a_old)
a_new = w3.observe("a", "f3", details={"shirt_color": "gray"}, supersedes_fields={a_old: ["shirt_color"]})
assert w3.view("b", current_only=True).has("shirt_color", "blue")
assert not w3.view("b", current_only=True).has("shirt_color", "gray")
w3.report("a", "b", a_new, details={"shirt_color": "gray"}, supersedes_fields={b_old: ["shirt_color"]})
assert w3.view("b", current_only=True).has("shirt_color", "gray")
assert w3.view("b", current_only=True).has("direction", "west")

print("SNAPSHOT_ROUNDTRIP=PASS")
print("DOWNSTREAM_NO_MAGIC_PROPAGATION=PASS")
print("EXPLICIT_CORRECTION_DELIVERY=PASS")

# Out-of-order equivalent correction delivery: a correction may arrive through
# C before the same semantic correction later arrives directly from A.
w4 = KnowledgeWorld()
w4.fact("f4", subject="suspect", predicate="description", value=True)
a_old = w4.observe("a", "f4", details={"shirt_color": "blue", "direction": "west"})
b_old = w4.report("a", "b", a_old)
a_new = w4.observe("a", "f4", details={"shirt_color": "gray"}, supersedes_fields={a_old: ["shirt_color"]})
c_new = w4.report("a", "c", a_new)
via_c = w4.report("c", "b", c_new, supersedes_fields={b_old: ["shirt_color"]})
late = w4.report("a", "b", a_new, supersedes_fields={b_old: ["shirt_color"]})
assert [item["details"] for item in w4.view("b", current_only=True).items] == [
    {"direction": "west"}, {"shirt_color": "gray"}
]
hist = {item["id"]: item for item in w4.view("b", include_status=True).items}
assert hist[late]["equivalent_to"] == via_c
assert w4.report("a", "b", a_new, supersedes_fields={b_old: ["shirt_color"]}) == late

print("OUT_OF_ORDER_CORRECTION=PASS")
print("NO_DUPLICATE_CURRENT_STATE=PASS")
print("LATE_DELIVERY_PROVENANCE=PASS")
print("LLM_CALLS=0")
PY2

echo
echo "Installed: $TARGET"
echo "Run original demo:   cd \"$TARGET\" && python demo/three_guards.py"
echo "Run richer demo:     cd \"$TARGET\" && python demo/multi_witness.py"
echo "Run ugly-chain demo: cd \"$TARGET\" && python demo/ugly_chain.py"
echo "Run correction demo: cd \"$TARGET\" && python demo/correction_supersession.py"
echo "Run partial demo:    cd \"$TARGET\" && python demo/partial_supersession.py"

echo "Run downstream demo: cd \"$TARGET\" && python demo/downstream_correction.py"

echo "Run out-of-order demo: cd \"$TARGET\" && python demo/out_of_order_correction.py"
