# Light Agent / OpenAlex Agent 最小化生态适配方案

## 目标

在不重写 `BaseAgent` 主执行框架的前提下，为 `light_agent` 和 `openalex_agent` 增加一层更稳定的“工具导出契约”，让现有工具更容易接入：

- OpenAI / Codex function calling
- CLI
- Skill wrapper（如 `SKILL.md`）
- 后续 Pi-agent / 其他 adapter

本方案强调最小改造，不先改复杂 agent workflow，不先重写 research agent。

## 现状问题

当前 `light_agent` 的 `AsyncTool` 已经能用于 OpenAI 风格 tool calling，但还存在几个问题：

1. `to_dict()` 语义过于泛，不适合作为长期的 adapter/export 接口名。
2. `ToolResult` 只有 `output` 和 `error`，只适合内部 agent 消费，不适合 CLI / skill / adapter 消费结构化结果。
3. `openalex_agent` 中不少工具把：
   - 业务执行
   - 结构化数据
   - 人类可读文本输出
   混在一个方法里，导致外部生态复用困难。

## 最小改造原则

1. 不优先改 `BaseAgent` 主循环。
2. 不优先改 `openalex_agent` 全量工具。
3. 先把“工具契约”补齐。
4. 先试点一两个重要工具，例如：
   - `fetch_works`
   - `search_authors_by_name`

## 第一步：扩展 ToolResult

将 `ToolResult` 从单一输出扩展为同时支持：

- `output`: 兼容现有 agent
- `structured_output`: 给 CLI / skill / adapter 的结构化数据
- `display_text`: 给终端或 agent 展示的人类可读文本
- `artifacts`: 文件路径、缓存路径、图表路径等
- `metadata`: 数据源、耗时、cache hit 等

这样现有 agent 可以继续依赖 `output`，外部生态可以开始消费结构化结果。

## 第二步：扩展 AsyncTool 导出接口

在 `AsyncTool` 上新增明确的导出方法：

- `to_openai_format()`
- `to_cli_spec()`
- `to_skill_spec()`
- `to_manifest()`

并保留 `to_dict()` 作为 `to_openai_format()` 的兼容别名。

这一步的目的是把工具从“只供框架内部使用”升级为“具备标准导出能力的能力单元”。

## 第三步：试点改造 openalex_agent 工具

在 `openalex_agent` 中，不立刻全量改造，只先试点核心检索工具。

以 `fetch_works()` 为例，建议拆成两层：

1. 内部结构化能力：
   - `_fetch_works_structured(...) -> dict`
2. 保持现有对 agent 友好的文本接口：
   - `fetch_works(...) -> str`

然后 tool wrapper 在 `forward()` 中返回：

- `output`: 旧系统兼容文本
- `structured_output`: works、total、papers_file、source、timing 等
- `artifacts`: papers_file
- `metadata`: execution_time、data_source

## 第四步：skill 包装

最终目标应当支持 `SKILL.md` 风格的包装，但它应位于最外层，不应该成为底层 base 类的一部分。

推荐结构：

- 工具本体负责能力与结构化输出
- CLI adapter 负责命令行入口
- skill wrapper 负责把 CLI 或 tool 组织成外部生态可用的包装物

## 推荐迁移顺序

1. 改 `ToolResult`
2. 改 `AsyncTool`
3. 试点改 `fetch_works`
4. 试点改作者检索工具
5. 为试点工具提供最小 skill wrapper

## 暂不建议做的事

- 不先重写 `BaseAgent`
- 不先引入新的复杂 adapter 框架
- 不先把 skill 逻辑硬编码进 base 类
- 不先全量迁移所有 openalex 工具

## 判断成功的标准

如果以下条件成立，就说明这轮最小改造成功：

1. 原有 agent 路径仍可正常运行
2. 单个 tool 可以独立导出为 OpenAI function schema
3. 单个 tool 可以提供 CLI/skill 所需的基本 manifest
4. `fetch_works` 这类工具能同时返回：
   - 人类可读文本
   - 结构化结果
   - artifact 元信息
