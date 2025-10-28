from autogen_agentchat.agents import AssistantAgent
from tools.llm_calling import model_client 


class CoderAgent(AssistantAgent):
    def __init__(self):
        super().__init__(
            "CoderAgent",
            model_client=model_client,
            system_message=(
                "你是资深 Python 程序员。根据用户需求输出 JSON："
                '{"code": "<完整代码>", "scratchpad": "<思考过程>"}'
            ),
        )