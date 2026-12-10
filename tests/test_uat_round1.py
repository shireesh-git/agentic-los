"""UAT round 1 fixes (hosted-app testing, December 2026):

1. CAD takes all the executed documents in one drop, each filed against its condition.
2. Copilot's "Upload here" files a document by what it is, not blindly against the condition it asked for.
3. Copilot's pending question keeps its count current ("2 of 7 met") without posting a new message.
4. A new prospect's documents can be dropped before Generate CAM; that first drop runs every agent.
5. Executed loan documents dropped on Data Sources are refused (they belong to CAD), not filed as KYC.
"""

import glob
import os
from pathlib import Path

import pytest

from src.application.container import build_container
from src.flow.acquire import classify
from src.flow.acquire.readers import page_texts

ROOT = Path(__file__).resolve().parents[1]
EXECUTED = sorted(glob.glob(str(ROOT / "test-documents/apollo_hospitals/executed_documents/*.pdf"))
                  + glob.glob(str(ROOT / "test-documents/vinati_organics/executed_documents/*.pdf")))


def _text(path) -> str:
    return "\n".join(page_texts(Path(path))[:4])


@pytest.mark.parametrize("path", EXECUTED, ids=lambda p: Path(p).parent.parent.name + "/" + Path(p).stem)
def test_each_executed_document_is_sorted_to_its_condition_even_when_the_file_name_says_nothing(path):
    cid = Path(path).stem
    assert classify.classify_executed(os.path.basename(path), _text(path)) == cid
    assert classify.classify_executed("scan_001.pdf", _text(path)) == cid


def test_executed_documents_are_refused_at_data_sources_but_a_board_resolution_is_kyc():
    assert EXECUTED
    for path in EXECUTED:
        got = classify.is_executed_document("scan_001.pdf", _text(path))
        assert got == (None if Path(path).stem == "board_resolution" else Path(path).stem), path


def test_the_borrowers_own_data_documents_are_not_refused():
    # another lender's sanction letter (banking) and the board resolution for borrowing (KYC) are borrower data
    for path in glob.glob(str(ROOT / "storage/documents/*/banking/sanction_letter.pdf")) + \
            glob.glob(str(ROOT / "storage/documents/*/kyc/board_resolution_borrowing.pdf")):
        assert classify.is_executed_document(os.path.basename(path), _text(path)) is None, path
    for path in glob.glob(str(ROOT / "test-documents/*/demo/**/*.pdf"), recursive=True):
        if "bank_cam" not in path:
            assert classify.is_executed_document(os.path.basename(path), _text(path)) is None, path


# ── the service, on a case at CAD (built by hand: reaching CAD for real needs a CAM run) ──

@pytest.fixture()
def flow(tmp_path, monkeypatch):
    svc = build_container().flow
    case = {"case_id": "LOS-TEST-CAD", "entity_id": "APOL001", "borrower_name": "Apollo Hospitals Enterprise Limited",
            "status": "open", "stage": "cad", "chat": [], "log": [], "offered": {}, "ask": None,
            "conditions": [{"id": c["id"], "when": c["when"], "label": c["label"], "kind": c.get("kind") or [],
                            "status": "auto" if c.get("auto") else "open", "documents": []}
                           for c in svc.cfg()["conditions"]],
            "drawdown": {"amount_cr": 750, "value_date": "2026-12-07"}}
    monkeypatch.setattr(svc, "_require", lambda cid: case)
    monkeypatch.setattr(svc, "_save", lambda c: None)
    monkeypatch.setattr(svc, "_log", lambda *a, **k: None)
    monkeypatch.setattr(svc, "files_root", tmp_path)
    return svc, case, {"user": {"id": "f_cad", "name": "Meera Iyer", "role": "cad"}}


def _files(*stems):
    folder = ROOT / "test-documents/apollo_hospitals/executed_documents"
    return [(f"doc{i}.pdf", (folder / f"{s}.pdf").read_bytes()) for i, s in enumerate(stems)]


def test_cad_drop_files_every_document_against_its_own_condition(flow):
    svc, case, cad = flow
    stems = ["insurance", "board_resolution", "accepted_sanction_letter", "facility_agreement", "security_documents",
             "legal_vetting", "charge_filing"]
    out = svc.upload_documents_auto(case["case_id"], cad, _files(*stems))
    assert [p["condition"] for p in out["placed"]] == stems and not out["unsure"]
    cond = {c["id"]: c for c in case["conditions"]}
    assert all(cond[s]["status"] == "verified" for s in stems)
    assert "7 executed document(s) filed" in case["chat"][-2]["text"] or \
           any("7 executed document(s) filed" in m["text"] for m in case["chat"])


def test_upload_here_files_a_clearly_different_document_by_what_it_is(flow):
    svc, case, cad = flow
    # Copilot asked for the sanction letter; the officer picked the board resolution
    out = svc.upload_documents_auto(case["case_id"], cad, _files("board_resolution"), hint="accepted_sanction_letter")
    assert [p["condition"] for p in out["placed"]] == ["board_resolution"]
    cond = {c["id"]: c for c in case["conditions"]}
    assert cond["accepted_sanction_letter"]["status"] == "open" and cond["insurance"]["documents"] == []
    # a second copy of a met condition is skipped, not added
    out = svc.upload_documents_auto(case["case_id"], cad, _files("board_resolution"))
    assert out["placed"] == [] or out["placed"][0]["condition"] == "board_resolution"


def test_the_pending_question_keeps_its_count_current(flow, monkeypatch):
    svc, case, cad = flow
    svc._ask_next(case)
    first = case["ask"]["text"]
    n = len(case["chat"])
    svc.upload_documents_auto(case["case_id"], cad, _files("board_resolution"))   # not the one asked for
    assert case["ask"]["ref"] == "accepted_sanction_letter" and case["ask"]["text"] != first
    assert svc._cp_progress(case) in case["ask"]["text"]
    assert not any(m["text"] == case["ask"]["text"] and m.get("kind") == "ask" for m in case["chat"][n:])


def test_a_document_dropped_before_generate_cam_runs_every_agent(tmp_path, monkeypatch):
    svc = build_container().flow
    case = {"case_id": "LOS-TEST-RM", "entity_id": "PTEST", "status": "open", "stage": "rm", "chat": [], "ask": None,
            "acquisition": {"state": "pending"}}
    started = []
    monkeypatch.setattr(svc, "_require", lambda cid: case)
    monkeypatch.setattr(svc, "_save", lambda c: None)
    monkeypatch.setattr(svc, "_log", lambda *a, **k: None)
    monkeypatch.setattr(svc, "_at_stage", lambda c, s: {"id": "rm"})
    monkeypatch.setattr(svc, "documents_root", tmp_path)
    monkeypatch.setattr(svc, "_start_acquire", lambda cid, only=None: started.append(only))
    pdf = (ROOT / "test-documents/vinati_organics/demo/kyc/kyc_pack.pdf").read_bytes()
    rm = {"user": {"id": "f_rm", "name": "Ananya Rao", "role": "rm"}}
    svc.upload_source(case["case_id"], rm, "kyc", "kyc_pack.pdf", pdf)
    assert started == [None] and case["acquisition"]["state"] == "running"         # all agents, APIs too
    svc.upload_source(case["case_id"], rm, "kyc", "kyc_pack.pdf", pdf)
    assert started[-1] == {"compliance"}                                              # later: only the reader


# ── round 1, part 2: fixes 6-10 ──

def test_a_wrongly_filed_document_can_be_removed_and_is_kept_aside(tmp_path, monkeypatch):
    svc = build_container().flow
    case = {"case_id": "LOS-TEST-RM", "entity_id": "PTEST", "status": "open", "stage": "rm", "chat": [], "ask": None,
            "is_prospect": True,
            "acquisition": {"state": "done", "sources": {"kyc": {"status": "read", "documents": ["legal_vetting.pdf"]}}}}
    started = []
    monkeypatch.setattr(svc, "_require", lambda cid: case)
    monkeypatch.setattr(svc, "_save", lambda c: None)
    monkeypatch.setattr(svc, "_log", lambda *a, **k: None)
    monkeypatch.setattr(svc, "_at_stage", lambda c, s: {"id": "rm"})
    monkeypatch.setattr(svc, "documents_root", tmp_path)
    monkeypatch.setattr(svc, "_start_acquire", lambda cid, only=None: started.append(only))
    folder = tmp_path / "PTEST" / "kyc"
    folder.mkdir(parents=True)
    (folder / "legal_vetting.pdf").write_bytes(b"%PDF-1.4 demo")
    rm = {"user": {"id": "f_rm", "name": "Ananya Rao", "role": "rm"}}
    svc.remove_source_document(case["case_id"], rm, "kyc", "legal_vetting.pdf")
    assert not (folder / "legal_vetting.pdf").exists() and len(list((folder / "_removed").iterdir())) == 1
    assert case["acquisition"]["sources"]["kyc"]["documents"] == [] and started == [{"compliance"}]
    with pytest.raises(Exception):
        svc.remove_source_document(case["case_id"], rm, "kyc", "../../etc/passwd")


def test_demo_shortcuts_can_be_switched_off(flow, monkeypatch):
    svc, case, cad = flow
    monkeypatch.setattr(svc, "_demo_shortcuts", lambda: False)    # config/data_sources.yaml → demo_shortcuts.enabled
    svc._ask_next(case)
    assert case["ask"]["kind"] == "cond_doc" and case["ask"]["quick"] == []
    with pytest.raises(Exception):
        svc.demo_documents(case["case_id"], cad)


def test_ui_wording_for_a_service_that_is_down_and_the_gst_blocker():
    js = (ROOT / "src/ui/static/js/flow/flow.js").read_text(encoding="utf-8")
    html = (ROOT / "src/ui/templates/flow.html").read_text(encoding="utf-8")
    assert "API · not responding" in html and "srcErr(s)" in html and "This does not block the CAM." in js
    assert "explain the difference to clear it" in js and 'id="sec-verify"' in html
