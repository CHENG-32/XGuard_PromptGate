# XGuard PromptGate

面向 Prompt 发布前和运行时治理的演示项目。

## 主题

- 对 System Prompt、工作流 Prompt、知识拼接 Prompt、第三方模板 Prompt 做风险检测
- 在发布前与运行时执行动态规则注入
- 对中风险 Prompt 进行灰度拦截
- 记录审计追踪，辅助策略热更新

## 文件

- `app.py`: Prompt 治理工作台
- `config.py`: 配置
- `schemas.py`: Prompt 审查数据结构
- `profiles.py`: 治理档位
- `model.py`: API-only 模型调用
- `prompt_gate.py`: PromptGate 主链路
- `runtime.py`: 运行时入口
- `examples/*.json`: 样例

## 运行

```bash
pip install -r requirements.txt
python app.py
```
