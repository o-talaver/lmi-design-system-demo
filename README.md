# Демо: дизайн-система, яку змінює ШІ-агент

```
tokens/tokens.json      єдине джерело правди (формат W3C DTCG, на ньому побудовані токени Penpot)
        │  python3 build_tokens.py
        ▼
dist/tokens.css         CSS-змінні   ──┐
dist/tokens.js          ES-модуль    ──┤
ui/components.js        бібліотека: <ds-button>, <ds-card>, <ds-badge>
        │                              │
        ▼                              ▼
library.html            сторінка бібліотеки (кольори, усі варіанти)
app.html                екран застосунку «Консультації викладача»
```

Змінили токен або компонент в одному місці, перебудували, і змінилися обидві сторінки.

## Запуск (Python 3.9+, будь-який браузер, без npm)

```bash
python3 build_tokens.py
python3 -m http.server 8000 --bind 127.0.0.1
# http://127.0.0.1:8000/library.html  і  http://127.0.0.1:8000/app.html
```

`python3 check.py` шукає «сирі» кольори (`#hex`, `rgb()`) поза токенами.
Тести: `python3 test_demo.py` (збірка, перевірка кольорів, наскрізне «змінив бренд → CSS і JS»,
розмова з MCP-сервером).

## Навчальний MCP-сервер

`tokens_mcp.py` - найменший чесний MCP-сервер (без SDK): три інструменти
`list_tokens`, `set_token`, `build`. Підключення з цієї папки:
`claude mcp add tokens -- python3 "$PWD/tokens_mcp.py"`, перевірка: `/mcp` у Claude Code.

## Правила для агента

`AGENTS.md` (Claude Code читає його через `CLAUDE.md`). Саме ці правила роблять
агента «членом команди», а не генератором випадкового CSS.
