import os

from anthropic import Anthropic
from dotenv import load_dotenv


def test_thinking_model(user_text: str) -> str:
    """Проверяет Claude Thinking на одном сообщении.

    Args:
        user_text: Текст пользовательского запроса для теста.

    Returns:
        Отформатированный результат с reasoning-метриками, размышлениями и ответом.

    Raises:
        RuntimeError: Если ключ `ANTHROPIC_API_KEY` отсутствует в `.env`.
    """
    load_dotenv()
    api_key = os.getenv("ANTHROPIC_API_KEY")
    model = os.getenv("ANTHROPIC_MODEL", "claude-3-7-sonnet-20250219")
    thinking_budget = int(os.getenv("ANTHROPIC_THINKING_BUDGET_TOKENS", "1500"))
    max_tokens = int(os.getenv("ANTHROPIC_MAX_TOKENS", "2200"))
    if not api_key:
        raise RuntimeError("Не найден ANTHROPIC_API_KEY в .env")

    client = Anthropic(
        api_key=api_key,
        base_url="https://api.proxyapi.ru/anthropic",
    )
    response = client.messages.create(
        model=model,
        max_tokens=max(max_tokens, thinking_budget + 1),
        system="Вы полезный ассистент, отвечайте на русском языке.",
        thinking={"type": "enabled", "budget_tokens": thinking_budget},
        messages=[{"role": "user", "content": user_text}],
    )

    thinking_parts = []
    text_parts = []
    for block in response.content:
        if block.type == "thinking":
            thinking_parts.append(getattr(block, "thinking", ""))
        elif block.type == "text":
            text_parts.append(getattr(block, "text", ""))

    thinking_text = "\n".join(part for part in thinking_parts if part).strip()
    answer_text = "\n".join(part for part in text_parts if part).strip()
    usage = getattr(response, "usage", None)
    input_tokens = getattr(usage, "input_tokens", "n/a")
    output_tokens = getattr(usage, "output_tokens", "n/a")
    thinking_tokens = getattr(usage, "thinking_tokens", "n/a")
    return (
        "[Reasoning]\n"
        f"input_tokens={input_tokens}, output_tokens={output_tokens}, thinking_tokens={thinking_tokens}\n\n"
        "[Размышления модели]\n"
        f"{thinking_text}\n\n"
        "[Ответ]\n"
        f"{answer_text}"
    )


if __name__ == "__main__":
    print(test_thinking_model("Привет!"))
