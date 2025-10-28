# AutoGen Safe Coder 🔐

多智能体安全代码流水线：需求代码生成 → 单测生成 → 静态扫描 → 模糊测试 → 人类审批  
基于 AutoGen-Core 0.4


# Quick Start
```bash
git clone https://github.com/C00pe2/Autogen-safer-coder.git
cd autogen-safe-coder
```

## Add your OPENAI_API_KEY
```python
# In tools/llm_calling.py
from autogen_ext.models.openai import OpenAIChatCompletionClient

model_client = OpenAIChatCompletionClient(
    model="glm-4-flash",                         
    api_key="YOUR_API_KEY",
    base_url="https://open.bigmodel.cn/api/paas/v4/",
    model_info={
        "vision": True,
        "function_calling": True,
        "json_output": True,
        "structured_output": True,
        "family": "chatglm",
    }
)
```
## Run code
```python
python src/main.py
```