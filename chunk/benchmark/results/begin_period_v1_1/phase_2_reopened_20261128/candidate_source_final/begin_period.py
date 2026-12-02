"""Source-scoped comparative dates for the BEGIN_PERIOD resolver only."""

from datetime import date
import re
import unicodedata


_STATEMENTS = re.compile(
    r"bao cao (?:tinh hinh tai chinh|ket qua hoat dong(?: kinh doanh)?|luu chuyen tien te)"
    r"|bang can doi(?: ke toan)?"
)
_COMPARISON = re.compile(r"s[o6]\s+lieu\s+so\s+sanh")
_POLICY = re.compile(r"(?:ke tu|bat dau ap dung) ngay")
_CLAUSE_END = re.compile(r"(?<=[0-9A-Za-z)])\.(?=\s|$)|[;!?]")
_AMOUNT = re.compile(r"(?<![\d.,])\d{1,3}(?:[.,]\d{3}){2,}(?![\d.,])")


def fold(text):
    return "".join(
        c for c in unicodedata.normalize("NFD", text.lower().replace("\u0111", "d"))
        if not unicodedata.combining(c)
    )


def statement_family(text):
    if "tinh hinh tai chinh" in text or "bang can doi" in text:
        return "FINANCIAL_POSITION"
    if "ket qua hoat dong" in text or "luu chuyen tien te" in text:
        return "DURATION_STATEMENTS"
    return None


def collect_comparative_evidence(pages, source_dates):
    candidates = []
    for page, raw in sorted(pages.items()):
        normalized = fold(raw)
        starts = sorted({0,len(raw),*(m.start() for m in _COMPARISON.finditer(normalized)),
                         *(m.start() for m in _POLICY.finditer(normalized)),
                         *(m.end() for m in _CLAUSE_END.finditer(normalized))})
        for left,right in zip(starts,starts[1:]):
            segment = normalized[left:right]
            policy = bool(_POLICY.match(segment))
            if not policy and not _COMPARISON.match(segment):
                continue
            # The index heading immediately before the actual sentence is a
            # label, not a comparative assertion with a missing date.
            if _COMPARISON.fullmatch(segment.strip()):
                continue
            refs = list(_STATEMENTS.finditer(segment))
            # Separate a second report family in a multi-report clause before
            # reading any dates, while retaining the original source span.
            boundaries = [0]
            family = statement_family(refs[0].group()) if refs else None
            families = [family]
            for match in refs[1:]:
                current = statement_family(match.group())
                if current != families[-1]:
                    boundaries.append(match.start())
                    families.append(current)
            ends = boundaries[1:] + [len(segment)]
            for i,(start,end) in enumerate(zip(boundaries,ends)):
                clause = raw[left+start:left+end].strip()
                statement = "ACCOUNTING_POLICY" if policy else families[i]
                role = ("COMPARATIVE_AS_OF_DATE" if statement=="FINANCIAL_POSITION" else
                        "OTHER_STATEMENT_COMPARISON" if statement=="DURATION_STATEMENTS" else
                        "ACCOUNTING_POLICY_EFFECTIVE_DATE" if policy else "UNVERIFIED_COMPARATIVE_ROLE")
                if role=="UNVERIFIED_COMPARATIVE_ROLE":
                    before=normalized[max(0,left+start-130):left+start]
                    if "trong tuong lai" in fold(clause):
                        role="FUTURE_COMPARISON"
                    elif re.search(r"khong phan loai(?:\s+\w+){0,3}\s*$",before):
                        role="PRESENTATION_POLICY"
                for day in source_dates(fold(clause)) or [None]:
                    candidates.append(dict(
                        evidence_id=f"bp_clause_{page}_{left+start}_{len(candidates)}",
                        date=day,source_level="DOCUMENT_NOTE",source_page=page,source_bbox=None,
                        token_ids=[],source_span=[left+start,left+end],source_clause=clause,
                        statement_family=statement,semantic_role=role,
                        statement_scope=statement_scope(clause),
                    ))
    return candidates


def statement_scope(text):
    text=fold(text)
    if "hop nhat" in text:
        return "CONSOLIDATED"
    if re.search(r"(?:tai chinh|ke toan)\s+rieng",text):
        return "SEPARATE"
    return None


def primary_statement_text(text):
    prefix = fold(text)[:1200]
    return not re.search(r"(?:thuyet minh bao cao|ban thuyet minh)",prefix) and bool(re.search(
        r"(?m)^\W*(?:bao cao tinh hinh tai chinh|bang can doi ke toan)\b",prefix))


def amount_pairs(lines):
    result = set()
    for line in lines:
        tokens = _AMOUNT.findall(line)
        if len(tokens) < 2:
            continue
        for a,b in zip(tokens[::2],tokens[1::2]):
            av,bv=(re.sub(r"[.,]","",x) for x in (a,b))
            if av!=bv:
                result.add((av,bv))
    return result


def build_target(page_number, value_index, path, page_text, table_region, local_lines, primary_pairs):
    table = path.get("table") or {}
    child = path.get("child_header") or {}
    numeric = path.get("numeric_column") or {}
    scope_verified = (table.get("scope_status")==child.get("scope_status")==numeric.get("scope_status")=="VERIFIED"
                      and child.get("relative_semantic")=="BEGIN_PERIOD")
    is_primary = primary_statement_text(page_text)
    folded_page = " ".join(fold(page_text).replace("|", " ").split())
    note_link = bool(re.search(
        r"thong tin bo sung cho cac khoan muc trinh bay tren bao cao tinh hinh tai chinh",
        folded_page,
    )) and not bool(re.search(
        r"thong tin bo sung.{0,90}bao cao (?:ket qua|luu chuyen)", folded_page,
    ))
    bounds = table.get("bbox") or {}
    overlapping = [line.get("raw_text","") for line in local_lines
                   if (line.get("bbox") or {}).get("top",-1)>=bounds.get("top",0)
                   and (line.get("bbox") or {}).get("bottom",0)<=bounds.get("bottom",-1)]
    linked_pairs = sorted(amount_pairs(overlapping)&primary_pairs)
    return dict(page=page_number,value_index=value_index,table_bbox=table.get("bbox"),
                table_title=table.get("title"),source_column_ordinal=path.get("source_column_ordinal"),
                statement_scope=statement_scope(page_text),column_verified=scope_verified,
                statement_family="FINANCIAL_POSITION" if is_primary or note_link or linked_pairs else None,
                table_scope_basis="PRIMARY_STATEMENT_HEADER" if is_primary else
                "EXPLICIT_FINANCIAL_POSITION_NOTE_SECTION" if note_link else
                "MATCHED_COMPARATIVE_BALANCE_PAIR" if linked_pairs else None,
                matched_balance_pairs=linked_pairs)


def apply_source_scope(candidates, target):
    result=[]
    for evidence in candidates:
        role=evidence["semantic_role"]
        scope=evidence.get("statement_scope")
        target_scope=target.get("statement_scope")
        if role in {"OTHER_STATEMENT_COMPARISON","ACCOUNTING_POLICY_EFFECTIVE_DATE","FUTURE_COMPARISON","PRESENTATION_POLICY"}:
            status,reason="NOT_APPLICABLE","OTHER_SOURCE_ROLE"
        elif scope and target_scope and scope!=target_scope:
            status,reason="NOT_APPLICABLE","DIFFERENT_REPORTING_SCOPE"
        elif scope and not target_scope:
            status,reason="UNVERIFIED","REPORTING_SCOPE_UNVERIFIED"
        elif (role=="COMPARATIVE_AS_OF_DATE" and evidence.get("date") and target.get("column_verified")
              and target.get("statement_family")=="FINANCIAL_POSITION"):
            status,reason="APPLICABLE",target["table_scope_basis"]
        else:
            status,reason="UNVERIFIED","ROLE_OR_TARGET_LINK_UNVERIFIED"
        result.append({**evidence,"applicability_status":status,"applicability_reason":reason})
    return result


def resolve_begin_period(candidates, target, header):
    groups={k:[] for k in ("APPLICABLE","NOT_APPLICABLE","UNVERIFIED")}
    for item in candidates:
        checked=item
        if item["applicability_status"]=="APPLICABLE":
            try:
                date.fromisoformat(item.get("date") or "")
            except ValueError:
                checked={**item,"applicability_status":"UNVERIFIED","applicability_reason":"INVALID_OR_MISSING_DATE"}
        groups[checked["applicability_status"]].append(checked)
    accepted=groups["APPLICABLE"]
    unresolved=groups["UNVERIFIED"]
    eligible=sorted({e["date"] for e in accepted})
    chosen=eligible[0] if len(eligible)==1 else None
    competing=[e for e in unresolved if e.get("date")!=chosen or chosen is None]
    if len(eligible)>1:
        status="TABLE_AS_OF_DATE_CONFLICT"
    elif competing:
        status="BEGIN_PERIOD_APPLICABILITY_UNVERIFIED"
    elif not chosen:
        status="COMPARATIVE_AS_OF_DATE_MISSING"
    else:
        status="RESOLVED"
    if status!="RESOLVED":
        chosen=None
    rule="BEGIN_PERIOD_VERIFIED_SOURCE_COMPARISON" if chosen else None
    trace=dict(target_context=target,header_evidence=header,candidate_evidence=candidates,
               accepted_evidence=accepted,rejected_evidence=groups["NOT_APPLICABLE"],unverified_evidence=unresolved,
               eligible_dates=eligible,conflict_dates=eligible if len(eligible)>1 else [],selected_date=chosen,
               resolution_rule=rule,resolution_status=status,abstain_reason=None if chosen else status)
    period=(dict(type="POINT_IN_TIME",date=chosen,label=chosen,raw_text=header.get("raw_text"),
                 role="TABLE_PERIOD",source="SGSTR_SOURCE_GROUNDED_RELATIVE_HEADER",resolution_rule=rule,
                 temporal_evidence=[e for e in accepted if e["date"]==chosen]) if chosen else None)
    return period,status,trace


def direct_column_evidence(path, target, source_dates):
    result = []
    for level in ("child_header","parent_header"):
        header=path.get(level) or {}
        text=fold(header.get("raw_text") or "")
        if not re.search(r"\b(?:so (?:du )?dau ky|tai ngay dau ky|ngay dau ky)\b",text):
            continue
        for day in source_dates(text):
            verified=target.get("column_verified") and header.get("scope_status")=="VERIFIED"
            if level=="parent_header":
                verified=verified and target.get("source_column_ordinal") in (header.get("covered_column_ordinals") or [])
            result.append(dict(evidence_id=f"bp_direct_{level}_{target.get('value_index')}",date=day,
                source_level=level.upper(),source_page=target.get("page"),source_clause=header.get("raw_text"),
                source_bbox=header.get("bbox"),token_ids=header.get("token_ids") or [],source_span=None,
                semantic_role="COLUMN_OPENING_DATE",statement_family=target.get("statement_family"),
                applicability_status="APPLICABLE" if verified else "UNVERIFIED",
                applicability_reason="VERIFIED_HEADER_PATH" if verified else "COLUMN_SCOPE_UNVERIFIED"))
    return result
