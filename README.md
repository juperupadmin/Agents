# Agents

一个最小化、无第三方依赖的 Agent 实现（Python 3）。

## 组成

- `agent.py` — `Agent`（思考 → 调用工具 → 观察结果 → 循环）与 `Tool` 定义
- `test_agent.py` — 单元测试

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
