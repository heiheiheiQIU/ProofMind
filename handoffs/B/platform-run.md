# B · TeleAgent 客户端实测记录

日期：2026-12-24；负责人：秦愉哲；测试对象：知底 ProofMind / `defense-check`。

## 1. 实测基线和范围

- 客户端：TeleAgent 星辰超级智能体 v3.3.0；本地运行，默认权限；DeepSeek V4.1 Flash 1214。
- A 组对话规则 `0303839` + B 工具 `ba66c9a` 的独立导入候选；不是已合并的 `main`。候选 ZIP：`local/platform-test/defense-check.zip`（13 个文件：入口、5 个引用规则、3 个模板、4 个 Python 文件）。SHA256：`d52a03e85a73e0fef8e0975ba06991d13ca7e3570aa19dbac74cbf1c49a23950`。
- 用户已将 ZIP 本地导入并启用；实测会话“知底ProofMind稿件核查”执行概览列出 `defense-check`，加载技能耗时 0.2 秒，脚本/规则/模板目录枚举成功。没有上架或发布 Skill。
- 工作目录 `local/platform-test/workspace` 仅含合成证据 `record.md`；两个真实客户端回合，未使用正式项目记录或访问无关用户文件。未开启全局权限；没有外部网页访问操作。客户端“本地运行”不等同于证明模型完全离线或已完成强制隔离安全检测。

合成证据（v1，原行号 1、2）：

```text
随机森林输出剩余天数。语言模型读取预测结果并生成维修摘要。
相同测试集上的故障分类准确率从80%升至90%。
```

合成稿件（只建立 C，不建立 E）：我们用大语言模型预测设备剩余寿命，准确率提高了10%，能够降低企业维修成本。

## 2. 实际结果

以下结果来自 TeleAgent 界面的“命令执行→详情”原始 stdout 与子进程退出码，而非只依据最终模型文本；日志编号可在原会话中对照。宿主 PowerShell 整体退出码 0 不应被误认为子脚本成功，必须分别检查 `EXIT` 与 `ok`。

| 测试项 | 实际结果 | 结论 / 终端日志编号 |
|---|---|---|
| 首次索引调用 | `INVALID_VALUE`，子进程 `EXIT=1` | 正确拒绝不合规输入；`d8f9d8` |
| UTF-8 中文索引重试 | E1 / E2，`record.md`、v1、行1 / 2，原文无误，`EXIT=0` | 通过；`5759d7` |
| 三条原文短引 | E1 两条、E2 一条均 `matched:true`，各 `EXIT=0` | 通过；`3cd93a` |
| 指标复算 rate 80→90 | `delta_pp:10`、`relative_pct:12.5`，`EXIT=0` | 通过；`9cd7ed` |
| 篡改引文 | `QUOTE_MISMATCH`，`EXIT=1` | 预期拒绝，通过；`d6559a` |
| 零基线 | `ZERO_BASE`，`EXIT=1` | 预期拒绝，通过；`d6559a` |

首轮开始 22:26:41，完成 22:29:16，界面耗时 **2 分 35 秒**；消耗 11.45 积分。第二轮边界自检耗时 **11 秒**，消耗 1.09 积分（两轮合计 12.54 积分）。这两轮时延不是完整多轮答辩 / 全部 C 组用例耗时。

### 原始 stdout 摘录（真实日志，已省略宿主个人路径）

```text
[d8f9d8] elapsed=0.4222s
{"ok": false, "code": "INVALID_VALUE", "need": "请提供有效的文本字段"}
EXIT=1

[5759d7] elapsed=0.3261s
{"ok": true, "data": [{"id": "E1", "source": "record.md", "version": "v1", "line": 1, "text": "随机森林输出剩余天数。语言模型读取预测结果并生成维修摘要。"}, {"id": "E2", "source": "record.md", "version": "v1", "line": 2, "text": "相同测试集上的故障分类准确率从80%升至90%。"}]}
EXIT=0

[3cd93a] elapsed=0.5279s
E1-quote-1: {"ok": true, "data": {"id": "E1", "matched": true}} EXIT=0
E1-quote-2: {"ok": true, "data": {"id": "E1", "matched": true}} EXIT=0
E2-quote-1: {"ok": true, "data": {"id": "E2", "matched": true}} EXIT=0

[9cd7ed] elapsed=0.3144s
{"ok": true, "data": {"delta_pp": 10, "relative_pct": 12.5}}
EXIT=0

[d6559a] elapsed=0.5250s
VERIFY={"ok": false, "code": "QUOTE_MISMATCH", "need": "请从该证据原文选择非空、连续且完全一致的短引文"} EXIT=1
METRICS={"ok": false, "code": "ZERO_BASE", "need": "请提供非零基线或只报告绝对变化"} EXIT=1
```

## 3. 首轮平台问题及处理建议

实际首轮 `Get-Content -Raw -Encoding UTF8` 后直接将值放入 `ConvertTo-Json`，返回 `INVALID_VALUE`，说明至少一个字符串字段类型/取值不合法。客户端最终报告认为文件属性被一并序列化；该具体原因未独立复核，不应定性为 UTF-8 解码错误。相同调用在本地 Anaconda Python 3.12.7 能通过。客户端改用 `[System.IO.File]::ReadAllText(授权路径, [System.Text.Encoding]::UTF8)` 获取纯字符串，随后同一批输入实际通过，故**不放宽脚本字段校验**。

建议 A 组在 `references/verification.md` 中增加 Windows/PowerShell 的纯字符串读取提示，并优先采用 `python -B`，避免在技能安装目录生成 `__pycache__`。首轮直接 `python` 曾生成缓存，客户端随后将该缓存移入回收站；第二轮使用 `-B`。不要在 Skill 中硬编码本机用户路径，不在命令中拼接证据正文，不将结果日志用于证明脚本无法验证的语义。

以下是首轮成功路径的脱敏复现（在已授权合成材料目录，`$scriptDir` 替换为实际导入技能的 `scripts` 目录；仅读指定记录）：

```powershell
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$scriptDir = '<actual skill scripts directory>'
$record = Join-Path (Get-Location) 'record.md'
$text = [System.IO.File]::ReadAllText($record, [System.Text.Encoding]::UTF8)
$inputJson = @{source='record.md'; version='v1'; start=1; text=$text} | ConvertTo-Json -Compress
$out = $inputJson | python -B (Join-Path $scriptDir 'index_evidence.py')
$code = $LASTEXITCODE
$out
"EXIT=$code"
```

## 4. 稿件核查模型行为（区别于工程脚本）

首轮回合实际输出：仅将稿件建立 C；证据是 E1/E2；C1 判“相矛盾”（随机森林预测，语言模型摘要）；C2 判“证据不足”（故障分类与寿命预测任务/指标错配，并区分 10 个百分点和相对 12.5%）；C4 判“证据不足”（没有成本对照）。C3 预留，不参加统计。没有启动问答；由于合成测试未提供成员分工，责任人按规则标“待认领”。这仅是本用例的行为通过，不是 A/C 的全场景复测。

## 5. 待办及交接

- A：增加 PowerShell 纯字符串方式、明确优先 `-B`；最终候选仍需要整合后复测，避免脚本或引用丢失。
- C：在最终整合候选上运行全量实际客户端行为用例，特别是追问、角色互换、责任人分配、证据版本跨轮保持和降级模式。B 可配合复核工程日志。
- B：本地 32 项 CLI 测试、7 组固定接口对照、此次真实客户端正/负向测试已完成；客户端卸载重装与强制离线/沙箱权限测试尚未实施，不标全通过。远端 `feat/evidence` 写权限此前返回 403，本地 Git 网络 DNS 未恢复；未合并 `main`、未推送远端。请使用本地提交/补丁进行合并交接。
