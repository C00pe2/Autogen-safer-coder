import tempfile
from pathlib import Path
from datetime import datetime
from typing import Sequence, AsyncGenerator, List
from autogen_agentchat.agents import BaseChatAgent
from autogen_agentchat.messages import TextMessage, BaseChatMessage, BaseAgentEvent
from autogen_agentchat.base import Response
from autogen_core import CancellationToken
from tools.tool import extract_code
from configuration.config import RESULT_DIR


class SaverAgent(BaseChatAgent):
    """仅当收到 APPROVED 时，把最近 CoderAgent 的代码落盘并输出 CODE SAVED"""

    def __init__(self):
        super().__init__("SaverAgent", "代码保存器")

    @property
    def produced_message_types(self):
        return (TextMessage,)

    async def on_messages(self, messages: Sequence[BaseChatMessage], cancellation_token: CancellationToken) -> Response:
        response: Response | None = None
        async for msg in self.on_messages_stream(messages, cancellation_token):
            if isinstance(msg, Response):
                response = msg
        assert response is not None
        return response

    async def on_messages_stream(
        self, messages: Sequence[BaseChatMessage], cancellation_token: CancellationToken
    ) -> AsyncGenerator[BaseAgentEvent | BaseChatMessage | Response, None]:
        inner: List[BaseAgentEvent | BaseChatMessage] = []
        
        # 只有 SafeGuardAgent 的 APPROVED 才继续
        last = messages[-1]
        if (not isinstance(last, TextMessage) or
            last.source != "SafeGuardAgent" or
            last.content.strip() != "APPROVED"):
            yield Response(chat_message=TextMessage(content="", source=self.name), inner_messages=inner)
            return

        save_dir = Path(RESULT_DIR) if RESULT_DIR else Path(tempfile.gettempdir())
        save_dir.mkdir(parents=True, exist_ok=True)

        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        main_file = save_dir / f"approved_{ts}.py"
        test_file = save_dir / f"test_approved_{ts}.py"

        # 写需求代码
        main_code = ""
        for msg in reversed(messages[:-1]):
            if isinstance(msg, TextMessage) and msg.source == "CoderAgent":
                blocks = extract_code(msg.content)
                if blocks:
                    main_code = blocks[-1]
                    break
        if main_code:
            with open(main_file, "w", encoding="utf-8") as f:
                f.write(main_code)

        # 写 unittest
        test_code = ""
        for msg in reversed(messages[:-1]):
            if isinstance(msg, TextMessage) and msg.source == "TesterAgent":
                blocks = extract_code(msg.content)
                if blocks:
                    test_code = blocks[-1]
                    break
        if test_code:
            with open(test_file, "w", encoding="utf-8") as f:
                f.write(blocks[-1])
        
        # 统一回包
        saved_msg = TextMessage(content="CODE SAVED", source=self.name)
        inner.append(saved_msg)
        yield Response(chat_message=saved_msg, inner_messages=inner)
    
    async def on_reset(self, cancellation_token: CancellationToken) -> None:
        pass