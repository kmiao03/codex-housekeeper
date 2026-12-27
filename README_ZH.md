# ![Housekeeper](assets/housekeeper.svg)

<p align="center"><a href="README.md">English</a> · <strong>简体中文</strong></p>

## 简介

Housekeeper 是一款 Codex 桌面端插件，支持按标题查找已归档的对话、预览新标题，以及在拉取请求（PR）合并后自动归档对应的对话。

**安装插件不会改动已有对话，也不会自动创建定时任务。**

## 安装

在终端里用 Codex CLI 运行以下命令。插件自带的脚本需要 Python 3.10 或更高版本，只依赖标准库。

```sh
codex plugin marketplace add kmiao03/codex-housekeeper
codex plugin add housekeeper@codex-housekeeper
```

## 快速上手

1. 在 Codex 桌面端新建对话，输入 `$search`，选择提示为 **Search titles of archived chats** 的 **Search**。
2. 还没有归档记录？直接发送这个技能就能看到用法提示。搜索时，在技能后输入标题关键词，顺序不限。例如，`初始化 解析器` 可以匹配 **解析器 — 初始化**。
3. 点击结果里的链接打开对话。如果打不开，可以去 **Settings → Archived chats**，按标题找到它。

安装前归档的对话也能搜到。搜索只匹配标题，不会取消归档，也不需要 DeepSeek 密钥。

选择 `$tidy-chats`，让它运行离线演示，无需密钥就能比较两种命名方式。比如 **Parser — Handle escaped quotes** 突出具体任务，**Parser · CSV · Quotes** 只列出关键词。

[设置标题生成、定时检查和默认选项（英文）](docs/guide.md)

## 常见问题

**为什么 `/search` 没有提示？** 输入 `$`，在技能列表中选择 **Search**（注册名为 `housekeeper:search`）。插件不会改变 Ctrl+K 的搜索结果。如果找不到技能，请重启 Codex 并新建对话。

**哪些内容会发给 DeepSeek？** 使用 DeepSeek 预览或修改标题时，需要设置环境变量 `DEEPSEEK_API_KEY`，调用可能产生费用。默认会发送首条提问、最近最多五轮问答、当前标题、可选的项目关键词和命名模式。定时任务获授权后可以再次发送这些内容，无需逐次确认。默认脱敏会保留邮箱、路径和普通网址，也可能漏掉敏感信息。[隐私设置（英文）](docs/guide.md#data-and-cost)

**会覆盖我手动起的标题吗？** 开始管理对话前，Housekeeper 会请你确认当前标题由系统自动生成。之后如果检测到你手动改了标题，插件会暂停管理这段对话。

**什么时候归档？** 插件只会按你的要求或已授权的定时任务执行归档。默认在 PR 合并满 24 小时后检查是否可以归档。没有关联 PR 的对话需连续 7 天没有新消息。PR 未合并、有未读回复或无法确认归档是否安全时，插件会跳过这次归档。

## 本地开发

在仓库根目录运行离线演示和测试。

```sh
python plugins/housekeeper/skills/tidy-chats/scripts/plan.py --demo
python -m unittest discover -s tests -v
```

想在独立的 Codex 配置中测试本地修改，可在仓库根目录用 `codex plugin marketplace add .` 替换第一条安装命令，第二条命令保持不变。

[执行流程（英文）](docs/guide.md#planner-and-verification) · [命名实验（英文）](experiments/naming/full-five/OWNER.md)

## 参与贡献

[提交问题](https://github.com/kmiao03/codex-housekeeper/issues)时，请用虚构示例说明预期结果和实际结果。提交修复时，请补充回归测试，并在发起 PR 前运行全部测试。请勿在问题描述或提交记录中包含个人对话记录或密钥。

## 许可证

Housekeeper 采用 [MIT 许可证](LICENSE)。
