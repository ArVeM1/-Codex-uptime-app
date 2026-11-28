# Review checklist

Consider each applicable item against the actual change and surrounding behavior. Good and bad indicators below are signals to investigate, not automatic findings; explain a concrete impact before reporting one.

## Architecture in this repository

- Backend `src/uptime/domain/` contains feature entities and business rules; domain logic must remain independent of infrastructure. `application/` coordinates use cases; `api/` contains FastAPI endpoints, request/response schemas and dependencies; `infrastructure/` contains SQLAlchemy models, database access and external integration; `main.py` and `config.py` compose and configure the application. Migrations are in `backend/migrations/`, tests in `backend/tests/`. Existing application services use SQLAlchemy models and sessions directly: this is current implementation, not a repository abstraction to assume exists. Assess new coupling against documented boundaries and practical consequences.
- Frontend is Next.js 16 App Router: `src/app/` contains routes, layout and providers; `src/components/` contains UI and client state; `src/lib/` contains the API client and feature-specific API functions; `public/` holds static assets. Server/client boundaries and route conventions matter. The frontend currently has no configured test runner.
- The backend API and frontend clients share request/response and authentication contracts. Review both sides when a change affects that contract, including compatibility and migrations.

## Common: always consider

- **Correctness and regressions:** Good: behavior matches the intended change, including errors, edge cases and concurrent or repeated requests. Bad: reachable wrong results, unhandled failures, or behavior broken for existing callers.
- **Security and secrets:** Good: credentials come from appropriate configuration, inputs are validated, authorization is enforced at trust boundaries, and sensitive data is not logged or returned. Bad: exposed secrets, injection, insecure defaults, data leakage or unchecked access. Check changed files and relevant configuration; distinguish examples and placeholders from real credentials. Never repeat a secret in a report.
- **Tests:** Good: focused tests cover changed behavior, failure cases and security boundaries. Bad: a meaningful changed path has no effective regression coverage, or tests cannot detect the failure. Inspect actual assertions; report what was run and what is unverified.
- **Design and names:** Good: names reflect purpose, responsibilities and ownership are clear, and dependencies respect project boundaries. Bad: misleading names or inappropriate coupling that can cause a concrete mistake or impede a likely change.
- **Dead code and complexity:** Good: changed code has a reason and callers; comments explain why and remain current. Bad: provably unreachable or unused additions, duplicated business rules, stale comments, or complexity with a specific consequence. Public functions need doc comments per repository rules.
- **Operational behavior:** Good: configuration, dependency and migration changes are compatible with deployment and failure handling. Bad: missing migration, unsafe data transformation, breaking configuration or dependency change.

## Backend: when backend or its contracts change

- Check domain invariants and separation from infrastructure; check application orchestration, transactional consistency, and API validation/error mapping.
- Check authentication and authorization on every affected resource, user ownership, input limits, unsafe queries, data exposure, password/token handling and SSRF when user-provided URLs are used for network requests.
- Check database queries, pagination, concurrency, session lifecycle, migration reversibility and existing data as applicable. Check relevant pytest coverage for success, rejection and boundary cases.
- Python uses `snake_case` for functions and variables, `PascalCase` for classes; tests mirror meaningful behavior. Check that types and exceptions match actual callers.

## Frontend: when frontend or its contracts change

- Check App Router conventions, server/client boundaries, state and effect lifecycle, loading/error/empty states, and accessible interaction. Check that user input and rendered content cannot cause XSS or unsafe navigation.
- Check authentication, cookie/token handling, sensitive data exposure, API errors and response types; browser-side validation cannot replace server authorization.
- Check responsive behavior and relevant lint/build results; note the absence of a configured test runner rather than implying UI behavior was tested. Components use `PascalCase`; functions and variables use `camelCase`.

## Cross-boundary: when APIs, shared configuration or deployment change

- Check both sides of changed fields, status codes, authentication, cookies, errors, pagination and validation. Check compatibility of API changes with existing clients and database migrations. Confirm checks and tests cover the relevant integration; identify gaps.
