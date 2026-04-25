import json
import os
from pathlib import Path
from typing import Dict, List

from anthropic import APIConnectionError as AnthropicAPIConnectionError
from anthropic import APIStatusError as AnthropicAPIStatusError
from anthropic import APITimeoutError as AnthropicAPITimeoutError
from anthropic import Anthropic
from dotenv import load_dotenv
from openai import APIConnectionError as OpenAIAPIConnectionError
from openai import APIError as OpenAIAPIError
from openai import APITimeoutError as OpenAIAPITimeoutError
from openai import OpenAI

OPENAI_MENU_MODELS = [
    ("gpt-4o-mini", "быстрая и недорогая"),
    ("gpt-4.1-mini", "баланс цена/качество"),
    ("gpt-3.5-turbo", "самая бюджетная классика"),
]

ANTHROPIC_MENU_MODELS = [
    ("claude-haiku-4-5", "самая быстрая и недорогая"),
    ("claude-3-5-haiku-20241022", "бюджетная стабильная"),
    ("claude-sonnet-4-5", "популярная думающая"),
]


class TextAgent:
    """Консольный AI-ассистент с режимами OpenAI и Claude Thinking."""

    def __init__(
        self,
        mode: str = "thinking",
        selected_model: str | None = None,
        system_prompt: str = "Вы полезный ассистент, отвечайте на русском языке.",
    ) -> None:
        """Инициализирует ассистента, клиентов API и конфигурацию.

        Args:
            mode: Режим работы ассистента (`thinking` или `normal`).
            selected_model: Явно выбранная модель для выбранного режима.
            system_prompt: Системный промпт, добавляемый к запросам.
        """
        load_dotenv()

        self.mode = mode
        self.system_prompt = system_prompt
        self.history_file = Path(os.getenv("CHAT_HISTORY_FILE", "chat_history.json"))
        self.history: List[Dict[str, str]] = self._load_history()
        self.openai_timeout = float(os.getenv("OPENAI_TIMEOUT_SECONDS", "30"))
        self.anthropic_timeout = float(os.getenv("ANTHROPIC_TIMEOUT_SECONDS", "30"))
        self.openai_model = selected_model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.anthropic_model = selected_model or os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-5")
        self.anthropic_thinking_budget = int(
            os.getenv("ANTHROPIC_THINKING_BUDGET_TOKENS", "1500")
        )
        self.anthropic_max_tokens = int(os.getenv("ANTHROPIC_MAX_TOKENS", "2200"))

        self.openai_client = OpenAI(
            api_key=os.getenv("OPENAI_API_KEY"),
            base_url="https://api.proxyapi.ru/openai/v1",
            timeout=self.openai_timeout,
        )
        self.anthropic_client = Anthropic(
            api_key=os.getenv("ANTHROPIC_API_KEY"),
            base_url="https://api.proxyapi.ru/anthropic",
            timeout=self.anthropic_timeout,
        )
   

    def _load_history(self) -> List[Dict[str, str]]:
        """Загружает историю диалога из JSON-файла.

        Returns:
            Нормализованный список сообщений с ролями `user`/`assistant`.
            При ошибке чтения или неверном формате возвращает пустой список.
        """
        if not self.history_file.exists():
            return []
        try:
            data = json.loads(self.history_file.read_text(encoding="utf-8"))
            if isinstance(data, list):
                normalized = []
                for item in data:
                    if (
                        isinstance(item, dict)
                        and item.get("role") in {"user", "assistant"}
                        and isinstance(item.get("content"), str)
                    ):
                        normalized.append({"role": item["role"], "content": item["content"]})
                return normalized
        except (OSError, json.JSONDecodeError):
            pass
        return []

    def _save_history(self) -> None:
        """Сохраняет текущую историю диалога в JSON-файл."""
        self.history_file.write_text(
            json.dumps(self.history, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def _append_to_history(self, user_text: str, assistant_text: str) -> None:
        """Добавляет новую пару сообщений и сохраняет историю.

        Args:
            user_text: Текст сообщения пользователя.
            assistant_text: Текст ответа ассистента.
        """
        self.history.append({"role": "user", "content": user_text})
        self.history.append({"role": "assistant", "content": assistant_text})
        self._save_history()

    def _build_openai_messages(self, user_text: str) -> List[Dict[str, str]]:
        """Формирует сообщения для OpenAI Chat Completions.

        Args:
            user_text: Текущий текст пользователя.

        Returns:
            Список сообщений с системным промптом и историей диалога.
        """
        messages: List[Dict[str, str]] = [{"role": "system", "content": self.system_prompt}]
        messages.extend(self.history)
        messages.append({"role": "user", "content": user_text})
        return messages

    def generate_openai_response(self, user_text: str) -> str:
        """Генерирует ответ через OpenAI-совместимый endpoint.

        Args:
            user_text: Текст входящего сообщения пользователя.

        Returns:
            Текст ответа модели.

        Raises:
            RuntimeError: Если произошел таймаут, ошибка соединения или API-ошибка.
        """
        messages = self._build_openai_messages(user_text)
        try:
            completion = self.openai_client.chat.completions.create(
                model=self.openai_model,
                messages=messages,
            )
            answer = completion.choices[0].message.content or ""
            self._append_to_history(user_text, answer)
            return answer
        except OpenAIAPITimeoutError as exc:
            raise RuntimeError(
                f"Таймаут OpenAI/ProxyAPI ({self.openai_timeout} сек). Повторите запрос."
            ) from exc
        except OpenAIAPIConnectionError as exc:
            raise RuntimeError("Ошибка соединения с OpenAI/ProxyAPI. Проверьте интернет.") from exc
        except OpenAIAPIError as exc:
            raise RuntimeError(f"Ошибка OpenAI/ProxyAPI: {exc}") from exc

    def _build_anthropic_messages(self, user_text: str) -> List[Dict[str, str]]:
        """Формирует сообщения в формате Anthropic Messages API.

        Args:
            user_text: Текущий текст пользователя.

        Returns:
            Список сообщений с историей и текущим пользовательским запросом.
        """
        messages = []
        for msg in self.history:
            if msg["role"] in {"user", "assistant"}:
                messages.append({"role": msg["role"], "content": msg["content"]})
        messages.append({"role": "user", "content": user_text})
        return messages

    def generate_thinking_response(self, user_text: str) -> str:
        """Генерирует ответ Claude Thinking с reasoning-метриками.

        Args:
            user_text: Текст входящего сообщения пользователя.

        Returns:
            Строка с метриками reasoning, размышлениями и ответом модели.
        """
        messages = self._build_anthropic_messages(user_text)
        response = self.anthropic_client.messages.create(
            model=self.anthropic_model,
            max_tokens=max(self.anthropic_max_tokens, self.anthropic_thinking_budget + 1),
            system=self.system_prompt,
            thinking={"type": "enabled", "budget_tokens": self.anthropic_thinking_budget},
            messages=messages,
        )

        thinking_blocks = []
        text_blocks = []
        for block in response.content:
            if block.type == "thinking":
                thinking_blocks.append(getattr(block, "thinking", ""))
            elif block.type == "text":
                text_blocks.append(getattr(block, "text", ""))

        answer = "\n".join(part for part in text_blocks if part).strip()
        self._append_to_history(user_text, answer)

        usage = getattr(response, "usage", None)
        input_tokens = getattr(usage, "input_tokens", "n/a")
        output_tokens = getattr(usage, "output_tokens", "n/a")
        thinking_tokens = getattr(usage, "thinking_tokens", "n/a")
        reasoning_info = (
            "[Reasoning]\n"
            f"input_tokens={input_tokens}, output_tokens={output_tokens}, "
            f"thinking_tokens={thinking_tokens}"
        )

        if thinking_blocks:
            printable_thinking = "\n".join(part for part in thinking_blocks if part).strip()
            if printable_thinking:
                return (
                    f"{reasoning_info}\n\n"
                    "[Размышления модели]\n"
                    f"{printable_thinking}\n\n"
                    "[Ответ]\n"
                    f"{answer}"
                )
        return f"{reasoning_info}\n\n[Ответ]\n{answer}"

    def generate_response(self, user_text: str) -> str:
        """Маршрутизирует запрос в выбранный режим.

        Args:
            user_text: Текст входящего сообщения пользователя.

        Returns:
            Текст ответа модели в выбранном режиме.

        Raises:
            RuntimeError: Если Anthropic вернул таймаут, сетевую или статусную ошибку.
        """
        try:
            if self.mode == "thinking":
                return self.generate_thinking_response(user_text)
            return self.generate_openai_response(user_text)
        except AnthropicAPITimeoutError as exc:
            raise RuntimeError(
                f"Таймаут Anthropic ({self.anthropic_timeout} сек). Повторите запрос."
            ) from exc
        except AnthropicAPIConnectionError as exc:
            raise RuntimeError("Ошибка соединения с Anthropic. Проверьте интернет.") from exc
        except AnthropicAPIStatusError as exc:
            raise RuntimeError(f"Ошибка Anthropic API (status={exc.status_code}): {exc}") from exc

    def print_history(self) -> None:
        """Печатает текущую историю диалога в консоль."""
        if not self.history:
            print("История пуста.")
            return
        print("\nИстория диалога:")
        for msg in self.history:
            role = "Вы" if msg["role"] == "user" else "Ассистент"
            print(f"{role}: {msg['content']}")


def choose_mode() -> str:
    """Запрашивает у пользователя режим работы.

    Returns:
        Строковый код режима: `thinking` или `normal`.
    """
    print("Выберите режим работы:")
    print("1 - Думающая модель Claude (по умолчанию)")
    print("2 - Обычная модель через OpenAI/ProxyAPI")
    selected = input("Введите 1 или 2 (Enter = 1): ").strip()
    if selected == "2":
        return "normal"
    return "thinking"


def choose_model(mode: str) -> str:
    """Запрашивает у пользователя модель для выбранного режима.

    Args:
        mode: Выбранный режим (`thinking` или `normal`).

    Returns:
        Имя выбранной модели.
    """
    if mode == "thinking":
        print("\nВыберите Claude-модель:")
        models = ANTHROPIC_MENU_MODELS
        default_idx = 3
    else:
        print("\nВыберите OpenAI-модель:")
        models = OPENAI_MENU_MODELS
        default_idx = 1

    for idx, (model_name, model_note) in enumerate(models, start=1):
        print(f"{idx} - {model_name} ({model_note})")

    raw_choice = input(f"Введите 1-{len(models)} (Enter = {default_idx}): ").strip()
    if not raw_choice:
        return models[default_idx - 1][0]

    try:
        num_choice = int(raw_choice)
    except ValueError:
        print("Некорректный ввод, выбрана модель по умолчанию.")
        return models[default_idx - 1][0]

    if 1 <= num_choice <= len(models):
        return models[num_choice - 1][0]

    print("Некорректный номер, выбрана модель по умолчанию.")
    return models[default_idx - 1][0]


def ensure_env(mode: str) -> None:
    """Проверяет наличие обязательного API-ключа для выбранного режима.

    Args:
        mode: Выбранный режим (`thinking` или `normal`).

    Raises:
        RuntimeError: Если нужный API-ключ отсутствует в `.env`.
    """
    if mode == "thinking":
        if not os.getenv("ANTHROPIC_API_KEY"):
            raise RuntimeError("Не найден ANTHROPIC_API_KEY в .env")
    else:
        if not os.getenv("OPENAI_API_KEY"):
            raise RuntimeError("Не найден OPENAI_API_KEY в .env")


def main() -> None:
    """Точка входа приложения.

    Загружает конфигурацию, запрашивает режим и запускает интерактивный
    цикл общения с ассистентом до команды завершения.
    """
    load_dotenv()
    mode = choose_mode()
    selected_model = choose_model(mode)
    ensure_env(mode)

    agent = TextAgent(mode=mode, selected_model=selected_model)
    mode_title = "Думающая Claude" if mode == "thinking" else "Обычная OpenAI/ProxyAPI"
    print("\n=== Запуск консольного ассистента ===")
    print(f"Режим: {mode_title}")
    print(f"Модель: {selected_model}")
    print(f"Файл истории: {agent.history_file.resolve()}")
    print(f"Загружено сообщений из истории: {len(agent.history)}")
    print("Команды выхода: exit, quit, выйти")
    print("===============================\n")

    while True:
        user_text = input("Вы: ").strip()
        if not user_text:
            continue
        if user_text.lower() in {"exit", "quit", "выйти"}:
            print("\nЗавершение работы.")
            agent.print_history()
            break

        try:
            answer = agent.generate_response(user_text)
            print(f"\nАссистент:\n{answer}\n")
        except Exception as exc:  # pragma: no cover
            print(f"\nОшибка во время запроса к API: {exc}\n")


if __name__ == "__main__":
    main()
