"""Validate a trusted completed run before resuming its built workspace."""

import copy
import json

from .adapter import HELPER, require_fresh_coverage
from .runtime import manifest, sha


def load_cone(previous, identity, root, mode, versions):
    """Reuse a completed cone only for the identical, unedited verified source.

    The source check deliberately excludes runs with a module cut: promote that
    cut to a verified baseline first, so the cone's input identity is explicit.
    Candidate builds and gates are always run normally after reuse.
    """
    previous = previous.resolve()
    state = json.loads((previous / "checkpoint.json").read_text())
    old_identity = json.loads((previous / "identity.json").read_text())
    module_pass = json.loads((previous / "module-pass.json").read_text())
    gate = json.loads((previous / "evidence/baseline.json").read_text())
    receipt = state.get("cone_receipt")
    if not receipt or state.get("mode") != mode:
        raise ValueError("retained cone is incomplete or uses a different mode")
    if (old_identity != identity or manifest(root) != identity["files"] or
            module_pass.get("passed") is not True or module_pass.get("removed_modules") != 0):
        raise ValueError("retained cone requires identical source without a module cut")
    if not gate.get("passed") or any(
            not versions.get(field) or gate["versions"].get(field) != versions[field] for field in
            ("native_helper_sha256", "leanlean_counter_sha256", "lean", "pin")):
        raise ValueError("retained cone helper, counter or compiler differs")
    evidence = (previous / "evidence").resolve()
    artifact = evidence / receipt["evidence"]
    if artifact.is_symlink() or artifact.resolve().parent != evidence or sha(artifact) != receipt["evidence_sha256"]:
        raise ValueError("retained cone artifact differs")
    reach = json.loads(artifact.read_text())
    if (not isinstance(reach.get("cone"), list) or not isinstance(reach.get("owners"), list) or
            len(reach["owners"]) != len(reach["cone"]) or
            len({tuple(row) for row in reach["cone"]}) != len(reach["cone"]) or
            {tuple(row["key"]) for row in reach["owners"]} != {tuple(row) for row in reach["cone"]}):
        raise ValueError("retained cone keys and owners differ")
    return reach, {"reused_from": str(previous), "evidence": str(artifact),
                   "evidence_sha256": receipt["evidence_sha256"],
                   "original_receipt": receipt, "identity_sha256": sha(previous / "identity.json")}


def load_retained(previous, targets, *, quick=False):
    previous = previous.resolve()
    state = json.loads((previous / "checkpoint.json").read_text())
    gate = json.loads((previous / "evidence/baseline.json").read_text())
    identity = json.loads((previous / "identity.json").read_text())
    root = (previous / "work").resolve()
    if not state.get("complete") or not state.get("baseline_passed") or not gate.get("passed"):
        raise ValueError("retained run has no completed verified baseline")
    if identity["targets"] != targets:
        raise ValueError("retained baseline targets differ")
    if gate.get("tier") == "quick":
        if not quick:
            raise ValueError("a quick run didn't check this original project; run it without --baseline-from")
    else:
        require_fresh_coverage(gate, identity["toolchain"], targets)
    versions = gate["versions"]
    if (versions["native_helper_sha256"] != sha(HELPER) or
            versions["leanlean_counter_sha256"] != sha(HELPER.with_name("leanlean_tokens.py"))):
        raise ValueError("retained baseline uses a different native helper or size counter")
    expected = dict(identity["files"])
    # Documented Lake update hooks can legitimately replace the input manifest.
    setup = root.parent / "evidence/setup.json"
    if setup.exists():
        expected["lake-manifest.json"] = json.loads(setup.read_text())["resolved_manifest_sha256"]
    if manifest(root) != expected:
        raise ValueError("retained baseline source differs from its verified input")
    if (root / "lean-toolchain").read_text().strip() != identity["toolchain"]:
        raise ValueError("retained toolchain changed")
    index = json.loads((previous / "provenance.json").read_text())["modules"]
    if any(row["status"] != "kept" for row in index):
        raise ValueError("resume requires the original unpruned baseline inventory")
    index = [row for row in index if row.get("compiled_inventory") != "unavailable"]
    trusted = copy.deepcopy(gate)
    for reference in trusted.get("solution_exports", {}).values():
        export = previous / "evidence" / reference["path"]
        if sha(export) != reference["sha256"]:
            raise ValueError("retained trusted export changed")
        reference["path"] = str(export)
    return root, identity, index, trusted
