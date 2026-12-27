"""Check an exact substring against the caller-retrieved index record."""

import re

from _protocol import ProtocolError, invalid, positive_int, require_fields, run, string


def verify_quote(obj):
    require_fields(obj, "evidence", "quote")
    record = obj["evidence"]
    require_fields(record, "id", "source", "version", "line", "text")
    evidence_id = string(record["id"])
    if re.fullmatch(r"E[1-9][0-9]*", evidence_id) is None:
        raise invalid("请使用已建索引中的有效 E 编号")
    string(record["source"])
    string(record["version"])
    positive_int(record["line"])
    original = string(record["text"])
    quote = string(obj["quote"], nonempty=False)
    if not quote.strip() or quote not in original:
        raise ProtocolError("QUOTE_MISMATCH", "请从该证据原文选择非空、连续且完全一致的短引文")
    # No offset is supplied. If any occurrence loses a negator, ask for context.
    pos = original.find(quote)
    while pos >= 0:
        prefix = original[max(0, pos-16):pos].rstrip()
        if re.search(r"(?:未曾|未能|没有|并非|不能|尚未|不再|从未|未|不|无法|并无|\bnot|\bnever)$",
                     prefix, re.I):
            raise ProtocolError("QUOTE_CONTEXT", "引文前有否定词，请扩展至包含完整限定语的原句")
        pos = original.find(quote, pos+1)
    return {"id": evidence_id, "matched": True}


if __name__ == "__main__":
    raise SystemExit(run(verify_quote))
