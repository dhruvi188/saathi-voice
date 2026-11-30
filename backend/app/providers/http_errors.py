import httpx

from app.core.errors import (
    InvalidInputError,
    ProviderAuthError,
    ProviderBusyError,
    ProviderUnavailableError,
)

AUTH_CODES = {"invalid_api_key_error", "authentication_error", "invalid_api_key", "API_KEY_INVALID"}
QUOTA_CODES = {"rate_limit_exceeded_error", "insufficient_quota_error", "rate_limit_exceeded", "insufficient_quota"}


def raise_for_provider_error(response: httpx.Response, service: str, fallback: str, key_name: str) -> None:
    if response.status_code < 400:
        return
    code = _error_code(response)
    if response.status_code in (401, 403) or code in AUTH_CODES or "api key" in response.text.lower():
        raise ProviderAuthError(f"{service} key is invalid. Check {key_name} in .env.")
    if response.status_code in (402, 429) or code in QUOTA_CODES:
        raise ProviderBusyError(f"{service} is busy or out of quota. Please try again in a minute.")
    if response.status_code in (400, 413, 422):
        raise InvalidInputError(fallback)
    raise ProviderUnavailableError(f"{service} had a problem. {fallback}")


def _error_code(response: httpx.Response) -> str | None:
    try:
        body = response.json()
    except ValueError:
        return None
    error = body.get("error") if isinstance(body, dict) else None
    if isinstance(error, list) and error:
        error = error[0]
    if not isinstance(error, dict):
        return None
    code = error.get("code") or error.get("status") or error.get("type")
    return str(code) if code is not None else None
