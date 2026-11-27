from dataclasses import dataclass, field

import requests


GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"
GEMINI_CHAT_URL = (
    "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
)
OPENROUTER_CHAT_URL = "https://openrouter.ai/api/v1/chat/completions"
REQUEST_TIMEOUT_SECONDS = 45
MAX_COMPLETION_TOKENS = 4096


@dataclass(frozen=True)
class ModelProvider:
    name: str
    model: str
    endpoint: str
    api_key: str = field(repr=False)
    openrouter: bool = False


@dataclass(frozen=True)
class ModelResponse:
    text: str
    provider_name: str
    model: str
    fallback_errors: tuple[str, ...] = ()


class AllProvidersFailed(RuntimeError):
    def __init__(self, failures: list[str]):
        self.failures = tuple(failures)
        super().__init__("; ".join(self.failures))


def build_provider_chain(
    groq_api_key: str,
    gemini_api_key: str,
    openrouter_api_key: str,
    primary_model: str | None = None,
) -> tuple[ModelProvider, ...]:
    providers = []
    if groq_api_key:
        for model in ("openai/gpt-oss-120b", "openai/gpt-oss-20b"):
            providers.append(
                ModelProvider(
                    name="Groq",
                    model=model,
                    endpoint=GROQ_CHAT_URL,
                    api_key=groq_api_key,
                )
            )
    if gemini_api_key:
        providers.append(
            ModelProvider(
                name="Google Gemini",
                model="gemini-3.8-flash",
                endpoint=GEMINI_CHAT_URL,
                api_key=gemini_api_key,
            )
        )
    if openrouter_api_key:
        for name, model in (
            ("OpenRouter / Nemotron 3.5 Super VL", "nvidia/nemotron-3.5-super-vl:free"),
            ("OpenRouter / Gemma 4 31B", "google/gemma-4-31b-it:free"),
            ("OpenRouter / Gemma 4 26B", "google/gemma-4-26b-a4b-it:free"),
        ):
            providers.append(
                ModelProvider(
                    name=name,
                    model=model,
                    endpoint=OPENROUTER_CHAT_URL,
                    api_key=openrouter_api_key,
                    openrouter=True,
                )
            )
    if primary_model:
        selected_provider = next(
            (provider for provider in providers if provider.model == primary_model),
            None,
        )
        if selected_provider is not None:
            providers.remove(selected_provider)
            providers.insert(0, selected_provider)
    return tuple(providers)


def _headers(provider: ModelProvider) -> dict[str, str]:
    headers = {
        "Authorization": f"Bearer {provider.api_key}",
        "Content-Type": "application/json",
    }
    if provider.openrouter:
        headers["X-OpenRouter-Title"] = "Quantbot AI Research"
    return headers


def _extract_text(payload: object) -> str | None:
    if not isinstance(payload, dict):
        return None
    choices = payload.get("choices")
    if not isinstance(choices, list) or not choices:
        return None
    choice = choices[0]
    if not isinstance(choice, dict):
        return None
    message = choice.get("message")
    if not isinstance(message, dict):
        return None
    content = message.get("content")
    if isinstance(content, str):
        return content.strip() or None
    if isinstance(content, list):
        parts = [
            part.get("text", "")
            for part in content
            if isinstance(part, dict) and isinstance(part.get("text"), str)
        ]
        text = "".join(parts).strip()
        return text or None
    return None


def _failure_reason(status_code: int) -> str:
    if status_code == 429:
        return "rate limit or quota exhausted (HTTP 429)"
    if status_code in (401, 403):
        return f"authentication or access denied (HTTP {status_code})"
    return f"request rejected (HTTP {status_code})"


def generate_with_fallback(
    providers: tuple[ModelProvider, ...],
    messages: list[dict[str, str]],
    temperature: float,
) -> ModelResponse:
    if not providers:
        raise AllProvidersFailed(
            ["No model provider is configured; add at least one API key."]
        )

    failures = []
    request_body = {
        "messages": messages,
        "temperature": temperature,
        "max_tokens": MAX_COMPLETION_TOKENS,
        "stream": False,
    }

    for provider in providers:
        try:
            response = requests.post(
                provider.endpoint,
                headers=_headers(provider),
                json={**request_body, "model": provider.model},
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
        except requests.RequestException as exc:
            failures.append(
                f"{provider.name}: connection failed ({type(exc).__name__})"
            )
            continue

        if response.status_code >= 400:
            failures.append(
                f"{provider.name}: {_failure_reason(response.status_code)}"
            )
            continue

        try:
            text = _extract_text(response.json())
        except ValueError:
            text = None
        if text is None:
            failures.append(f"{provider.name}: returned no usable text")
            continue

        return ModelResponse(
            text=text,
            provider_name=provider.name,
            model=provider.model,
            fallback_errors=tuple(failures),
        )

    raise AllProvidersFailed(failures)
