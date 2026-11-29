import sqlite3
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("OpsMCPServer")

conn = sqlite3.connect("ops_state.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute('''
CREATE TABLE IF NOT EXISTS metrics (
    id INTEGER PRIMARY KEY,
    service_name TEXT NOT NULL UNIQUE,
    cpu REAL,
    ram REAL,
    error_rate REAL
)
''')

cursor.execute('''
CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY,
    action TEXT NOT NULL,
    target TEXT NOT NULL,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
)
''')

cursor.executemany(
    "INSERT OR IGNORE INTO metrics (service_name, cpu, ram, error_rate) VALUES (?, ?, ?, ?)",
    [
        ("auth-service", 32.5, 48.0, 0.1),
        ("payment-gateway", 91.4, 84.2, 7.8),
        ("search-api", 45.0, 61.3, 0.4),
    ],
)
conn.commit()


@mcp.tool()
def query_system_metrics(service_name: str) -> dict:
    """Читает CPU, RAM и процент ошибок сервиса из локальной SQLite БД."""
    cursor.execute(
        "SELECT cpu, ram, error_rate FROM metrics WHERE service_name = ?",
        (service_name,),
    )
    row = cursor.fetchone()
    if row:
        return {
            "service": service_name,
            "cpu": row[0],
            "ram": row[1],
            "error_rate": row[2],
        }
    return {"error": f"Service {service_name} not found"}


@mcp.tool()
def read_runbook(incident_type: str) -> str:
    """Возвращает регламент устранения сбоя."""
    return f"""Standard runbook for {incident_type}:
1. Check service metrics via query_system_metrics.
2. If error_rate > 5% or cpu > 85%, perform graceful restart or cache flush.
3. Never restart production database without human approval."""


@mcp.tool()
def execute_remediation(action: str, target: str) -> str:
    """Записывает действие по восстановлению в журнал аудита SQLite."""
    cursor.execute(
        "INSERT INTO audit_log (action, target) VALUES (?, ?)",
        (action, target),
    )
    conn.commit()
    return f"Action '{action}' on '{target}' logged to audit_log."


if __name__ == "__main__":
    mcp.run(transport="sse", host="localhost", port=8001)


