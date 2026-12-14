---
harness: Codex CLI
model: gpt-6.2-sol
reasoning_effort: medium
---

# Запуск

Роли: `.agents/scout.md`, `.agents/analyst.md`, `.agents/verifier.md`. Стандартная библиотека Python, без установки пакетов.

Задайте `HAHATON_TOKEN` в окружении (`export HAHATON_TOKEN=...`) либо в `.env` строкой `HAHATON_TOKEN=...`. Поддерживается также `.evn` для текущего файла.

`python3 tools/world_engine.py search --q "БагоКорп"`

Первый запрос агенту: **Реши дело № 1**.
