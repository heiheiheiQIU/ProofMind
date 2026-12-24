"""Index explicitly provided evidence text; display names are never opened."""

from _protocol import ProtocolError, positive_int, require_fields, run, string


def index_evidence(obj):
    require_fields(obj, "source", "version", "start", "text")
    source = string(obj["source"])
    version = string(obj["version"])
    start = positive_int(obj["start"])
    text = string(obj["text"], nonempty=False)
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    records = []
    for line, original in enumerate(normalized.split("\n"), 1):
        if original.strip():
            records.append({"id": f"E{start + len(records)}", "source": source,
                            "version": version, "line": line, "text": original})
    if not records:
        raise ProtocolError("EMPTY_INPUT", "请提供至少一行非空的授权证据正文")
    return records


if __name__ == "__main__":
    raise SystemExit(run(index_evidence))
