# Agentic Incident Triage & Automation Gateway (On-Premise AI Ops)

Локальный мультиагентный контур первичной диагностики и безопасного устранения инцидентов без передачи корпоративных данных во внешние облачные LLM.

## Архитектура и поток данных

```mermaid
flowchart LR
    External[Внешний мониторинг / Webhook] -->|POST /webhook/incident| N8N[n8n 10-Node Pipeline :5678]
    N8N -->|POST /api/incident| API[FastAPI Gateway :8000]
    API --> Graph[LangGraph Cyclic State Machine]
    
    subgraph LangGraph Core
        Planner[Planner Node] --> Critic[Critic & Guardrail Node]
        Critic -->|Доработка < 3 итераций| Planner
        Critic -->|Одобрено & Safe| Executor[Executor Node]
        Critic -->|Риск для БД / Прод| HITL((Human-in-the-Loop Stop))
    end

    Planner <-->|OpenAI API /v1| LiteLLM[LiteLLM Proxy :4000]
    LiteLLM <-->|Local Inference| Ollama[(Ollama: qwen3:14b / deepseek-coder-v2:16b)]
    
    Planner <-->|MCP SSE :8001| MCP[Custom MCP Server SDK v2]
    Executor -->|MCP SSE :8001| MCP
    MCP <--> DB[(SQLite: metrics & audit_log)]
```

## Стек технологий

* **n8n (`:5678`, Docker / WSL2):** 10-узловой пайплайн оркестрации (`n8n_workflow.json`) — приём вебхука, нормализация, валидация, вызов агента, ветвление по *Human-in-the-Loop*, маршрутизация алертов и формирование ответа.
* **FastAPI + LangGraph (`:8000`):** асинхронный API и циклический граф (`Planner -> Critic -> Executor`) с защитным механизмом *Human-in-the-Loop*.
* **LiteLLM Proxy (`:4000`):** единый OpenAI-совместимый шлюз маршрутизации к локальным моделям в Ollama (`qwen3:14b`, `deepseek-coder-v2:16b`).
* **Custom MCP Server (`:8001`, MCP Python SDK v2):** сервер инструментов по протоколу Model Context Protocol (SSE) для чтения метрик (`query_system_metrics`), регламентов (`read_runbook`) и записи в журнал аудита (`execute_remediation`).

## Быстрый запуск

1. **n8n (WSL2 Docker):** `docker compose up -d` (импортируйте `n8n_workflow.json` в интерфейс `http://localhost:5678`).
2. **LiteLLM Proxy:** `litellm --config litellm_config.yaml --port 4000`
3. **MCP Server:** `python mcp_server/server.py`
4. **FastAPI + LangGraph:** `uvicorn agent_core.api:app --host 0.0.0.0 --port 8000`
