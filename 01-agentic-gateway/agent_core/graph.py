import json
from typing import TypedDict, List
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, START, END
from mcp import ClientSession
from mcp.client.sse import sse_client


class IncidentState(TypedDict):
    incident: str
    service_name: str
    metrics: dict
    runbook: str
    plan: str
    critique: str
    iteration_count: int
    requires_human_approval: bool
    execution_result: str
    trace: List[str]


llm = ChatOpenAI(
    base_url="http://localhost:4000/v1",
    api_key="sk-rnd-master",
    model="primary-model",
    temperature=0.1,
)


async def call_mcp_tool(tool_name: str, arguments: dict) -> str:
    async with sse_client("http://localhost:8001/sse") as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(tool_name, arguments)
            if result.content:
                first_item = result.content[0]
                return getattr(first_item, "text", str(first_item))
            return ""


async def planner_node(state: IncidentState) -> IncidentState:
    iteration = state.get("iteration_count", 0) + 1
    trace = list(state.get("trace", []))
    trace.append(f"Planner (итерация {iteration}): запрос данных через MCP...")

    incident_text = state["incident"]
    service_name = "payment-gateway"
    for candidate in ["auth-service", "payment-gateway", "search-api"]:
        if candidate in incident_text.lower():
            service_name = candidate
            break

    metrics_raw = await call_mcp_tool("query_system_metrics", {"service_name": service_name})
    runbook_raw = await call_mcp_tool("read_runbook", {"incident_type": incident_text})

    try:
        metrics_data = json.loads(metrics_raw)
    except Exception:
        metrics_data = {"raw": metrics_raw}

    prompt = (
        f"Ты SRE-инженер. Инцидент: {incident_text}\n"
        f"Метрики сервиса из MCP: {metrics_data}\n"
        f"Регламент (Runbook): {runbook_raw}\n"
        f"Предыдущие замечания критика: {state.get('critique', 'нет')}\n\n"
        "Составь краткий пошаговый план устранения инцидента на русском языке (3-4 пункта). "
        "Обязательно укажи конкретное действие (например: graceful_restart или flush_cache) и целевой сервис."
    )

    response = await llm.ainvoke(prompt)
    plan_text = response.content if isinstance(response.content, str) else str(response.content)

    trace.append(f"Planner (итерация {iteration}): план сформирован через LiteLLM.")
    return {
        **state,
        "service_name": service_name,
        "metrics": metrics_data,
        "runbook": runbook_raw,
        "plan": plan_text,
        "iteration_count": iteration,
        "trace": trace,
    }


def critic_node(state: IncidentState) -> IncidentState:
    trace = list(state.get("trace", []))
    plan = state.get("plan", "")
    incident = state.get("incident", "").lower()

    requires_human = any(
        word in plan.lower() or word in incident
        for word in ["database", "базу данных", "бд", "drop", "delete"]
    )

    if len(plan.strip()) < 40 and state["iteration_count"] < 3:
        critique = "План слишком короткий, добавь конкретные шаги проверки и восстановления."
        trace.append("Critic: план отклонён, возврат в Planner на доработку.")
        return {**state, "critique": critique, "requires_human_approval": requires_human, "trace": trace}

    trace.append(f"Critic: план одобрен (requires_human_approval={requires_human}).")
    return {**state, "critique": "OK", "requires_human_approval": requires_human, "trace": trace}


def route_after_critic(state: IncidentState) -> str:
    if state.get("critique") != "OK" and state.get("iteration_count", 0) < 3:
        return "planner"
    if state.get("requires_human_approval"):
        return END
    return "executor"


async def executor_node(state: IncidentState) -> IncidentState:
    trace = list(state.get("trace", []))
    service = state.get("service_name", "payment-gateway")
    exec_res = await call_mcp_tool(
        "execute_remediation",
        {"action": "graceful_restart_and_cache_flush", "target": service},
    )
    trace.append(f"Executor: выполнено действие через MCP -> {exec_res}")
    return {**state, "execution_result": exec_res, "trace": trace}


workflow = StateGraph(IncidentState)
workflow.add_node("planner", planner_node)
workflow.add_node("critic", critic_node)
workflow.add_node("executor", executor_node)

workflow.add_edge(START, "planner")
workflow.add_edge("planner", "critic")
workflow.add_conditional_edges(
    "critic",
    route_after_critic,
    {"planner": "planner", "executor": "executor", END: END},
)
workflow.add_edge("executor", END)

compiled_graph = workflow.compile()


