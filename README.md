# Agents

一个最小化、无第三方依赖的 Agent 实现（Python 3）。

## 组成

- `agent.py` — `Agent`（思考 → 调用工具 → 观察结果 → 循环）与 `Tool` 定义
- `test_agent.py` — 单元测试
- `copilot_studio_client.py` — 通过 Direct Line 调用已发布的 Copilot Studio Agent
- `copilot-studio/` — Copilot Studio 版本的 Instructions、工具与主题定义
- `docs/copilot-studio-agent.md` — 在 Copilot Studio 中重建同一 Agent 的完整指南

## 使用方式

`Agent` 接收一个 `model` 可调用对象（输入消息列表，输出下一条助手消息）以及一组工具。
当模型返回 `TOOL: <工具名> {"参数": "值"}` 时，Agent 会执行对应工具并把结果作为观察值反馈给模型；
返回其他内容则视为最终答案。

```python
from agent import Agent, Tool

agent = Agent(
    model=my_model,  # Callable[[List[Message]], str]
    tools=[Tool(name="double", description="doubles n", func=lambda n: n * 2)],
    max_steps=10,
)
print(agent.run("double 4"))
```

运行内置示例：

```bash
python agent.py
```

## 测试

```bash
python -m unittest
```

## 在 Copilot Studio 中运行同一个 Agent

`docs/copilot-studio-agent.md` 说明如何把该 Agent 映射为 Microsoft Copilot Studio
托管 Agent（Instructions、生成式编排、工具、步数限制、发布与 ALM）。
发布 Direct Line 频道后，可以从 Python 调用它：

```python
import os
from copilot_studio_client import DirectLineClient

client = DirectLineClient(secret=os.environ["DIRECT_LINE_SECRET"])
print(client.ask("Echo 'hello' back to me."))
```

Direct Line 密钥须通过环境变量或 Key Vault 提供，不要提交到仓库。
