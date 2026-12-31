from openai.types.chat import ChatCompletionMessageParam

"""Talk to the language model through the OpenAI-style API."""

from openai import OpenAI

from regrag.config import settings


def ask(messages: list[ChatCompletionMessageParam], model: str | None = None, timeout: float = 30, **options) -> str:
    client = OpenAI(
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key,
        timeout=timeout,
        max_retries=2
          
    )
    response = client.chat.completions.create(
        model=model or settings.llm_model,
        messages=messages,
        temperature=0, # we want deterministic answers
        **options
    )
    usage = response.usage
    print(f"tokens in: {usage.prompt_tokens}, tokens out: {usage.completion_tokens}")
    return response.choices[0].message.content

def ask_json(messages: list[ChatCompletionMessageParam], model: str | None = None, timeout: float = 30) -> str:
    """Same as ask, but the model must reply with valid JSON."""
    return ask(messages, model=model, timeout=timeout, response_format={"type": "json_object"})