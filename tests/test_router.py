"""Router tests: plan building, dry-run, FAIL hard-block, promotion lock."""
from __future__ import annotations

import json
import os
import subprocess
import sys

import pytest

from core import router
from core.registry import Registry
from conftest import REPO_ROOT, requires

# data-profiler reaches PASS only with pandas; in a bare environment it
# degrades to UNVERIFIED and the promotion assertion below cannot hold.
_needs_pandas = requires("pandas")


@pytest.fixture()
def reg():
    from conftest import SKILLS_DIR
    return Registry().scan(str(SKILLS_DIR))


def _record(status, skill="reference-auditor", stage="gates"):
    return {"skill": skill, "stage": stage, "action": "gate",
            "status": status, "evidence_level": "EXACT" if status == "FAIL"
            else "UNVERIFIED", "reason": f"stub {status}", "artifacts": []}


def test_build_plan_modes(reg):
    plan_a = router.build_plan(reg, "a", "pdf", None)
    # a PDF matches fulltext-extractor, the only ingest skill taking pdf
    ingest_names = [r.name for r in plan_a["ingest"]]
    assert ingest_names == ["fulltext-extractor"]
    assert len(plan_a["gates"]) == 11
    assert [r.name for r in plan_a["processors"]] == [
        "ai-trace-remover", "deck-exporter", "latex-exporter", "repro-bundler"]

    plan_b = router.build_plan(reg, "b", "pdf", None)
    assert [r.name for r in plan_b["ingest"]] == ["fulltext-extractor"]
    assert plan_b["gates"] == [] and plan_b["processors"] == []

    plan_c = router.build_plan(reg, "c", "",
                               ["formula-validator", "reference-auditor"])
    assert [r.name for r in plan_c["gates"]] == ["formula-validator",
                                                 "reference-auditor"]


def test_build_plan_mode_a_runs_all_gates(reg):
    plan = router.build_plan(reg, "a", "", None)
    assert len(plan["gates"]) == 11
    assert {r.name for r in plan["gates"]} == {
        "formula-validator", "conflict-detector",
        "reference-auditor", "data-profiler", "schema-gate",
        "ml-auditor", "quantitative-validator", "longitudinal-analysis",
        "test-gate", "code-gate", "secret-gate"}


def test_stage_order_is_canonical():
    assert router.STAGE_ORDER == ("workspace", "ingest", "gates",
                                  "processors")
    assert router.STAGE_ACTION["gates"] == "gate"
    # v1.3.0 architectural layers must each map to a valid action verb
    assert router.STAGE_ACTION["infrastructure"] == "gate"
    assert router.STAGE_ACTION["generation"] == "process"
    assert router.STAGE_ACTION["domain_extensions"] == "process"


def test_dry_run_lists_plan_without_executing(reg, workspace, monkeypatch,
                                              capsys):
    def boom(*a, **k):
        raise AssertionError("dry-run must not execute skills")
    monkeypatch.setattr(router, "run_skill", boom)
    result = router.run(str(workspace), mode="a", input_kind="pdf",
                        dry_run=True)
    planned = [p["skill"] for p in result["planned"]]
    assert planned[0] == "fulltext-extractor"  # pdf matches it first
    assert "fulltext-extractor" in planned
    assert "reference-auditor" in planned
    assert planned[-1] == "repro-bundler"
    assert not list((workspace / "results").glob("promoted_*"))
    assert "DRY RUN" in capsys.readouterr().out


def test_gate_fail_terminates_pipeline_and_locks_process(workspace,
                                                         monkeypatch):
    """First FAIL gate stops the run; nothing is promoted to results/."""
    calls = []

    def fake_run_skill(rec, root, action, extra_args, timeout=600, debug=False):
        calls.append(rec.name)
        if rec.name == "reference-auditor":
            return _record("FAIL")
        return _record("PASS", skill=rec.name)

    monkeypatch.setattr(router, "load_default_registry",
                        lambda: _FakeRegistry())
    monkeypatch.setattr(router, "run_skill", fake_run_skill)
    result = router.run(str(workspace), mode="a", input_kind="pdf")
    assert result["terminated_by"] == "reference-auditor"
    assert result["promoted"] is False
    # skills after the failing gate never ran
    assert calls == ["fulltext-extractor", "formula-validator",
                     "reference-auditor"]
    assert not list((workspace / "results").glob("promoted_*"))
    # intermediate products stay in process/
    assert (workspace / "process" / "gates").is_dir()
    # report + broadcast still written for audit
    assert os.path.isfile(result["report"])
    assert os.path.isfile(result["broadcast"])


def test_full_pass_promotes_process_to_results(workspace, monkeypatch):
    monkeypatch.setenv("CHELATE_UNSAFE_AUTO_APPROVE", "1")  # scripted
    monkeypatch.setattr(router, "load_default_registry",
                        lambda: _FakeRegistry())
    monkeypatch.setattr(router, "run_skill",
                        lambda rec, root, action, extra, timeout=600, debug=False:
                        _record("PASS", skill=rec.name))
    result = router.run(str(workspace), mode="a", input_kind="pdf",
                        require_approval=False)
    assert result["terminated_by"] is None
    assert result["promoted"] is True
    # the run reports what results/ holds with no promotion behind it
    assert result["results_audit"] == {
        "ok": True, "promotions": 1, "unapproved": [], "modified": [],
        "tampered": []}
    promoted = list((workspace / "results").glob("promoted_*"))
    assert len(promoted) == 1
    assert (promoted[0] / "gates").is_dir()


def test_red_fail_output(workspace, monkeypatch, capsys):
    monkeypatch.setattr(router, "load_default_registry",
                        lambda: _FakeRegistry())
    monkeypatch.setattr(router, "run_skill",
                        lambda rec, root, action, extra, timeout=600, debug=False:
                        _record("FAIL", skill=rec.name))
    # `_color()` honours NO_COLOR before it looks at CHELATE_FORCE_COLOR, so a
    # developer shell that exports NO_COLOR (the standard "no ANSI in pipes"
    # convention) would otherwise fail this test on a correct implementation.
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.setenv("CHELATE_FORCE_COLOR", "1")
    router.run(str(workspace), mode="a", input_kind="pdf")
    out = capsys.readouterr()
    combined = out.out + out.err
    assert "\033[31m" in combined, "FAIL must print in red"
    assert "FAIL" in combined


class _FakeRecord:
    def __init__(self, name, stage):
        self.name, self.stage = name, stage
        self.entrypoint = "run.py"
        self.run_path = f"skills/{name}/run.py"
        self.dependencies = []


class _TypedRecord:
    """Fake SkillRecord with manifest input_types for --inputs wiring."""

    def __init__(self, name, stage, input_types):
        self.name, self.stage = name, stage
        self.input_types = input_types
        self.entrypoint = "run.py"
        self.run_path = f"skills/{name}/run.py"
        self.dependencies = []


# ------------------------------------------------------- --inputs auto-wiring

def test_auto_input_wiring_follows_manifest_types():
    flat = [("gates", _TypedRecord("data-profiler", "gates",
                                   ["csv", "dataset"])),
            ("gates", _TypedRecord("reference-auditor", "gates",
                                   ["markdown"]))]
    auto, warnings = router._auto_input_args(
        flat, ["/ws/data.csv"], probe=lambda rec: True)
    assert auto == {"data-profiler": ["--input", "/ws/data.csv"]}
    assert warnings == []


def test_auto_input_wiring_skips_adapters_without_input_flag():
    flat = [("gates", _TypedRecord("formula-validator", "gates",
                                   ["plain_text"])),
            ("gates", _TypedRecord("reference-auditor", "gates",
                                   ["markdown"]))]
    auto, warnings = router._auto_input_args(
        flat, ["/ws/draft.md"],
        probe=lambda rec: rec.name == "reference-auditor")
    assert auto == {"reference-auditor": ["--input", "/ws/draft.md"]}
    assert warnings == []


def test_auto_input_wiring_warns_when_no_skill_accepts_input():
    flat = [("gates", _TypedRecord("data-profiler", "gates", ["csv"]))]
    # photo.xyz declares no manifest type (reported by run(), not here);
    # data.csv matches the type but the probe rejects the adapter
    auto, warnings = router._auto_input_args(
        flat, ["/ws/photo.xyz", "/ws/a.csv"], probe=lambda rec: False)
    assert auto == {}
    assert len(warnings) == 1 and "csv" in warnings[0]


def test_auto_input_wiring_keeps_first_file_per_skill():
    flat = [("gates", _TypedRecord("data-profiler", "gates", ["csv"]))]
    auto, warnings = router._auto_input_args(
        flat, ["/ws/a.csv", "/ws/b.csv"], probe=lambda rec: True)
    assert auto == {"data-profiler": ["--input", "/ws/a.csv"]}
    assert any("single --input" in w for w in warnings)


def test_input_type_by_ext_covers_documented_inputs():
    assert router.INPUT_TYPE_BY_EXT["md"] == "markdown"
    assert router.INPUT_TYPE_BY_EXT["csv"] == "csv"
    assert router.INPUT_TYPE_BY_EXT["pdf"] == "pdf"
    assert router.INPUT_TYPE_BY_EXT["bib"] == "bib"
    # .py reaches the two engineering gates; before this mapping a Python
    # input narrowed the plan to nothing and the run said "no skills matched".
    assert router.INPUT_TYPE_BY_EXT["py"] == "python"


def test_adapter_probe_detects_input_flag_on_real_adapters():
    from conftest import SKILLS_DIR
    reg = Registry().scan(str(SKILLS_DIR))
    assert router._adapter_accepts_input(reg.get("data-profiler")) is True
    assert router._adapter_accepts_input(reg.get("task-organizer")) is False


def test_dry_run_shows_auto_wired_inputs(workspace, capsys):
    csv = workspace / "data.csv"
    csv.write_text("x,y\n1,2\n", encoding="utf-8")
    result = router.run(str(workspace), mode="c",
                        selected=["data-profiler"], dry_run=True,
                        inputs=[str(csv)])
    entry = result["planned"][0]
    assert entry["skill"] == "data-profiler"
    # The adapter is handed a snapshot of the input, not the input itself:
    # the file it reads cannot be edited out from under it mid-run.
    assert os.path.basename(entry["input"]) == "data.csv"
    assert ".chelate" in entry["input"] and "snapshots" in entry["input"]
    assert result["snapshot"]["files"]["data.csv"] ==         os.path.relpath(entry["input"], workspace).replace(os.sep, "/")
    assert "--input" in capsys.readouterr().out


@_needs_pandas
def test_inputs_auto_wired_end_to_end(workspace, tmp_path, monkeypatch):
    """--inputs data.csv must reach data-profiler without --skill-arg."""
    monkeypatch.setenv("CHELATE_UNSAFE_AUTO_APPROVE", "1")  # scripted
    csv = tmp_path / "data.csv"
    csv.write_text("x,y\n1,2\n3,4\n5,6\n", encoding="utf-8")
    result = router.run(str(workspace), mode="c",
                        selected=["data-profiler"], inputs=[str(csv)],
                        require_approval=False)
    assert result["terminated_by"] is None
    assert result["promoted"] is True
    wired = result["auto_inputs"]["data-profiler"]
    assert os.path.basename(wired) == "data.csv"
    assert "snapshots" in wired           # a frozen copy, not the live file
    decision = result["decisions"][0]
    assert decision["status"] == "PASS"
    assert "--input" in decision["command"]
    assert wired in decision["command"]


def test_run_skill_routes_sandbox_required_to_multiprocessing(tmp_path):
    """A record with sandbox_required=True must be dispatched through the
    multiprocessing sandbox and report UNVERIFIED (not crash) when the
    child cannot start (run.py missing)."""
    class _SandboxRec:
        name = "demo-sandbox-skill"
        stage = "gates"
        run_path = "skills/__nonexistent__/run.py"
        dependencies = []
        sandbox_required = True

    rec = _SandboxRec()
    record = router.run_skill(rec, str(tmp_path), "gate", [], timeout=10,
                             debug=False)
    assert record["status"] == "UNVERIFIED"
    assert record["sandbox"] is False  # it failed fast, not by timeout
    assert "sandbox child" in record["reason"]


def test_run_skill_routes_non_sandbox_via_subprocess(monkeypatch):
    """A record without sandbox_required keeps using the v1.1.x subprocess
    path (verified by faking the sandbox module function and ensuring it is
    NOT called)."""
    called = []

    def _fake_sandboxed(*a, **k):
        called.append(True)
        return {"status": "PASS"}

    import core.sandbox as sandbox_mod
    monkeypatch.setattr(sandbox_mod, "run_skill_sandboxed", _fake_sandboxed)

    class _PlainRec:
        name = "demo-plain-skill"
        stage = "gates"
        run_path = "skills/__nonexistent__/run.py"
        dependencies = []
        sandbox_required = False

    router.run_skill(_PlainRec(), "/tmp/x", "gate", [], timeout=10)
    assert not called, "sandbox path must NOT be used for sandbox_required=false"


class _FakeRegistry:
    """Minimal 4-skill pipeline: pdf ingest -> 2 gates -> processor."""

    def __init__(self):
        self.errors = []
        self._all = [_FakeRecord("fulltext-extractor", "ingest"),
                     _FakeRecord("formula-validator", "gates"),
                     _FakeRecord("reference-auditor", "gates"),
                     _FakeRecord("longitudinal-analysis", "gates")]

    def all(self):
        return list(self._all)

    def by_stage(self, stage):
        return [r for r in self._all if r.stage == stage]

    def by_input(self, kind, stage=None):
        pool = self.by_stage(stage) if stage else self._all
        return [r for r in pool if r.name == "fulltext-extractor"]

    def get(self, name):
        return next((r for r in self._all if r.name == name), None)

    def names(self):
        return [r.name for r in self._all]

    def __len__(self):
        return len(self._all)


def test_inputs_narrow_the_plan_to_matching_skills(workspace, capsys):
    csv = workspace / "data.csv"
    csv.write_text("x,y\n1,2\n", encoding="utf-8")
    result = router.run(str(workspace), mode="a", inputs=[str(csv)],
                        dry_run=True)
    names = [p["skill"] for p in result["planned"]]
    # only csv-accepting skills survive the filter; pdf/bib/markdown/
    # video/query consumers drop out instead of crashing on missing args.
    # (ml-auditor and longitudinal-analysis declare the csv input type, so
    # they join the plan now that they have graduated from skeletons.)
    assert set(names) == {"conflict-detector", "data-profiler",
                          "longitudinal-analysis", "ml-auditor",
                          "schema-gate"}
    entry = next(p for p in result["planned"] if p["skill"] == "data-profiler")
    assert os.path.basename(entry["input"]) == "data.csv"
    assert "snapshots" in entry["input"]


def test_selected_skills_are_not_filtered_by_inputs(workspace, monkeypatch):
    md = workspace / "draft.md"
    md.write_text("text", encoding="utf-8")
    monkeypatch.setattr(router, "run_skill",
                        lambda rec, root, action, extra, timeout=600,
                        debug=False: _record("PASS", skill=rec.name))
    # formula-validator does not declare markdown, but --selected is
    # explicit intent and must win over the --inputs narrowing
    result = router.run(str(workspace), mode="c",
                        selected=["formula-validator"], inputs=[str(md)])
    assert [d["skill"] for d in result["decisions"]] == ["formula-validator"]


def test_unknown_input_type_yields_empty_plan_with_warning(workspace, capsys):
    xyz = workspace / "photo.xyz"
    xyz.write_text("x", encoding="utf-8")
    result = router.run(str(workspace), mode="a", inputs=[str(xyz)],
                        dry_run=True)
    assert result.get("note") == "no skills matched the requested pipeline"
    assert "results_audit" in result
    out = capsys.readouterr().out
    assert "[INPUT]" in out and "xyz" in out


def test_a_selected_name_that_does_not_exist_is_an_error(workspace):
    """A typo must not read as a successful run that did nothing."""
    result = router.run(str(workspace), mode="c",
                        selected=["reference-audit0r"])
    assert "error" in result
    assert "reference-audit0r" in result["error"]
    assert result["decisions"] == []
    assert result["promoted"] is False
    assert "results_audit" in result


def _write_gate(workspace, skill, status, stamp):
    gates = workspace / "process" / "gates"
    gates.mkdir(parents=True, exist_ok=True)
    path = gates / f"{skill}_{stamp}.json"
    path.write_text(json.dumps({
        "skill": skill, "status": status, "reason": f"{status} for {skill}",
        "timestamp": stamp,
        # A real gate carries the writer's contract; without it a PASS is
        # unbound and promotion refuses it by design.
        "provenance": {"gate_contract": 2, "skill_version": "test",
                       "skill_digest": ""}}), encoding="utf-8")
    return path


def test_promotion_is_withheld_while_a_failed_gate_stands(workspace,
                                                          monkeypatch):
    """A FAIL from an earlier run is not erased by a later, narrower plan.

    Driving a manuscript through the pipeline exposed this: reference-auditor
    failed on a DOI, and a later `--mode a` run planned only the ingest stage
    -- then promoted process/ and copied the FAIL gate into results/.
    """
    _write_gate(workspace, "reference-auditor", "FAIL", "20260101T000000Z")
    monkeypatch.setenv("CHELATE_HUMAN", "1")
    monkeypatch.setattr(router, "load_default_registry",
                        lambda: _FakeRegistry())
    monkeypatch.setattr(router, "run_skill",
                        lambda rec, root, action, extra, timeout=600, debug=False:
                        _record("PASS", skill=rec.name))

    result = router.run(str(workspace), mode="a", input_kind="pdf",
                        require_approval=False)

    assert result["promoted"] is False
    assert result["blocked"] == "gate"
    assert "reference-auditor" in result["reason"]
    assert not list((workspace / "results").glob("promoted_*"))


def test_promote_refuses_directly_while_a_failed_gate_stands(workspace):
    _write_gate(workspace, "reference-auditor", "FAIL", "20260101T000000Z")
    with pytest.raises(router.PromotionLocked):
        router.promote(str(workspace), "20260101T000000Z")


def test_re_running_the_failed_skill_clears_the_lock(workspace):
    _write_gate(workspace, "reference-auditor", "FAIL", "20260101T000000Z")
    assert router.failed_gates(str(workspace))

    _write_gate(workspace, "reference-auditor", "PASS", "20260102T000000Z")
    assert router.failed_gates(str(workspace)) == []
    assert router.promote(str(workspace), "20260103T000000Z") is not None


def test_the_cli_exits_non_zero_for_an_unknown_selected_skill(workspace):
    proc = subprocess.run(
        [sys.executable, "cli.py", "pipeline", "--root", str(workspace),
         "--mode", "c", "--selected", "nope"],
        cwd=str(REPO_ROOT), capture_output=True, text=True,
        stdin=subprocess.DEVNULL)
    assert proc.returncode == 1
    assert "unknown skill(s)" in proc.stdout


def test_legacy_usage_error_degrades_to_unverified(tmp_path):
    """An argparse usage error is 'not verified', never a data FAIL.

    conflict-detector's legacy CLI requires --config; invoked without it
    (as the Router does when no input was wired) it must emit UNVERIFIED
    so an incomplete invocation cannot hard-block the pipeline.
    """
    import json
    import subprocess
    import sys
    from conftest import REPO_ROOT

    ws = tmp_path / "ws"
    (ws / "process" / "gates").mkdir(parents=True)
    proc = subprocess.run(
        [sys.executable, "skills/conflict-detector/run.py",
         "--root", str(ws), "--action", "gate"],
        cwd=str(REPO_ROOT), capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0
    gates = sorted((ws / "process" / "gates").glob("conflict-detector_*.json"))
    assert gates, proc.stdout + proc.stderr
    gate = json.loads(gates[-1].read_text(encoding="utf-8"))
    assert gate["status"] == "UNVERIFIED"
    assert "invocation incomplete" in gate["reason"]
