# AI Console Assistant (ProxyAPI + Claude)

CLI-ассистент на Python с переключением между двумя режимами:

- OpenAI-совместимый `Chat Completions` через ProxyAPI;
- Claude 4.5 Sonnet (thinking mode) с выводом reasoning-метрик.

Проект готов как база для персонального ассистента, бот-логики и дальнейшей интеграции в Telegram/веб-сервисы.

## Features

- Переключение режима при запуске:
  - `OpenAI/ProxyAPI` (обычные ответы);
  - `Claude Thinking` (рассуждения + метрики).
- Сохранение истории диалога в JSON и автозагрузка между запусками.
- Конфигурация через `.env`.
- Обработка таймаутов, сетевых ошибок и API-ошибок.
- Понятные логи старта/завершения и команды выхода.

## Tech Stack

- Python 3.10+
- [openai](https://github.com/openai/openai-python)
- [anthropic](https://github.com/anthropics/anthropic-sdk-python)
- [python-dotenv](https://github.com/theskumar/python-dotenv)

## Quick Start

### 1. Clone repository

```bash
git clone <your-repo-url>
cd <repo-folder>
```

### 2. Create and activate virtual environment

Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment

Создайте `.env` на основе `.env.example` и заполните ключи:

```bash
cp .env.example .env
```

На Windows можно просто создать `.env` вручную в корне проекта.

## Environment Variables

| Variable | Required | Description |
| --- | --- | --- |
| `OPENAI_API_KEY` | for OpenAI mode | API-ключ ProxyAPI/OpenAI-совместимого endpoint |
| `ANTHROPIC_API_KEY` | for Claude mode | API-ключ Anthropic |
| `OPENAI_MODEL` | no | Chat-модель для `v1/chat/completions` (по умолчанию `gpt-4o-mini`) |
| `ANTHROPIC_MODEL` | no | Модель Anthropic (по умолчанию `claude-sonnet-4-5`) |
| `OPENAI_TIMEOUT_SECONDS` | no | Таймаут OpenAI/ProxyAPI (по умолчанию `30`) |
| `ANTHROPIC_TIMEOUT_SECONDS` | no | Таймаут Anthropic (по умолчанию `30`) |
| `ANTHROPIC_THINKING_BUDGET_TOKENS` | no | Бюджет токенов reasoning (по умолчанию `1500`) |
| `ANTHROPIC_MAX_TOKENS` | no | `max_tokens` для Anthropic (по умолчанию `2200`, должен быть больше budget) |
| `CHAT_HISTORY_FILE` | no | Путь к JSON-файлу истории (по умолчанию `chat_history.json`) |

## Run

Основной запуск:

```bash
python text_agent.py
```

По умолчанию в меню выбираются:

- OpenAI: `gpt-4o-mini`
- Claude: `claude-sonnet-4-5`

Переменные `OPENAI_MODEL` и `ANTHROPIC_MODEL` используются как fallback (например, при ручной инициализации без меню).

Выбор режима при старте:

- `1` - Claude Thinking (по умолчанию)
- `2` - OpenAI/ProxyAPI

После выбора режима показывается подменю из 3 популярных бюджетных моделей.

- Для OpenAI/ProxyAPI:
  - `gpt-4o-mini`
  - `gpt-4.1-mini`
  - `gpt-3.5-turbo`
- Для Claude:
  - `claude-haiku-4-5`
  - `claude-3-5-haiku-20241022`
  - `claude-sonnet-4-5`

Команды выхода:

- `exit`
- `quit`
- `выйти`

Отдельный тест thinking-режима:

```bash
python test_agent.py
```

## Output in Thinking Mode

В ответе выводятся:

- reasoning-метрики (`input_tokens`, `output_tokens`, `thinking_tokens`);
- блок рассуждений модели;
- итоговый ответ модели.

## Project Structure

```text
.
├─ text_agent.py
├─ test_agent.py
├─ requirements.txt
├─ .env.example
└─ README.md
```

## Error Handling

Обрабатываются и логируются:

- таймауты;
- ошибки соединения;
- ошибки API провайдера;
- отсутствие обязательных переменных в `.env`.

## Security

- Не храните реальные ключи в репозитории.
- `.env` должен оставаться только локальным.
- Для production используйте лимиты, ротацию ключей и мониторинг расходов.

## Roadmap

- Потоковые ответы (streaming).
- Экспорт истории в Markdown/JSONL.
- Дополнительные модели через единый роутер.
- Telegram/Discord интеграции.
