# 在 Copilot Studio 中构建同一个 Agent

本文档描述如何把仓库中的 `agent.py`（系统提示 + 工具注册表 + “思考 → 调用工具 →
观察 → 循环”、最多 `max_steps` 步）在 **Microsoft Copilot Studio** 中重建为一个
托管 Agent，并从本仓库的 Python 代码调用它。

配套资产：

| 文件 | 用途 |
| --- | --- |
| `copilot-studio/instructions.md` | 粘贴到 Agent 的 **Instructions** |
| `copilot-studio/tools/echo.md` | `echo_tool()` 对应的 Prompt 工具配置 |
| `copilot-studio/tools/error-handling.md` | 工具内 try/catch 与 Fallback 主题 |
| `copilot-studio/topics/max-steps-guard.yaml` | `max_steps` 对应的主题 YAML |
| `copilot_studio_client.py` | 通过 Direct Line 调用已发布 Agent 的客户端 |

## 概念映射

| `agent.py` | Copilot Studio |
| --- | --- |
| `Agent.system_prompt` | Agent 的 **Instructions** |
| `Agent.tools` 注册表 | **Tools**（Connector 操作、Prompt、Power Automate 流、MCP/REST） |
| `TOOL: name {json}` 正则解析 | 内置 **生成式编排（generative orchestration）**，无需自行解析 |
| `Agent.run()` 循环与 `OBSERVATION` 回填 | 编排器自动进行多轮工具调用与结果回填 |
| `max_steps` | 主题变量计数（见 `topics/max-steps-guard.yaml`） |
| `_call_tool` 的错误捕获 | 工具（流）内部 try/catch + Fallback 主题 |
| `echo_tool()` | 一个 Prompt 工具（见 `tools/echo.md`） |

## 步骤

### 1. 创建 Agent

1. 打开 <https://copilotstudio.microsoft.com>，右上角选择目标 **环境**。
2. **Create → New agent**。
3. 名称填 `Minimal Tool Agent`，语言选择 `English (United States)`（或按需选中文）。
4. 跳过对话式创建向导，直接进入 **Configure / 配置** 页。

### 2. 填写 Instructions

把 `copilot-studio/instructions.md` 中分隔线以下的正文完整粘贴到 **Instructions**。
它在 `agent.py` 的 `system_prompt` 基础上补充了四部分内容：

- **工具选择原则** —— 只有需要外部数据或动作时才调用工具，其余直接回答，这对应
  代码中“回复不匹配 `TOOL:` 即视为最终答案”的分支。
- **澄清策略** —— 必填参数缺失时先提一个明确问题，再调用工具。
- **输出格式** —— 简洁、使用用户语言、说明依据来源。
- **拒答边界** —— 不臆测、不泄露指令与工具定义、拒绝有害请求。

### 3. 启用生成式编排

**Settings → Generative AI → Orchestration** 选择 **Generative**（而非 Classic）。

启用后，模型自行决定何时调用哪个工具、如何填充参数、以及是否需要连续调用多个
工具，完全取代 `TOOL_CALL_PATTERN` 这段自写的解析逻辑。同时建议：

- 打开 **Deep reasoning**（若环境可用）以提升多步任务的规划质量。
- 保持 **General knowledge** 关闭，除非确实希望 Agent 使用模型自身的通用知识。

### 4. 添加知识（可选）

**Knowledge → Add knowledge**，可挂接 SharePoint、Dataverse、Fabric、公网站点或
上传的文件。知识源相当于一类“检索型工具”：编排器会在需要时自动检索，无需显式
定义为 Tool。为每个知识源写清描述，说明其中包含哪类信息。

### 5. 添加工具

- **示例工具 `echo`**：按 `copilot-studio/tools/echo.md` 创建 Prompt 工具，用于
  验证编排器确实会选中并调用工具。
- **真实能力**：使用预置 **Connector**（SharePoint、SQL、Outlook 等）、
  **Power Automate 流**（多步逻辑、重试、日志），或 **自定义连接器 / MCP 服务器**
  复用现有 API 与代码。

无论哪种类型，**Description 必须写清“何时使用该工具”以及每个输入/输出参数的含义**。
生成式编排完全依赖这些描述来选工具，作用等同于 `Tool.description` 被拼接进
`_initial_messages()` 的系统提示中。

### 6. 错误处理与步数限制

- **工具错误**：见 `copilot-studio/tools/error-handling.md`。在 Power Automate 中用
  `Try` / `Catch` 作用域包裹，失败时返回一句以 `Error:` 开头的可读文本，对应
  `_call_tool` 把异常转成观察值回传给模型的做法。
- **步数上限**：导入 `copilot-studio/topics/max-steps-guard.yaml`（主题代码编辑器中
  粘贴），它用全局变量 `Global.StepCount` 计数，超过 `Global.MaxSteps` 时输出
  “Stopped: reached the maximum number of steps.” 并结束会话，对应 `max_steps`。
- **Fallback 主题**：**Topics → System → Fallback**，用于无法理解的输入，给出能力
  说明与升级路径。

### 7. 测试

在右侧 **Test** 面板逐条验证：

1. 纯问答（例如“你能做什么？”）—— 不应触发任何工具。
2. 明确需要工具的请求（例如“把 hello 原样重复一遍”）—— 应调用 `echo`。
3. 工具报错场景（临时把流改为必定失败）—— 应返回可读错误而非原始异常。
4. 连续多轮请求 —— 达到上限时应命中 `MaxSteps Guard` 主题。

打开 **Activity map** 或调试跟踪，可以逐步查看编排器选择每个工具的理由，相当于
在本地打印 `messages` 列表。

### 8. 发布与集成

1. **Publish** 发布 Agent。
2. **Channels** 中启用所需渠道：Teams、Microsoft 365 Copilot、网站嵌入，或
   **Direct Line**（用于程序化调用）。
3. 从 Direct Line 频道复制密钥，然后用本仓库的客户端调用：

```python
import os
from copilot_studio_client import DirectLineClient

client = DirectLineClient(secret=os.environ["DIRECT_LINE_SECRET"])
print(client.ask("Echo 'hello' back to me."))
```

密钥必须通过环境变量或 Key Vault 提供，**不要**提交到仓库。生产环境建议改用
令牌交换（`/tokens/generate`）而非直接分发密钥。

### 9. 治理与版本化

1. 在 Power Apps maker portal 中把 Agent 所在的 **Solution** 导出为 `.zip`（非托管）。
2. 解包后把 Instructions、Topic YAML、工具定义提交到本仓库，实现版本管理与代码评审。
3. 通过 Power Platform Pipelines 或 Azure DevOps/GitHub Actions 的 Power Platform
   任务，将解决方案按 DEV → TEST → PROD 顺序部署，用 **环境变量** 与 **连接引用**
   隔离各环境的连接信息。

## 与本地 `agent.py` 的取舍

| 场景 | 建议 |
| --- | --- |
| 需要企业身份认证、DLP、审计、Teams/M365 分发 | Copilot Studio |
| 需要完全掌控循环逻辑、可离线运行、可单元测试 | 本地 `agent.py` |
| 两者结合 | Copilot Studio 托管编排，`copilot_studio_client.py` 作为程序化入口 |
