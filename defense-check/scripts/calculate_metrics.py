"""Compute signed deltas only; the caller establishes comparability and purpose."""

from decimal import localcontext

from _protocol import ProtocolError, invalid, json_number, number, require_fields, run, string


def calculate_metrics(obj):
    require_fields(obj, "kind", "before", "after", "unit")
    kind = string(obj["kind"])
    unit = string(obj["unit"])
    before = number(obj["before"])
    after = number(obj["after"])
    if kind == "rate":
        if unit != "%" or not (0 <= before <= 100 and 0 <= after <= 100):
            raise invalid("rate 使用 0–100 的百分数值，单位为 %")
        delta_key = "delta_pp"
    elif kind == "error":
        if before < 0 or after < 0:
            raise invalid("error 使用同一单位的非负误差数值")
        delta_key = "delta"
    else:
        raise invalid("kind 只接受 rate 或 error")
    if before == 0:
        raise ProtocolError("ZERO_BASE", "请提供非零基线或只报告绝对变化")
    with localcontext() as context:
        context.prec = 50
        delta = after - before
        relative = delta / before * 100
    return {delta_key: json_number(delta), "relative_pct": json_number(relative)}


if __name__ == "__main__":
    raise SystemExit(run(calculate_metrics))
