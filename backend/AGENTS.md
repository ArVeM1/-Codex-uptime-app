# Backend Guidelines

## Structure

The backend is a Python 3.12+ package. Production code is under `src/uptime/`:

- `domain/` contains business entities, grouped by feature such as `monitors/`, `checks/`, and `incidents/`.
- `application/` contains use cases and orchestration.
- `infrastructure/` contains integrations with external systems.

Keep domain logic independent of infrastructure. Add tests in `tests/`, mirroring the source package path where useful; for example, test monitor entities in `tests/domain/monitors/test_entities.py`.

## Commands

Run commands from `backend/` after installing the project's Python dependencies:

```powershell
pytest            # discover and run tests in tests/
```

## Database access through MCP

Use the `uptime_postgres` MCP server only to inspect this project's PostgreSQL schema and data when needed for its development. Verify that the connection points to the project's database before inspecting it. Do not use this MCP server to access unrelated databases or data.

Create an untracked `mcp.env` in the project root containing `DATABASE_URI=<PostgreSQL URI>`, then start Codex from the project root with `./start-codex.ps1`. The script passes the value to the Codex process, and the project MCP configuration forwards it to the container. For the default local Docker Compose database, the URI uses the `db` hostname and port `5432`. Restart Codex after changing the file.

Discover the MCP tools available in the current session, then:

- Use `list_schemas` and `list_objects` to find schemas and tables; use `get_object_details` to inspect a table's structure.
- Use `execute_sql` for read-only SQL queries, for example `SELECT * FROM public.monitors LIMIT 10`. Select only the columns and rows needed for the task, and avoid exposing credentials or sensitive user data.
- Treat the connected database as potentially containing real data. Do not change data or schema unless the user explicitly requests it.

If the MCP server is unavailable, report that the database could not be inspected rather than assuming its current contents.

## Style and Testing

Use four spaces for indentation and follow the style of nearby modules. Use `snake_case` for modules, functions, variables, and packages; use `PascalCase` for classes. Keep entity modules named `entities.py` and give classes focused, descriptive names such as `Monitor` or `CheckResult`.

The project uses `pytest` with `tests/` as its configured test path. Name files `test_*.py` and tests `test_<behavior>`. Add focused tests with every behavior change, including domain rules and application use cases.
