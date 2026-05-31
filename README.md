# 全栈智能运维 Agent Prompt Pack

这个目录包含首版生产级 DevOps Agent 的 prompt、事件协议、样例事件流和测试用例。

## 文件说明

- [docs/prompts/devops-agent.system.md](docs/prompts/devops-agent.system.md): 可直接作为系统 prompt 使用。
- [schemas/devops-agent-event.schema.json](schemas/devops-agent-event.schema.json): Agent 每轮输出的 JSON Schema。
- [examples/nginx-502.agent-events.jsonl](examples/nginx-502.agent-events.jsonl): Nginx 502 场景的 Agent 输出样例。
- [tests/agent-prompt-test-cases.md](tests/agent-prompt-test-cases.md): 首版验收场景和协议测试点。
- [tests/validate_examples.py](tests/validate_examples.py): 无第三方依赖的样例事件校验脚本。

## 接入约定

1. 后端把 `docs/prompts/devops-agent.system.md` 注入为系统 prompt。
2. Agent 每轮只能输出一个 JSON 对象，不能输出 Markdown 代码块或额外说明。
3. 工具执行结果由系统作为 Observation 注入，Agent 不能自行伪造 Observation。
4. `action` 事件必须先通过后端校验，再调用真实工具。
5. `approval_request` 事件必须等待用户或策略系统批准后，才能继续执行对应动作。

## 本地校验

```powershell
python tests\validate_examples.py
```

