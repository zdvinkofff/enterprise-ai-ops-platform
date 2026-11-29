import traceback
from fastapi import FastAPI
from pydantic import BaseModel
from agent_core.graph import compiled_graph

app = FastAPI(title="Agentic Incident Gateway")


class IncidentRequest(BaseModel):
    incident: str


@app.post("/api/incident")
async def handle_incident(request: IncidentRequest):
    try:
        initial_state = {
            "incident": request.incident,
            "service_name": "",
            "metrics": {},
            "runbook": "",
            "plan": "",
            "critique": "",
            "iteration_count": 0,
            "requires_human_approval": False,
            "execution_result": "",
            "trace": [],
        }
        result = await compiled_graph.ainvoke(initial_state)
        return {"result": result}
    except Exception as exc:
        return {"error": str(exc), "traceback": traceback.format_exc()}


