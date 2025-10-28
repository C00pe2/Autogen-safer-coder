from configuration.config import HITL_ENABLED
from autogen_agentchat.agents import UserProxyAgent


class SafeGuardAgent(UserProxyAgent):
    """高危操作阻塞等待人类审批"""

    def __init__(self):
        super().__init__(
            "SafeGuardAgent",
            input_func=self._human_approval,
        )

    def _human_approval(self, prompt: str) -> str:
        if not HITL_ENABLED:
            return "approved"
        print("\n[SafeGuard] >>>", prompt)
        resp = input("Approve? (y/n): ").strip().lower()
        if resp == "y":
            # 先返回 approved，落盘动作移到 on_messages 里
            return "APPROVED"
        return "rejected"