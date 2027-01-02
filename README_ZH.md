# ![Codex Housekeeper — 程序员被对话淹没，一只猫正把旧对话扫进归档箱](assets/housekeeper.png)

<p align="center"><a href="README.md">English</a> · <strong>简体中文</strong></p>

## 简介

Housekeeper 帮你整理 Codex 桌面端的侧边栏。**开启一次自动归档**，它就会每天检查各个可用主机上的已有对话和新对话。无需逐个添加，也不需要 API 密钥。你还可以按标题查找已归档的对话，或预览新标题。

## 安装

在终端里用 Codex CLI 运行以下命令。插件自带的脚本需要 Python 3.10 或更高版本，只依赖标准库。

```sh
codex plugin marketplace add kmiao03/codex-housekeeper
codex plugin add housekeeper@codex-housekeeper
```

## 快速上手

**先看看哪些对话会被归档。** 在 Codex 桌面端新建对话，选择 `$tidy-chats`，发送下面的请求。

> 预览清理结果，只告诉我数量和跳过的原因。不要归档、改名或创建定时任务。

下面是一组虚构对话的预览结果。

```text
检查了 12 条对话 · 5 条符合归档条件 · 跳过 7 条
3 条已置顶 · 2 条未读 · 2 条正在运行
未做任何更改。
```

预览会检查可用主机，可能需要查看最近的对话活动和 PR 状态。预览不会把内容发给 DeepSeek。[了解检查范围](docs/guide.md#preview-cleanup)

**想开启每日自动归档时**，再单独选择 `$tidy-chats` 并发送下面的请求。

> 开启自动归档。每天按当地时间上午 9 点检查我的所有 Codex 对话，沿用现有归档规则，不改标题。

请确认 Codex 已启用本地定时任务，并保留这段设置对话。仅安装插件不会启动任务。要停止自动归档，可以在 Codex 中暂停或删除该任务。只想清理一次？选择 `$tidy-chats`，告诉它「清理一次不活跃的对话」即可。

**找回已归档的对话**

1. 输入 `$search`，选择提示为 **Search titles of archived chats** 的 **Search**。
2. 还没有归档记录？直接发送这个技能就能看到用法提示。搜索时，在技能后输入标题关键词，顺序不限。例如，`初始化 解析器` 可以匹配 **解析器 — 初始化**。
3. 点击结果里的链接打开对话。如果打不开，可以去 **Settings → Archived chats**，按标题找到它。

安装前归档的对话也能搜到。搜索只匹配标题，不会取消归档，也不需要 DeepSeek 密钥。

选择 `$tidy-chats`，让它运行离线演示，无需密钥就能比较两种命名方式。比如 **Parser — Handle escaped quotes** 突出具体任务，**Parser · CSV · Quotes** 只列出关键词。

标题生成、定时检查和默认选项的设置方法见 [docs/guide.md](docs/guide.md)。

## 常见问题

**为什么 `/search` 没有提示？** 输入 `$`，在技能列表中选择 **Search**（注册名为 `housekeeper:search`）。插件不会改变 Ctrl+K 的搜索结果。如果找不到技能，请重启 Codex 并新建对话。

**哪些内容会发给 DeepSeek？** 使用 DeepSeek 预览或修改标题时，需要设置环境变量 `DEEPSEEK_API_KEY`，调用可能产生费用。默认会发送首条提问、最近最多五轮问答、当前标题、可选的项目关键词和命名模式。定时任务获授权后可以再次发送这些内容，无需逐次确认。默认脱敏会保留邮箱、路径和普通网址，也可能漏掉敏感信息。[隐私设置](docs/guide.md#data-and-cost)

**会覆盖我手动起的标题吗？** 自动归档不会改标题。开启自动命名前，Housekeeper 会请你确认这段对话的当前标题由系统自动生成。之后如果检测到你手动改了标题，插件会暂停管理这段对话。

**没有标题的对话能归档吗？** 可以。清理时，插件通过主机 ID 和对话 ID 确认归档对象。已登记管理的对话仍需核对标题，以保护手动修改。没有标题的对话无法通过 `$search` 按关键词找到。

**什么时候归档？** 默认在满足条件后的下一次检查时归档。没有关联拉取请求（PR）的对话需连续 7 天没有新消息。有关联 PR 的对话需确认合并已满 24 小时，且合并后没有继续工作。正在运行或绑定了定时任务的对话都会保留。默认也会保留置顶和未读对话。你可以让 `$tidy-chats` 只关闭未读保护，继续保留置顶对话。默认的 **balanced** 模式会跳过已知会影响托管工作树或子代理对话的任务。如果 Codex 未提供这两项信息，仍可继续归档。Codex 可能在保存快照后删除托管工作树，并一并归档子代理对话。设置 `{"archive":{"dependency_policy":"strict"}}` 可要求两项都确认安全，设为 `"off"` 则跳过这两项检查。[完整归档规则](docs/guide.md#configuration)

## 本地开发

在仓库根目录运行离线演示和测试。

```sh
python plugins/housekeeper/skills/tidy-chats/scripts/plan.py --demo
python -m unittest discover -s tests -v
```

想在独立的 Codex 配置中测试本地修改，可在仓库根目录用 `codex plugin marketplace add .` 替换第一条安装命令，第二条命令保持不变。

[执行流程](docs/guide.md#planner-and-verification) · 命名实验（[OWNER.md](experiments/naming/full-five/OWNER.md)）

## 参与贡献

[CONTRIBUTING.md](CONTRIBUTING.md) · [SECURITY.md](SECURITY.md)（私下报告安全问题）

[提交问题](https://github.com/kmiao03/codex-housekeeper/issues)时，请用虚构示例说明预期结果和实际结果。修改代码时，请补充或更新测试和文档，并在发起 PR 前运行全部测试。请勿在问题描述或提交记录中包含个人对话记录或密钥。

## 许可证

MIT · [LICENSE](LICENSE)
