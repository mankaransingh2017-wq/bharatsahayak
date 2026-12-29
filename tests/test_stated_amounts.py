"""An amount the person never said is neither saved nor claimed in the reply, and one message is read once:
without a new answer from the person, asking the intake again could only add guesses."""
import asyncio
from types import SimpleNamespace

from google.adk.tools.agent_tool import AgentTool
from google.genai import types

from bharat_sahayak import agent

SAID = ["I am from Pune in Maharashtra", "urban area and male", "SC, starting a new business of hand made cookies"]
MISSING = {"situation": "business", "state": "Maharashtra", "district": "Pune", "area": "urban", "gender": "male",
           "category": "sc", "sector": "food_processing", "is_new_unit": True}


def test_amounts_nobody_said_are_removed_from_the_reply():
    for claim in ("I have noted your project cost as 500,000 INR and your own contribution as 50,000 INR.",
                  "I've recorded that your project cost is 10 lakhs and your contribution is 1 lakh.",
                  "मैंने आपकी लागत 5 लाख लिख ली है।", "మీ ఖర్చు 5 లక్షలు అని రాసుకున్నాను."):
        out = agent.without_unsaid_amounts(claim + " What will the business cost in total?", SAID, MISSING)
        assert out == "What will the business cost in total?", claim


def test_a_reply_with_only_an_invented_amount_becomes_a_question():
    out = agent.without_unsaid_amounts("Your project cost is 5 lakh.", SAID, MISSING)
    assert out.endswith("?") and "5 lakh" not in out and "total cost of the business" in out


def test_amounts_the_person_said_and_example_questions_stay():
    for text, said in (("I noted a cost of 4 lakh and 100,000 of your own.", ["cost is 400000, I have 1 lakh"]),
                       ("Your cost is ₹4,00,000.", ["నా ఖర్చు నాలుగు లక్షలు"]),
                       ("What is the total cost (for example, 400000)?", SAID),
                       ("Thank you. Which district do you live in?", SAID),
                       ("You are in class 12 and this is 2026.", SAID)):
        assert agent.without_unsaid_amounts(text, said, MISSING) == text



def _context(state, turn):
    class State(dict):
        def to_dict(self):
            return dict(self)
    if not isinstance(state, State):
        state = State(state)
    return SimpleNamespace(state=state, invocation_id=turn,
                           user_content=types.Content(role="user", parts=[types.Part(text=SAID[-1])]))


def test_one_message_is_read_once_by_the_intake(monkeypatch):
    calls = []

    async def fake(self, *, args, tool_context):
        calls.append(args["request"])
        tool_context.state["profile"] = dict(MISSING)
        return ""
    monkeypatch.setattr(AgentTool, "run_async", fake)
    tool, ctx = agent.HelperTool(agent.intake_agent), _context({}, "turn-1")
    first = asyncio.run(tool.run_async(args={"request": "SC, cookies"}, tool_context=ctx))
    again = asyncio.run(tool.run_async(args={"request": "project cost 500000, own 50000"}, tool_context=ctx))
    assert calls == ["SC, cookies"]
    for out in (first, again):
        assert out["still_missing"] == ["project_cost_inr", "own_contribution_inr"]
    assert "Ask the user" in again["note"]
    checker = agent.HelperTool(agent.verifier_agent)
    out = asyncio.run(checker.run_async(args={"request": "matches"}, tool_context=ctx))
    assert "Ask the user" in out["error"]
    ctx = _context(ctx.state, "turn-2")  # the person answered: the intake runs again
    asyncio.run(tool.run_async(args={"request": "4 lakh and 1 lakh"}, tool_context=ctx))
    assert len(calls) == 2


def test_a_busy_intake_can_be_tried_again(monkeypatch):
    answers = [agent.BUSY_MESSAGE, ""]

    async def fake(self, *, args, tool_context):
        return answers.pop(0)
    monkeypatch.setattr(AgentTool, "run_async", fake)
    tool, ctx = agent.HelperTool(agent.intake_agent), _context({}, "turn-1")
    assert asyncio.run(tool.run_async(args={"request": "x"}, tool_context=ctx))["error"] == "busy"
    asyncio.run(tool.run_async(args={"request": "x"}, tool_context=ctx))
    assert not answers and ctx.state["user_said"] == [SAID[-1]]  # one message is remembered once
