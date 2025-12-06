# Light Agent 文档索引

本目录包含 Light Agent 项目的所有设计和说明文档。

## 📚 文档目录

### 核心架构设计

- **[AGENT_ARCHITECTURE_DESIGN.md](AGENT_ARCHITECTURE_DESIGN.md)**
  - BaseAgent 双模式架构设计（ReAct + Workflow）
  - 统一可调用接口
  - Agent 组合与嵌套模式
  - 核心设计理念

- **[DESIGN.md](DESIGN.md)** / **[DESIGN_CN.md](DESIGN_CN.md)**
  - 项目整体设计文档
  - 系统架构概览
  - 核心概念说明
  - 中英文版本

### Agent 实现文档

- **[DEEP_RESEARCH_V3_DESIGN.md](DEEP_RESEARCH_V3_DESIGN.md)** ⭐ 最新
  - Deep Research V3 Agent 完整设计
  - Planning + ReAct 协调模式
  - 上下文管理机制
  - 信息传递流程
  - 工具定义与工作流程

- **[DEEP_RESEARCH_DESIGN.md](DEEP_RESEARCH_DESIGN.md)**
  - Deep Research Agent 早期设计
  - 多Agent协作模式
  - 引用管理系统

- **[NODE_WORKFLOW_DESIGN.md](NODE_WORKFLOW_DESIGN.md)**
  - Workflow 节点系统设计
  - 节点类型定义
  - 执行流程设计

### 实现总结

- **[IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md)**
  - BaseAgent 扩展实现总结
  - Deep Search V2 实现总结
  - Section Writer Agent 实现总结
  - 测试结果汇总

- **[PROJECT_SUMMARY.md](PROJECT_SUMMARY.md)**
  - 项目整体总结
  - 功能特性概览
  - 使用示例

## 📊 文档分类

### 按主题分类

**架构设计**
- AGENT_ARCHITECTURE_DESIGN.md
- DESIGN.md / DESIGN_CN.md

**Agent 设计**
- DEEP_RESEARCH_V3_DESIGN.md (最新)
- DEEP_RESEARCH_DESIGN.md
- NODE_WORKFLOW_DESIGN.md

**实现文档**
- IMPLEMENTATION_SUMMARY.md
- PROJECT_SUMMARY.md

### 按阅读顺序

**1. 初次了解项目**
   → README.md (项目根目录)
   → PROJECT_SUMMARY.md

**2. 理解核心架构**
   → AGENT_ARCHITECTURE_DESIGN.md
   → DESIGN_CN.md

**3. 深入 Agent 设计**
   → DEEP_RESEARCH_V3_DESIGN.md
   → IMPLEMENTATION_SUMMARY.md

## 🔗 相关目录

- **[../reports/](../reports/)** - 生成的研究报告
- **[../examples/](../examples/)** - 示例代码和测试脚本
- **[../light_agent/agents/](../light_agent/agents/)** - Agent 实现代码

## 📝 文档更新记录

| 文档 | 最后更新 | 说明 |
|------|---------|------|
| DEEP_RESEARCH_V3_DESIGN.md | 2025-11-13 | 新增 Deep Research V3 设计文档 |
| IMPLEMENTATION_SUMMARY.md | 2025-11-13 | 更新 Section Writer 实现 |
| AGENT_ARCHITECTURE_DESIGN.md | 2025-11-12 | 双模式架构设计 |
| DESIGN_CN.md | 2025-11-12 | 项目整体设计 |

## 🎯 快速导航

### 我想了解...

- **如何设计一个 Agent？**
  → [AGENT_ARCHITECTURE_DESIGN.md](AGENT_ARCHITECTURE_DESIGN.md)

- **ReAct 和 Workflow 模式有什么区别？**
  → [AGENT_ARCHITECTURE_DESIGN.md](AGENT_ARCHITECTURE_DESIGN.md) 第3节

- **Deep Research V3 是如何工作的？**
  → [DEEP_RESEARCH_V3_DESIGN.md](DEEP_RESEARCH_V3_DESIGN.md)

- **如何管理多Agent之间的上下文传递？**
  → [DEEP_RESEARCH_V3_DESIGN.md](DEEP_RESEARCH_V3_DESIGN.md) - 信息传递机制

- **已经实现了哪些功能？**
  → [IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md)

## 🛠️ 设计原则

贯穿所有文档的核心设计原则：

1. **简洁优雅** - 避免过度设计
2. **可组合性** - Agent/Tool/Workflow 灵活组合
3. **统一接口** - 一切皆可调用（`__call__`）
4. **代码与Prompt分离** - YAML配置管理prompt
5. **递归组合** - Workflow可包含Workflow，Agent可包含Agent
