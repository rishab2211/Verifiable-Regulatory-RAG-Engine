"""Talk to the language model through the OpenAI-style API."""

from openai import OpenAI

from regrag.config import settings


def ask(messages: list[dict]) -> str:
    client = OpenAI(
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key,
        timeout=30,
        max_retries=2,
    )
    response = client.chat.completions.create(
        model=settings.llm_model,
        messages=messages,
        temperature=0,
    )
    usage = response.usage
    print(f"tokens in: {usage.prompt_tokens}, tokens out: {usage.completion_tokens}")
    return response.choices[0].message.content