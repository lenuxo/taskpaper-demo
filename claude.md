# TaskPaper AI 处理工具 - 开发指南

## 项目概述

一个结合AI能力的TaskPaper任务处理工具，用户通过自然语言指令（文字或语音）来管理和操作TaskPaper格式的任务列表。

## 核心架构

### 模块划分

- `src/prompt.py` - Prompt模板管理（system.txt + user.txt）
- `src/llm_client.py` - Kimi API客户端封装
- `src/asr_client.py` - 智谱ASR API客户端封装（语音转文字）
- `src/ui.py` - Gradio UI控制器
- `main.py` - 应用入口

### 关键设计

- **双Prompt结构**: system.txt（角色规则）+ user.txt（数据+指令模板）
- **上下文注入**: user.txt模板包含 `{context}`、`{existing_taskpaper}`、`{user_instruction}` 三个占位符
- **统一处理流**: 语音输入自动ASR转换后走同一套LLM处理流程
- **结果确认机制**: 所有AI处理结果需用户确认后才生效

## 技术栈

- **Python 3.12+**
- **UV** - 包管理
- **Gradio 6.2+** - Web UI框架
- **OpenAI SDK** - Kimi API调用（自定义base_url）
- **Requests** - 智谱ASR API调用
- **Pytest** - 测试框架

## 开发要求

### 代码质量

- 功能解耦：单一职责，模块化设计
- 代码易读：清晰的变量命名，完整的注释
- 避免过度设计：不要为未来可能不需要的功能添加复杂性
- 优先使用内置库和标准库

### 开发流程

1. 先理清思路，再动手编码
2. 不确定的功能用法，先用context7工具查文档
3. 代码修改后运行测试确保不破坏现有功能
4. 敏感信息必须使用环境变量存储

### 安全规范 ⚠️

- **API Keys** 绝不能硬编码在代码中
- 使用 `.env` 文件存储敏感信息
- `.env` 必须在 `.gitignore` 中
- SSL证书文件 (*.pem) 不能提交到版本库

## 项目配置

### 环境变量

- `KIMI_API_KEY` - Kimi API密钥（必需）
- `ZAI_API_KEY` - 智谱ASR API密钥（语音功能，可选）

### SSL配置

- 应用默认使用HTTPS模式
- 证书文件：`localhost+2.pem` 和 `localhost+2-key.pem`
- 已在 `.gitignore` 中排除

## 开发规范

### 提交代码前检查清单

- [ ] 所有测试通过 (`uv run pytest`)
- [ ] 无敏感信息硬编码
- [ ] 代码注释完整
- [ ] 功能已实际测试验证

### 文档更新

- 新功能需更新 README.md
- 重大架构变更需更新 docs/***.md
- 新增环境变量需更新 .env.example

## 其他

- 查询第三方库文档使用 **context7** 工具
- 项目问题反馈：在对话中直接描述问题和期望
