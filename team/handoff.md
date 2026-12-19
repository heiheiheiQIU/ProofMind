# 三人接力、Git 与发布手册

## 第一次接手

仓库为私有。丘靖伟在 GitHub 仓库 Settings → Collaborators 邀请确认过账号的两位队友，队友接受后使用自己的 GitHub 登录，不共享密码或令牌。尚未授权时可通过队内渠道传递经检查的源码快照，回交单独文件和交接单，A 在独立分支复核。每人只在自己的副本内操作。已有本地仓库的 A 跳过克隆。

~~~powershell
git clone https://github.com/heiheiheiQIU/ProofMind.git
Set-Location ProofMind
git remote -v
git status --short --branch
git switch main
git pull --ff-only origin main
git switch -c feat/dialogue
~~~

最后一行仅为 A 示例。B 用 feat/evidence，C 用 feat/validation。已有分支时用 git switch 分支名，不重复创建。每轮开始先确认没有未保存变更，已有工作先单独保存。执行 git fetch origin 后在个人分支 git merge origin/main。冲突时保留双方修改，由路径负责人处理，禁止强推或重置他人工作。

## 文件所有权

路径以仓库根为准。目录为计划，按需创建。

| 人 | 唯一可改范围 |
|---|---|
| A | defense-check/SKILL.md、其下 references/、templates/、team/contract.md、handoffs/A/、根目录协调文档 |
| B | defense-check/scripts/、defense-check/tests/test_tools.py、handoffs/B/ |
| C | defense-check/examples/、defense-check/tests/ 中除 test_tools.py 外的文件、defense-check/README.md、handoffs/C/ |

工具运行说明由 B 写进 handoffs/B/，C 整合进安装说明。根 README 是协作入口，Skill 内 README 是评委说明。内部盲测、原始个人材料、凭据、聊天记录、机器路径、未脱敏日志放在版本控制之外。private/、local/、dist/ 已忽略，忽略规则不能代替人工检查。

## 实际交接顺序

1. A 先在 handoffs/A/ 放问题分支与规则版本，通知 B、C 采用 contract v2。B 同时验证平台，C 独立制作输入。异议交给 A 决定，不能各改字段。
2. B 交固定 JSON 与平台能力记录给 A，C 交纯输入给 A/B，答案另放。A 用固定数据验证分支，明确标模拟。B 替换为真实工具后重跑，不把模拟结果计入实测。
3. A 合入 B 工具和 C 公开案例，给 C 一个集成提交号和启动步骤。C 从该提交新开会话盲测，按用例回传原始失败、预期与环境。定位、计算归 B，判断、泄题、换人归 A，案例歧义归 C。
4. A 合并修复，C 用同一失败输入复测并加邻近变体。C 从冻结提交制作候选包，B 在空目录依说明安装，A 审核报告。复装后任何改包都要重验受影响路径。

## 每天怎样提交

每人每天在10小时个人总额内异步同步一次。下面是 A 的示例，只暂存本次实际存在的文件。其他人按归属替换路径和分支。

~~~powershell
git status --short
git add -- defense-check/SKILL.md handoffs/A/1220.md
git diff --cached --check
git diff --cached
git commit -m "A 完成两条追问分支并记录待验证项"
git push -u origin feat/dialogue
git rev-parse --short HEAD
~~~

在 GitHub 选择 Compare & pull request，目标 main。描述贴下方交接单，发送给接收人。A 的改动由 C 验收，B 的由 A 验收，C 的由 B 复装验收。接收人按提交号复核，在 PR 写通过或退回及理由。A 统一合并，建议使用 merge commit 保留历史。每阶段小批量合并，后续分支先同步 main。没有远端权限时 A 可在本地按相同验收单合入，不把口头“做完了”当通过。

### 可复制的交接单

~~~text
日期 / 负责人 → 接收人 / 本日与累计人时
分支 / PR / 被测提交号 / 接口版本
交付文件与用途
环境、入口、完整输入、复现步骤
预期结果 / 实际结果 / 记录位置
验证性质（模拟、人工核对、客户端实测、未测）
未解决问题 / 影响范围 / 需要谁在何时处理
明日任务与预计工时
接收人复核结果 / 日期 / 退回原因
~~~

发给队友时附 git rev-parse 的结果，不要求文件包含自身提交号。出现阻断立即发群内，标明是否阻止加载、产生错误结论或影响隐私。一般排版问题冻结后不挤占核心修复时间。

## 交给评委前

- 确认官方格式、目录层级、文件名、邮件标题、大小、是否需要视频和具体截止时刻。候选包按白名单从冻结版本提取 Skill 入口、被引用规则及模板、可运行工具、安装说明、获准样例和测试结果。不能直接压缩整个私有仓库。
- 若允许保留 defense-check 顶层目录，可在根目录执行以下命令。先确认该目录所有已跟踪文件都能公开，且当前 HEAD 正是验收提交。未确认前不要运行。

~~~powershell
git status --short
git rev-parse HEAD
git ls-tree -r --name-only HEAD -- defense-check
New-Item -ItemType Directory -Force dist
git archive --format=zip --output=dist/ProofMind.zip HEAD defense-check
Get-FileHash dist/ProofMind.zip -Algorithm SHA256
~~~

- B 解压到无现成依赖的目录，验证加载、第一问、补证、异常、卸载。记录客户端版本、提交号、包哈希、复装结果。C 检查隐藏配置、真实个人信息、第三方许可、内部分工、测试答案泄漏和无效链接。
- A 复核资格与收件地址，团队指定一人手动发送，保存发送记录和最终版本。GitHub 推送不等于比赛投稿。未经授权 AI 不发邮件、不邀请外部账号、不公开仓库。

## v2 合并前必查

首次交付附接口 v2 版本号。A 交会与不会两条路径和双维报告空表，B 交项目数据与假设计算两组样例，C 交独立初答、公开接力两种输入。23日三人一起复核初答未被覆盖、B 暂不补位、C 未测、8→6 未写入 E3。24日 C 按 [验收清单](../tests.md) 交失败和通过记录，A 标记冻结提交，25日 B 复装同一版本。每人记录已用及剩余时间，同时参加的三人演练10分钟计全队0.5人时。
