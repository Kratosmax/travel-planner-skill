# 旅行规划 Skill · travel-planner

**把这个仓库的链接发给能访问网络和本地文件的 AI，就可以让它帮你安装。** 不用准备旅行资料，也不用先填写问卷。

> https://github.com/Kratosmax/travel-planner-skill

如果 AI 只打开了网页，再发一句：**请把这个仓库里的 travel-planner 安装到我当前客户端的用户级技能目录，验证后带我开始规划。**

## 给 AI：收到仓库链接后怎么做

1. 先确定用户意图。链接单独发来且没有其他任务时，简短介绍用途并询问是否安装；已经明确要求安装就直接处理。查看、检查更新和安装是不同操作。先识别当前客户端支持的目录，不能确定时只问这一个问题。
2. 从上述仓库的 `main` 取一份新副本到独立临时目录。优先使用客户端已有工具，或在空目录中执行 `git clone --depth 1 --branch main https://github.com/Kratosmax/travel-planner-skill.git`。核对来源、提交号和[版本清单](skills/travel-planner/manifest.json)，不要用朋友转发的旧副本判断最新版本。
3. 只安装 `skills/travel-planner/`，不把仓库、测试和脚本装到技能目录。检查[安装器](install.py)后按下文运行；不执行未经检查的下载脚本。若客户端只能读取网页和写文件，可直接读取同一提交的四个文件，用本地工具核对 SHA-256 后复制。已有同名目录时先检查，无法确认归属或有本地改动就停下，不覆盖。
4. 回读入口、两份参考和版本清单，核对内容与来源一致。若客户端支持加载技能，再验证 `travel-planner` 能被识别；否则提示刷新或新开会话。告诉用户安装位置、版本及验证结果，然后问：**你准备从哪里出发，想去哪里，能玩几天？** 已知的不要重复问。

## 安装和主动更新

| 客户端 | 用户级目录 | 参数 |
| --- | --- | --- |
| DeepSeek Harness 或支持共享 Agent Skills 的客户端 | `~/.agents/skills/travel-planner/` | 默认 |
| Claude Code | `~/.claude/skills/travel-planner/` | `--client claude` |

在本次下载的仓库根目录运行以下命令。脚本只读本地副本，不自行联网；检查或升级前先重新获取 `main`。使用 Python 3.9+ 标准库，部分系统需将 `python` 换成 `python3`。使用技能本身不需要 Python。

| 想做什么 | 发给 AI 的话 | 对应命令 |
| --- | --- | --- |
| 首次安装 | 安装这个仓库的旅行规划 Skill | `python -B install.py install` |
| 只看有无新版 | 检查 travel-planner 有没有更新，先别安装 | `python -B install.py check` |
| 主动升级 | 把 travel-planner 更新到最新版 | `python -B install.py update` |

- `check` 不写文件。`missing` 表示未安装，`current` 表示一致，`available` 表示有新版。升级前说明版本变化，用户已明确要求更新时不再重复询问。没有后台任务，不会在规划旅行时自动升级。
- `update` 识别初版原始文件和带版本清单的安装。遇到同名冲突、局部修改、多余文件、清单不符、同版本不同内容或降级时停止。升级保留旧版，输出 `Backup:` 路径；写后校验失败时尝试恢复。校验和用于检测文件变化，不是发布者签名。
- 回退时先把当前目录移到技能目录外，再将对应备份的 `previous` 移回原安装路径，重新加载并核对。卸载只需将该技能目录移出客户端搜索范围。不要动其他技能或旅行资料。
- 没有终端也可以从 GitHub **Code → Download ZIP** 解压，按上表复制整个技能目录。没有本地写权限的聊天 AI 无法替你安装，可请它按[技能入口](skills/travel-planner/SKILL.md)在当前对话中规划。

## 第一次使用

> 用 travel-planner 帮我规划四天自助游。我有一张回程票，想住得离主要景点近，不想早起。先问影响安排的问题。

也可以直接接手已有行程：

> 哪几项必须提前办？给我一份按日期的清单和一份不重复的现场便签。

## 会交付什么

1. 需求简报：明确已锁票务和必须保留的偏好，不把假设当事实。
2. 路线与比价：住哪一片、为什么，去远郊按你们的人数比较整组往返总价和门到门体验。
3. 当天执行：几点、从哪个站、怎么走、在哪暖休、什么情况下换方案。
4. 出发前安排：按日期办理预约和购票，已完成项不重复列入；把信息留给便签。
5. 行中和行后：票变了就联动改受影响的日程；结束后区分实测、估算和下次可复用规则。

## 能力边界

- 纯对话也能运行。联网查价和行程应用同步取决于宿主工具、授权和实时证据；不会自动买票、退票、付款或公开行程。
- 仓库不含私人行程、订单或凭据。例子均为虚构数据，不是当前报价或票务承诺。

## 维护与验证

- 技能为 Markdown，不需要编译。版本以[清单](skills/travel-planner/manifest.json)为准。修改技能文件时递增版本并按原始字节更新三个 SHA-256 值，保留旧版兼容性。变更安装文件集合时同步调整安装器和测试。
- 运行 `python -B tests/check.py` 和 `python -B -m unittest discover -s tests -v`。再检查干净目录安装、旧版升级、重复检查和修改保护。不要把备份、个人数据、凭据或生成包提交到仓库。提交、推送与公开按维护者授权执行。
- [技能入口](skills/travel-planner/SKILL.md) · [决策手册](skills/travel-planner/references/decisions.md) · [交付模板](skills/travel-planner/references/templates.md) · [验收演练](tests/scenarios.md)
