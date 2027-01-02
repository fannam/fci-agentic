"""Runs the official tau2-bench telecom tasks. Executed by tau2's own Python, so it must not import slmbench.

Reads one JSON request per line and answers with one JSON line. The tools, tasks and grading are all tau2's.
"""
import json
import sys

from loguru import logger

logger.remove()

from tau2.agent.llm_agent import AGENT_SOLO_INSTRUCTION, SYSTEM_PROMPT_SOLO  # noqa: E402
from tau2.data_model.message import AssistantMessage, ToolCall  # noqa: E402
from tau2.data_model.simulation import SimulationRun, TerminationReason  # noqa: E402
from tau2.domains.telecom.environment import get_environment, get_tasks  # noqa: E402
from tau2.evaluator.evaluator import EvaluationType, evaluate_simulation  # noqa: E402
from tau2.evaluator.evaluator_communicate import CommunicateScoring  # noqa: E402

STOP = "###STOP###"
TASKS = {t.id: t for t in get_tasks("test")}
sessions = {}


def listing():
    env = get_environment(solo_mode=True)
    tools = [t.openai_schema for t in env.get_tools() + env.get_user_tools()]
    tools.append({"type": "function", "function": {
        "name": "done", "description": "Call this function when you are done with the task.",
        "parameters": {"type": "object", "properties": {}}}})
    rules = AGENT_SOLO_INSTRUCTION.format(stop_function_name="done", stop_token=STOP)
    return {"tools": tools, "tasks": [
        {"id": t.id, "golden": [[a.name, a.arguments] for a in t.evaluation_criteria.actions or []],
         "prompt": SYSTEM_PROMPT_SOLO.format(agent_instruction=rules, domain_policy=env.get_policy(), ticket=t.ticket)}
        for t in TASKS.values()]}


def start(session, task):
    env, first = get_environment(solo_mode=True), TASKS[task].initial_state
    env.set_state(initialization_data=first and first.initialization_data,
                  initialization_actions=first and first.initialization_actions, message_history=[])
    sessions[session] = (env, TASKS[task], [])


def call(session, name, args):
    env, _, messages = sessions[session]
    tool_call = ToolCall(id=str(len(messages)), name=name, arguments=args)
    reply = env.get_response(tool_call)
    messages += [AssistantMessage(role="assistant", tool_calls=[tool_call]), reply]
    return reply.content


def grade(session, finished):
    _, task, messages = sessions.pop(session)
    why = TerminationReason.AGENT_STOP if finished else TerminationReason.MAX_STEPS
    messages.append(AssistantMessage(role="assistant", content=STOP))
    run = SimulationRun(id=session, task_id=task.id, start_time="", end_time="", duration=0,
                        termination_reason=why, messages=messages)
    info = evaluate_simulation(run, task, EvaluationType.ALL, solo_mode=True, domain="telecom",
                               communicate_scoring=CommunicateScoring())
    return {"ok": info.reward == 1.0, "finished": finished,
            "missed": [c.env_assertion.func_name for c in info.env_assertions or [] if not c.met]
                      + [c.action.name for c in info.action_checks or [] if not c.action_match]}


out, sys.stdout = sys.stdout, sys.stderr  # stray prints must not break the protocol
for line in sys.stdin:
    request = json.loads(line)
    try:
        answer = {"result": globals()[request.pop("do")](**request)}
    except Exception as e:
        answer = {"error": f"{type(e).__name__}: {e}"}
    print(json.dumps(answer, ensure_ascii=False), file=out, flush=True)
