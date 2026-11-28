# Repository Guidelines

## Project Structure

This uptime-monitoring repository has two independent applications:

- `frontend/` contains the web client. Its local instructions are in `frontend/AGENTS.md`.
- `backend/` contains the Python service. Its local instructions are in `backend/AGENTS.md`.

Work from the relevant project directory when running project-specific commands. Keep changes scoped to the application they affect; coordinate interface changes that cross the frontend/backend boundary.

## When comiting

Use rules in file: docs/rules/commit.md

## When starting a new task use GitHub Flow

Details in file: docs/rules/github-flow.md
  
## Pull Request Workflow

Use rules in file: docs/rules/pr.md

## Комментарии в коде
- Комментируй ПОЧЕМУ, а не что, как это видно из кода
- Очевидное, не комментируй, лучше используй правильные наименования
- публичные функции doc comment
- Сложную арифметику, поясняй рядом
- Меняешь код, актуализируй комментарий   
