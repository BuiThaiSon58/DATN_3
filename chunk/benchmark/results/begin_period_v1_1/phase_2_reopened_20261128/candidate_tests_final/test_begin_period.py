from pathlib import Path
import sys
import pytest

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "candidate_source_final"))
from begin_period import collect_comparative_evidence, resolve_begin_period

def evidence(day, status):
    return {"date": day, "applicability_status": status}

@pytest.mark.parametrize("candidates,expected,reason", [
    ([evidence("2026-02-10","APPLICABLE")], "2026-02-10", "RESOLVED"),
    ([evidence("2026-02-10","APPLICABLE")]*2, "2026-02-10", "RESOLVED"),
    ([evidence("2026-02-10","APPLICABLE"),evidence("2026-01-01","NOT_APPLICABLE")], "2026-02-10", "RESOLVED"),
    ([evidence("2026-02-10","APPLICABLE"),evidence("2026-01-01","APPLICABLE")], None, "TABLE_AS_OF_DATE_CONFLICT"),
    ([], None, "COMPARATIVE_AS_OF_DATE_MISSING"),
    ([evidence("2026-02-10","APPLICABLE"),evidence("2026-01-01","UNVERIFIED")], None, "BEGIN_PERIOD_APPLICABILITY_UNVERIFIED"),
    ([evidence("2026-01-01","APPLICABLE")], "2026-01-01", "RESOLVED"),
    ([evidence("2025-12-31","APPLICABLE")], "2025-12-31", "RESOLVED"),
    ([evidence("2026-04-01","APPLICABLE")], "2026-04-01", "RESOLVED"),
    ([evidence("2025-10-01","APPLICABLE")], "2025-10-01", "RESOLVED"),
    ([evidence("2026-02-10","APPLICABLE"),evidence(None,"UNVERIFIED")], None, "BEGIN_PERIOD_APPLICABILITY_UNVERIFIED"),
])
def test_resolution(candidates,expected,reason):
    period,status,trace=resolve_begin_period(candidates,{"value_index":1},{"raw_text":"So dau ky"})
    assert status==reason and trace["selected_date"]==expected
    assert (period or {}).get("date")==expected
    assert len(trace["accepted_evidence"])+len(trace["rejected_evidence"])+len(trace["unverified_evidence"])==len(candidates)

def test_source_clause_roles():
    clauses="So lieu so sanh cua Bao cao tinh hinh tai chinh la so lieu bao cao nam ket thuc ngay 31/12/2025. So lieu so sanh cua Bao cao ket qua hoat dong va Bao cao luu chuyen tien te ket thuc ngay 30/06/2025. Ke tu ngay 01/01/2026, Cong ty ap dung che do ke toan."
    vals=collect_comparative_evidence({7:clauses},lambda text:[d for raw,d in [("31/12/2025","2025-12-31"),("30/06/2025","2025-06-30"),("01/01/2026","2026-01-01")] if raw in text])
    assert {r["date"]:r["statement_family"] for r in vals}=={"2025-12-31":"FINANCIAL_POSITION","2025-06-30":"DURATION_STATEMENTS","2026-01-01":"ACCOUNTING_POLICY"}

def test_no_implicit_year_end_from_general_note():
    vals=collect_comparative_evidence({2:"So lieu so sanh la so lieu tren Bao cao tai chinh cho nam tai chinh 2024 ket kh.",3:"Nien do ke toan ket thuc 31/12 hang nam."},lambda _:[])
    assert vals and all(v["date"] is None for v in vals)

from begin_period import apply_source_scope, direct_column_evidence, primary_statement_text

def test_scope_verification():
    target=dict(column_verified=True,statement_family="FINANCIAL_POSITION",
                statement_scope="CONSOLIDATED",table_scope_basis="PRIMARY_STATEMENT_HEADER")
    cases=[dict(semantic_role="COMPARATIVE_AS_OF_DATE",date="2025-12-31",statement_scope="CONSOLIDATED"),
           dict(semantic_role="COMPARATIVE_AS_OF_DATE",date="2026-01-01",statement_scope="SEPARATE"),
           dict(semantic_role="ACCOUNTING_POLICY_EFFECTIVE_DATE",date="2026-01-01"),
           dict(semantic_role="UNVERIFIED_COMPARATIVE_ROLE",date=None)]
    assert [e["applicability_status"] for e in apply_source_scope(cases,target)]==[
        "APPLICABLE","NOT_APPLICABLE","NOT_APPLICABLE","UNVERIFIED"]
    assert apply_source_scope(cases[:1],{**target,"statement_family":None})[0]["applicability_status"]=="UNVERIFIED"

def test_header_parent_other_column_is_unverified():
    header={"raw_text":"So dau ky tai ngay 01/01/2026","scope_status":"VERIFIED","covered_column_ordinals":[3]}
    target={"page":4,"value_index":1,"source_column_ordinal":1,"column_verified":True}
    result=direct_column_evidence({"parent_header":header},target,lambda text:["2026-01-01"])
    assert result[0]["applicability_status"]=="UNVERIFIED"
    result=direct_column_evidence({"parent_header":header},{**target,"source_column_ordinal":3},lambda text:["2026-01-01"])
    assert result[0]["applicability_status"]=="APPLICABLE"

def test_separate_statement_from_notes():
    assert primary_statement_text("BAO CAO TINH HINH TAI CHINH\nTai ngay")
    assert not primary_statement_text("BAN THUYET MINH BAO CAO TAI CHINH\nBao cao tinh hinh tai chinh")


@pytest.mark.parametrize("name", [
    "BID_Baocaotaichinh_6T_2026_Soatxet_Hopnhat",
    "GAS_Baocaotaichinh_6T_2026_Soatxet_Congtyme",
])
def test_real_comparative_clauses(name):
    import json
    import os
    from begin_period import fold
    root = Path(os.environ["SGSTR_FIXTURE_ROOT"])
    f = next((root / "chunk/benchmark/data/adaptation/chunks/ocr_cache" / name).glob("p0016_*.json"))
    text=json.loads(f.read_text(encoding="utf8"))["text"]
    def dates(clause):
        day_formats = {
            "31 thang 12 nam 2025": "2025-12-31",
            "30 thang 6 nam 2025": "2025-06-30",
            "01 thang 01 nam 2026": "2026-01-01",
        }
        return [day for raw,day in day_formats.items() if raw in " ".join(fold(clause).split())]
    evidence = collect_comparative_evidence({16:text},dates)
    roles = {x["date"]:x["semantic_role"] for x in evidence if x["date"]}
    assert roles["2025-12-31"] == "COMPARATIVE_AS_OF_DATE"
    assert roles["2025-06-30"] == "OTHER_STATEMENT_COMPARISON"
    if "GAS_" in name:
        assert roles["2026-01-01"] == "ACCOUNTING_POLICY_EFFECTIVE_DATE"

def test_section_caption_is_not_unverified_comparison():
    source = "9. So lieu so sanh\nSo lieu so sanh la so lieu tren Bao cao tinh hinh tai chinh ket thuc ngay 31/12/2025."
    evidence = collect_comparative_evidence({2:source},lambda x:["2025-12-31"] if "31/12/2025" in x else [])
    assert len(evidence)==1 and evidence[0]["date"]=="2025-12-31"


def test_future_and_presentation_clauses_are_not_opening_dates():
    source=("Cac thay doi se anh huong den so lieu so sanh tren bao cao tai chinh trong tuong lai. "
            "Cong ty lua chon khong phan loai tai so lieu so sanh theo huong dan tai dieu khoan chuyen tiep.")
    candidates=collect_comparative_evidence({1:source},lambda _:[])
    assert [r["semantic_role"] for r in candidates]==["FUTURE_COMPARISON","PRESENTATION_POLICY"]
    scoped=apply_source_scope(candidates,{})
    assert [r["applicability_status"] for r in scoped]==["NOT_APPLICABLE","NOT_APPLICABLE"]

@pytest.mark.parametrize("known",[True,False])
def test_begin_period_atomic_publishing_with_source_contract(known):
    import importlib.util
    import os
    runtime=Path(os.environ["SGSTR_FIXTURE_ROOT"])
    f=runtime/"chunk/benchmark/src/sgstr/temporal_pipeline.py"
    spec=importlib.util.spec_from_file_location("phase_2_candidate_temporal_test",f)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    class Legacy:
        @staticmethod
        def period_key(p):
            return (p["type"],p.get("date"))
        @staticmethod
        def period_label(p):
            return p.get("date")
    def h(semantic,x):
        return dict(raw=semantic,relative_semantic=semantic,normalized="RELATIVE:"+semantic,
                    period_type="RELATIVE",bbox=dict(left=x,top=10,right=x+5,bottom=20),center_x=x+2)
    region=dict(bbox=dict(left=0,top=0,right=100,bottom=100),period_candidates=[h("END_PERIOD",40),h("BEGIN_PERIOD",60)])
    evidence=[dict(value_index=i,period=None,child_header={},parent_header=None) for i in range(2)]
    detail=dict(start="2026-01-01",end="2026-06-30",begin_period_candidates=[
        dict(date="2025-12-31" if known else None,semantic_role="COMPARATIVE_AS_OF_DATE")])
    e2=dict(status="FAIL",failure_reason="TEMPORAL_HYPOTHESIS_INCOMPLETE",
            alignment_evidence=evidence,column_periods=[None,None],canonical_period_keys=[])
    result=module.enrich_relative_parent_evidence(e2,region,Legacy(),detail,"BALANCE_SHEET","BAO CAO TINH HINH TAI CHINH")
    assert (result["status"]=="PASS")==known
    assert [bool(v.get("published_period")) for v in result["alignment_evidence"]]==[known,known]
    assert result["temporal_resolution_audit"]["hypotheses"][-1]["begin_period_evidence_trace"]
