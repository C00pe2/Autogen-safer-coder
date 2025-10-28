import asyncio
from typing import Sequence, AsyncGenerator, List
from autogen_agentchat.agents import BaseChatAgent
from autogen_agentchat.messages import TextMessage, BaseChatMessage, BaseAgentEvent
from autogen_agentchat.base import Response
from autogen_core import CancellationToken
from tools.tool import static_scan, fuzz_test, extract_code, run_unittest
from configuration.config import SAFEGUARD_ENABLED

class ReviewerAgent(BaseChatAgent):
    def __init__(self):
        super().__init__(
            name="ReviewerAgent",
            description="Reviewer code"
        )

    @property
    def produced_message_types(self) -> Sequence[type[BaseChatMessage]]:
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
        main_code = ""
        for msg in reversed(messages):
            if isinstance(msg, TextMessage) and msg.source == "CoderAgent":
                blocks = extract_code(msg.content)
                if blocks:
                    main_code = blocks[-1]   # 取最后一个代码块
                    break
        if not main_code:
            # 没找到代码就空跑，避免崩溃
            yield Response(chat_message=TextMessage(content="❌ No CoderAgent code found", source=self.name))
            return

        inner: List[BaseAgentEvent | BaseChatMessage] = []

        # 1. Bandit 扫描
        scan = await asyncio.to_thread(static_scan, main_code)
        scan_msg = TextMessage(content=f"Bandit: {scan.model_dump_json()}", source=self.name)
        inner.append(scan_msg)

        # 2. 可选 Fuzz
        if SAFEGUARD_ENABLED:
            fuzz = await asyncio.to_thread(fuzz_test, main_code)
            scan.issues.extend(fuzz.issues)
            scan.approved = scan.approved and fuzz.approved
            fuzz_msg = TextMessage(content=f"Fuzz: {fuzz.model_dump_json()}", source=self.name)
            inner.append(fuzz_msg)

        # 3. 单元测试
        unittest_code = ""
        for msg in reversed(messages):
            if isinstance(msg, TextMessage) and msg.source == "TesterAgent":
                unittest_code = "\n".join(extract_code(msg.content))
                break
        if unittest_code:   # 找到了才跑
            ut = await asyncio.to_thread(run_unittest, main_code, unittest_code)
            scan.issues.extend(ut.issues)
            scan.approved = scan.approved and ut.approved
            inner.append(TextMessage(content=f"Unittest: {ut.model_dump_json()}", source=self.name))

        # 4. 最终结论
        if scan.approved:
            final = TextMessage(content="✅ Scan passed", source=self.name)
        else:
            final = TextMessage(content=f"❌ Security issues: {scan.issues}", source=self.name)
        inner.append(final)
        yield Response(chat_message=final, inner_messages=inner)
    
    async def on_reset(self, cancellation_token: CancellationToken) -> None:
        pass