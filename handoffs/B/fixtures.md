# B → A/C · 接口 v2 固定输出（合成、设计样例，非实测）

以下请求/响应严格按 `team/contract.md` §2。每个 JSON 对象单独通过标准输入传给相应脚本。调用方负责材料角色、可比条件、原记录检索和练习/项目状态。稿件只编 C 号，不送索引；追加 E3 前先保留 E1/E2。

## 1. 索引 E1/E2，再追加 E3

`scripts/index_evidence.py`，初始记录：

```json
{"source":"record.md","version":"v1","start":1,"text":"随机森林输出剩余天数。语言模型读取预测结果并生成维修摘要。\n相同测试集上的故障分类准确率从80%升至90%。"}
```

```json
{"ok":true,"data":[{"id":"E1","source":"record.md","version":"v1","line":1,"text":"随机森林输出剩余天数。语言模型读取预测结果并生成维修摘要。"},{"id":"E2","source":"record.md","version":"v1","line":2,"text":"相同测试集上的故障分类准确率从80%升至90%。"}]}
```

仅在用户提供追加证据后：

```json
{"source":"extra.md","version":"v1","start":3,"text":"在相同寿命回归测试集上，平均绝对误差由5天降至4天。"}
```

```json
{"ok":true,"data":[{"id":"E3","source":"extra.md","version":"v1","line":1,"text":"在相同寿命回归测试集上，平均绝对误差由5天降至4天。"}]}
```

同名文件新版本的相同内容仍另编号；空行不建证据但占行号；`start` 永远由调用方按历史最大 E 号计算，不重用已撤回编号。

## 2. 引用校验

调用方先用 E1 从已建索引取得真记录，确认 source/version/line，再调用 `scripts/verify_quote.py`：

```json
{"evidence":{"id":"E1","source":"record.md","version":"v1","line":1,"text":"随机森林输出剩余天数。语言模型读取预测结果并生成维修摘要。"},"quote":"随机森林输出剩余天数。"}
```

```json
{"ok":true,"data":{"id":"E1","matched":true}}
```

若引用不匹配，返回 `ok:false, code:QUOTE_MISMATCH` 与修正提示；不得据此断言主张为假。校验接口本身只知道传入的一条记录，无法独立证明它来自索引；禁止把模型编造的原文或别的 E/版本当作原记录。

## 3. 复算

`scripts/calculate_metrics.py`：

| 请求 | 设计响应 |
|---|---|
| `{"kind":"rate","before":80,"after":90,"unit":"%"}` | `{"ok":true,"data":{"delta_pp":10,"relative_pct":12.5}}` |
| `{"kind":"error","before":5,"after":4,"unit":"天"}` | `{"ok":true,"data":{"delta":-1,"relative_pct":-20}}` |
| `{"kind":"error","before":8,"after":6,"unit":"天"}` | `{"ok":true,"data":{"delta":-2,"relative_pct":-25}}` |
| `{"kind":"rate","before":0,"after":90,"unit":"%"}` | `{"ok":false,"code":"ZERO_BASE","need":"请提供非零基线或只报告绝对变化"}` |

E2 的数值属于故障分类，不得支持寿命回归或维修成本。E3 的 -20% 是 MAE 相对变化，不是准确率。8→6 是**假设练习**；工具只返回数值，不会创建证据。调用方标记 hypothetical，不得改写 E3 或将 25% 用于项目结论。
