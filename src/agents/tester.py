from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.messages import TextMessage
from tools.llm_calling import model_client 
from tools.tool import extract_code

class TesterAgent(AssistantAgent):
    def __init__(self):
        super().__init__(
            name="TesterAgent",
            model_client=model_client,
            system_message=(
                "你是资深测试工程师。你会收到一段 Python 代码\n"
                "请只输出一个代码块 ```python 包含完整 unittest 用例（可直接 pytest 执行）\n"
                "不要任何解释、不要输出原始代码、不要多余文本。"
            ),
        )
    
    # 在 UnitTestAgent 里重载 on_messages_stream，只取最近一条 CoderAgent 的代码
    async def on_messages_stream(self, messages, cancellation_token):
        for msg in reversed(messages):
            if isinstance(msg, TextMessage) and msg.source == "CoderAgent":
                code = extract_code(msg.content)[-1]  # 取最后一个代码块
                break
        # 把 code 作为 user 消息喂给自己，再走正常 LLM 流
        async for evt in super().on_messages_stream(
            [TextMessage(content=code, source="user")], cancellation_token
        ):
            yield evt