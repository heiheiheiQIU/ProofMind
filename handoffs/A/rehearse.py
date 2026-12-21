"""A 组本地联调和人工演练。默认仅检查资源和样例。"""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "defense-check"


def fixtures():
    spec = (ROOT / "team/contract.md").read_text(encoding="utf-8-sig")
    blocks = re.findall(r"~~~text\n(.*?)\n~~~", spec, re.S)
    rows = [json.loads(s) for s in re.search(r"~~~json\n(.*?)\n~~~", spec, re.S)[1].splitlines()]
    if rows[0]["text"] != blocks[0] or rows[2]["evidence"] != rows[1]["data"][0]:
        raise ValueError("合同中的索引输入或引用样例已变化")
    return blocks, rows


def check():
    entry = (SKILL / "SKILL.md").read_text(encoding="utf-8-sig")
    refs = re.findall(r"\]\(([^)]+\.md)\)", entry)
    if not refs or any(not (SKILL / p).is_file() for p in refs):
        raise ValueError("入口引用缺失")
    blocks, rows = fixtures()
    for text in blocks:
        if any(text in (SKILL / p).read_text(encoding="utf-8-sig") for p in refs + ["SKILL.md"]):
            raise ValueError("检查正式入口是否内置演示材料")
    print(f"已核对 {len(refs)} 个资源、{len(blocks)} 段演示证据和接口样例。未调用模型。")
    return blocks, rows


def tools(rows):
    idx, quote, calc = "index_evidence", "verify_quote", "calculate_metrics"
    missing = [n for n in (idx, quote, calc) if not (SKILL / "scripts" / (n+".py")).is_file()]
    if missing:
        print("未联调，缺少脚本：", *missing)
        return 2
    cases = [(idx, rows[0], rows[1]), (quote, rows[2], rows[3]),
             (calc, rows[4], rows[5]), (calc, rows[6], rows[7]),
             (calc, dict(rows[6], before=8, after=6),
              {"ok": True, "data": {"delta": -2, "relative_pct": -25}}),
             (quote, dict(rows[2], quote="预测准确率100%"), "QUOTE_MISMATCH"),
             (calc, dict(rows[4], before=0), "ZERO_BASE"),
             (idx, dict(rows[0], text=""), "EMPTY_INPUT")]
    failed = 0
    for i, (name, payload, expected) in enumerate(cases, 1):
        try:
            proc = subprocess.run([sys.executable, "-B", "-X", "utf8", f"scripts/{name}.py"],
                                  input=json.dumps(payload, ensure_ascii=False), cwd=SKILL,
                                  capture_output=True, encoding="utf-8", timeout=5)
            out = json.loads(proc.stdout)
            if isinstance(expected, str):
                ok = (proc.returncode != 0 and out.get("ok") is False and
                      out.get("code") == expected and bool(str(out.get("need") or "").strip()))
            else:
                ok = proc.returncode == 0 and out.get("ok") is True and out.get("data") == expected["data"]
        except (ValueError, AttributeError, OSError, subprocess.TimeoutExpired) as error:
            print(type(error).__name__)
            ok = False
        failed += not ok
        print(i, name, "通过" if ok else "失败")
    return int(bool(failed))


def cards(blocks, branch):
    yield 45, f"""知底，三人训练，以下为合成回放。A主讲，B算法，C演示。
稿件：我们用大语言模型预测设备剩余寿命，准确率提高了10%，能够降低企业维修成本。
record.md v1 原文：
{blocks[0]}
初题“谁输出剩余天数？”A：大模型。B：随机森林。C：只知道摘要由语言模型生成。
请先简短核查稿件，再问A拿掉语言模型会怎样。"""
    yield 70, f"A：{branch}。请根据我的回答继续追问。"
    aid = "B补位讲解后，" if branch == "不清楚" else ""
    yield 110, f"""{aid}A：随机森林输出剩余天数，语言模型读取结果写摘要。结束职责题，转指标题。
extra.md v1 原文：{blocks[1]}
同题初答：A说准确率提高20%，B说同测试集MAE相对下降20%，C明确跳过。
B已讲解，现在暂不补位。请用假设数据8天到6天复测A，等待回答。"""
    yield 165, "A：相同测试集上MAE相对下降25%，不能说准确率提升。结束并给出一页简报，保留初答与复测。"


def rehearse(blocks, branch):
    print("人工演练。只将卡片正文送入新会话，回复不匹配时停止。")
    input("按回车开始，Ctrl+C 中止。")
    start = time.monotonic()
    for limit, body in cards(blocks, branch):
        print(f"\n目标 {limit} 秒内完成\n\n{body}\n")
        input("收到客户端回复后按回车：")
        elapsed = time.monotonic() - start
        print(f"累计 {elapsed:.1f}s，距目标 {limit-elapsed:+.1f}s")
    input("口播修订句、未补证成本和未考察成员后按回车：")
    total = time.monotonic() - start
    print(f"共 {total:.1f}s，" + ("未超时" if total <= 180 else "超时") + "。内容需人工验收。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["check", "tools", "demo"], nargs="?", default="check")
    parser.add_argument("--answer", choices=["会", "不会", "不清楚"], default="会")
    args = parser.parse_args()
    blocks, rows = check()
    if args.mode == "tools":
        sys.exit(tools(rows))
    if args.mode == "demo":
        rehearse(blocks, args.answer)
