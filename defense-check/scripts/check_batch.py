"""One stdin transaction for indexing, exact quotes and comparable metrics."""
from _protocol import ProtocolError, invalid, require_fields, run, string
from index_evidence import index_evidence
from verify_quote import verify_quote
from calculate_metrics import calculate_metrics


def check_batch(obj):
    require_fields(obj, "record", "quotes", "metrics")
    if not isinstance(obj["quotes"], list) or not isinstance(obj["metrics"], list):
        raise invalid("quotes 和 metrics 必须为数组")
    rows = index_evidence(obj["record"])
    by_id = {row["id"]: row for row in rows}
    matches = []
    for item in obj["quotes"]:
        require_fields(item, "id", "quote")
        row = by_id.get(string(item["id"]))
        if row is None:
            raise ProtocolError("UNKNOWN_ID", "请核对本批证据编号")
        matches.append(verify_quote({"evidence": row, "quote": item["quote"]}))
    return {"records": rows, "matches": matches,
            "metrics": [calculate_metrics(m) for m in obj["metrics"]]}


if __name__ == "__main__":
    raise SystemExit(run(check_batch))
