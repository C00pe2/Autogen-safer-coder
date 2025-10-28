import asyncio
from agents import CoderAgent, TesterAgent, ReviewerAgent, SafeGuardAgent, SaverAgent
from autogen_agentchat.conditions import TextMentionTermination
from autogen_agentchat.teams import RoundRobinGroupChat
from autogen_agentchat.ui import Console


async def main():
    print('[Start]')
    coder = CoderAgent()
    tester = TesterAgent()
    reviewer = ReviewerAgent()
    human = SafeGuardAgent()
    saver = SaverAgent()

    text_termination = TextMentionTermination("CODE SAVED")
    
    team = RoundRobinGroupChat([coder, tester, reviewer, human, saver], termination_condition=text_termination)

    # 运行 + 实时打印
    await Console(team.run_stream(task="用python写一个函数，输入字符串，返回其逆转后的字符串"))


if __name__ == "__main__":
    asyncio.run(main())