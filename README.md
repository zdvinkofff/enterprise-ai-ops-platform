cat << 'EOF' > /mnt/c/Users/Администратор/rnd-platform/README.md
# Enterprise AI Ops & Highload Engineering Platform

Практическая R&D-платформа промышленной автоматизации, мультиагентной оркестрации, отказоустойчивого бэкенда и инженерного обеспечения качества.

## Архитектура и модули

| Модуль | Направление и стек | Статус |
| :--- | :--- | :--- |
| **[01-agentic-gateway](./01-agentic-gateway)** | **On-Premise AI Ops & Agentic Automation:** `n8n` (10-node pipeline), `FastAPI`, `LangGraph` (Planner / Critic / Executor / HITL), `LiteLLM Proxy`, `Custom MCP Server (SDK v2, SSE)`, `Ollama` (`qwen3:14b`, `deepseek-coder-v2:16b`), `SQLite` | Completed |
| **02-highload-backend-qa** | **Async Task Queues, QA Automation & Observability:** `Redis`, `Celery`, `Pytest`, `Allure`, `Grafana Loki` | Planned |
| **03-mlops-fine-tuning** | **Local LLM Fine-Tuning & Quantization:** `Unsloth (QLoRA)`, `llama.cpp`, `Hugging Face` | Planned |
| **04-security-devops** | **Shift-Left Security & Infrastructure:** `Snyk`, `SonarQube`, `Kubernetes (k3s)`, `GitHub Actions` | Planned |

## Быстрый переход
* Подробная схема потока данных (Mermaid), описание узлов и инструкции запуска первого модуля находятся в [01-agentic-gateway/README.md](./01-agentic-gateway/README.md).
EOF
git add README.md && git commit -m "docs: add root portfolio README with platform roadmap" && git push
