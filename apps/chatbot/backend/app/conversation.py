"""Resolve follow-ups using prior user constraints, never a generated number."""
import json
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from .documents.finance import BY_CODE, QUARTER_RE, plain, quarter_period, requested
from src.provenance.query_provenance import extract_query_provenance


class Interpretation(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    intent: Literal["SINGLE_FACT", "COMPARISON", "DERIVED", "ENUMERATION", "SYNTHESIS", "NARRATIVE"]
    terms: dict[str, str] = Field(max_length=8)


def validate_plan(raw, question):
    """Only permit verbatim spans and reviewed equivalents, no model-supplied amounts."""
    try:
        proposal = Interpretation.model_validate(json.loads(raw))
    except (ValidationError, ValueError, TypeError):
        return None
    text = plain(question)
    tokens = {"lai rong": "60", "loi nhuan rong": "60", "doanh so thuan": "10",
              "lai truoc thue": "50", "tien va tuong duong tien": "110", "ton kho": "140",
              "lai gop": "20", "gia von": "11"}
    result = question
    for span, code in proposal.terms.items():
        if not span or span not in question or tokens.get(plain(span)) != code or code not in BY_CODE:
            return None
        result = result.replace(span, BY_CODE[code].label)
    if not proposal.terms or len(result) > 50000 or re.search("co dong|cong ty con|chua phan phoi", text):
        return None
    return result, proposal.intent


def rewrite(messages):
    previous = ""
    for msg in messages:
        if msg.role != "user":
            continue
        query = msg.content.strip()
        text = plain(query)
        follow = re.search(r"^(?:con |vay |the |so lieu nay|chi tieu nay|so nay|tang bao nhieu|quy truoc|o trang|trang nao)", text)
        if previous and follow:
            old = plain(previous)
            company = re.search(r"\b(FPT|HPG|VNM)\b", previous, re.I)
            new_company = re.search(r"\b(FPT|HPG|VNM)\b", query, re.I)
            prior = extract_query_provenance(previous)
            explicit = extract_query_provenance(query)
            parts = []
            if not requested(text) and not re.search("loi nhuan|doanh thu|tai san|no phai tra|tien |ton kho", text):
                parts.extend(m.label for m in requested(old))
            if company and not new_company:
                parts.append(company.group().upper())
            if prior["scope"] and not explicit["scope"] and not new_company:
                parts.append("hợp nhất" if prior["scope"] == "CONSOLIDATED" else "riêng")
            quarters = list(QUARTER_RE.finditer(old))
            if not explicit["evidence_periods"] and not explicit["reporting_period"]:
                if quarters:
                    q = quarter_period(quarters[0][0])["label"]
                    year, number = int(q[:4]), int(q[-1])
                    if "quy truoc" in text:
                        year, number = (year, number-1) if number > 1 else (year-1, 4)
                        query = re.sub(r"quý trước", "", query, flags=re.I)
                    parts.append(f"Q{number}/{year}")
                    if "tang bao nhieu" in text and len(quarters) > 1:
                        parts.append(quarters[1][0])
                elif prior["evidence_periods"]:
                    parts.extend("/".join(p["date"].split("-")[::-1])
                                 for p in prior["evidence_periods"] if p.get("date"))
            query = " ".join([query, *parts])
        previous = query
    return previous[:50000]
