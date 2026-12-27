"""CLI equivalence, failure isolation, and local process latency."""
import json
from pathlib import Path
import statistics
import subprocess
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
TEXT = (ROOT / "examples/01-equipment/input.md").read_text(encoding="utf-8-sig")
LINES = TEXT.split("record.md v1\n")[1].splitlines()[:2]
RECORD = dict(source="record.md", version="v1", start=1, text="\n".join(LINES))
QUOTES = [dict(id="E1", quote="随机森林输出剩余天数"),
          dict(id="E1", quote="生成维修摘要"), dict(id="E2", quote="80%升至90%")]
RATE = dict(kind="rate", before=80, after=90, unit="%")
PAYLOAD = dict(record=RECORD, quotes=QUOTES, metrics=[RATE])


def call(script, payload, error=None):
    p = subprocess.run([sys.executable, "-B", str(ROOT / "scripts" / (script + ".py"))],
                       input=json.dumps(payload, ensure_ascii=False).encode(),
                       capture_output=True, timeout=10)
    out = json.loads(p.stdout)
    if p.stderr or p.returncode != int(bool(error)) or out.get("ok") is not (not error):
        raise AssertionError(out)
    if error:
        if out.get("code") != error or "data" in out:
            raise AssertionError(out)
    else:
        return out["data"]


def separate():
    rows = call("index_evidence", RECORD)
    matches = [call("verify_quote", dict(evidence=rows[int(q["id"][1:])-1], quote=q["quote"]))
               for q in QUOTES]
    return dict(records=rows, matches=matches, metrics=[call("calculate_metrics", RATE)])


class BatchTest(unittest.TestCase):
    def test_omitted_negation(self):
        for text, quote in [("未上线", "上线"), ("尚未支持支付", "支持支付"),
                            ("旧版上线，新版未上线", "上线"), ("not deployed", "deployed")]:
            payload = dict(record=dict(RECORD, text=text), metrics=[],
                           quotes=[dict(id="E1", quote=quote)])
            call("check_batch", payload, "QUOTE_CONTEXT")
            payload["quotes"][0]["quote"] = text
            self.assertTrue(call("check_batch", payload)["matches"][0]["matched"])

    def test_equivalent(self):
        self.assertEqual(separate(), call("check_batch", PAYLOAD))

    def test_errors(self):
        for change, code in [
            (dict(quotes=[dict(id="E2", quote="随机森林")]), "QUOTE_MISMATCH"),
            (dict(quotes=[dict(id="E9", quote="x")]), "UNKNOWN_ID"),
            (dict(metrics=[RATE, dict(RATE, before=0)]), "ZERO_BASE"),
            (dict(metrics={}), "INVALID_VALUE"),
            (dict(record=dict(RECORD, text="")), "EMPTY_INPUT")]:
            with self.subTest(code=code):
                call("check_batch", dict(PAYLOAD, **change), code)

    def test_increment(self):
        out = call("check_batch", dict(record=dict(RECORD, start=3, text="\n回归"),
                   quotes=[dict(id="E3", quote="回归")],
                   metrics=[dict(kind="error", before=5, after=4, unit="天")]))
        self.assertEqual(out["records"][0]["line"], 2)
        self.assertEqual(out["metrics"][0]["relative_pct"], -20)

    def test_case_sources(self):
        cases = json.loads((ROOT / "tests/cases.json").read_text(encoding="utf-8-sig"))
        self.assertEqual(len({c["id"] for c in cases}), 30)
        for c in cases:
            self.assertTrue(set(c["required_citations"]) <= {r["id"] for r in c["evidence"]})
            for r in c["evidence"]:
                record = dict(source=r["source"], version=r["version"],
                              start=int(r["id"][1:]), text="\n"*(r["line"]-1)+r["text"])
                out = call("check_batch", dict(record=record, metrics=[],
                           quotes=[dict(id=r["id"], quote=r["text"])]))
                self.assertEqual(out["records"], [r], c["id"])


if __name__ == "__main__":
    if "--bench" in sys.argv:
        timings = [[], []]
        for i in range(10):
            for k in (i % 2, 1-i % 2):
                start = time.perf_counter()
                result = call("check_batch", PAYLOAD) if k else separate()
                timings[k].append((time.perf_counter()-start)*1000)
                if i == 0 and k == 0:
                    baseline = result
                if result != baseline:
                    raise AssertionError("output mismatch")
        for name, samples in zip(("separate", "batch"), timings):
            print(name, "median ms", round(statistics.median(samples), 2),
                  "samples", [round(t, 1) for t in samples])
    else:
        unittest.main()
