"""Which provider does which job, from the instance's `.miyagi/settings.toml`.

```toml
[complete]
kind = "anthropic"            # or "openai-compatible"
model = "claude-opus-5-5"
key_env = "ANTHROPIC_API_KEY" # the variable holding the key; never the key
timeout = 120                 # seconds

[hint]
kind = "openai-compatible"
model = "mlx-community/Qwen3-8B-4bit"
base_url = "http://127.0.0.1:8080/v1"
```
"""

import tomllib
from collections.abc import Callable, Mapping
from dataclasses import dataclass

import httpx2

from miyagi import MiyagiError
from miyagi.instance import Instance
from miyagi.llm.anthropic import AnthropicProvider
from miyagi.llm.openai_compat import OpenAICompatibleProvider
from miyagi.llm.provider import Provider

# Jobs and their default timeouts, in seconds.
JOBS = {"complete": 120, "hint": 20}
KINDS = ("anthropic", "openai-compatible")
DEFAULT_KEY_ENV = {"anthropic": "ANTHROPIC_API_KEY"}
SETTINGS = ".miyagi/settings.toml"
CHECK_SCHEMA = {
    "type": "object",
    "properties": {"ok": {"type": "boolean"}},
    "required": ["ok"],
    "additionalProperties": False,
}


@dataclass(frozen=True)
class ProviderSettings:
    """One job's provider."""

    job: str
    kind: str
    model: str
    base_url: str | None
    key_env: str | None
    timeout_s: float

    def describe(self) -> str:
        """`openai-compatible qwen at http://…`."""
        return f"{self.kind} {self.model}" + (f" at {self.base_url}" if self.base_url else "")


@dataclass(frozen=True)
class JobCheck:
    """How one job's provider answered a minimal request."""

    job: str
    provider: str | None
    ok: bool
    message: str


def settings_for(instance: Instance, job: str) -> ProviderSettings:
    """The provider settings for `job`; refuse when it has none or they are invalid."""
    path = instance.root / SETTINGS
    try:
        data = tomllib.loads(path.read_text()) if path.exists() else {}
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise MiyagiError(f"{SETTINGS} is unreadable: {error}") from None
    section = data.get(job)
    if not isinstance(section, dict):
        raise MiyagiError(
            f"no provider is configured for `{job}`; add one to {SETTINGS}, for example\n\n"
            f'[{job}]\nkind = "anthropic"\nmodel = "claude-opus-5-5"\n\n'
            "or a local OpenAI-compatible server:\n\n"
            f'[{job}]\nkind = "openai-compatible"\nmodel = "<model>"\n'
            'base_url = "http://127.0.0.1:8080/v1"'
        )
    return _parse(job, section)


def _parse(job: str, section: dict[str, object]) -> ProviderSettings:
    def refuse(problem: str) -> MiyagiError:
        return MiyagiError(f"{SETTINGS} [{job}]: {problem}")

    kind = section.get("kind")
    if not isinstance(kind, str) or kind not in KINDS:
        raise refuse(f"kind must be one of {', '.join(KINDS)}")
    model = section.get("model")
    if not isinstance(model, str) or not model:
        raise refuse("needs a model")
    base_url = section.get("base_url")
    if kind == "openai-compatible" and (not isinstance(base_url, str) or not base_url):
        raise refuse("needs a base_url, like http://127.0.0.1:8080/v1")
    timeout = section.get("timeout", JOBS[job])
    if isinstance(timeout, bool) or not isinstance(timeout, int | float) or timeout <= 0:
        raise refuse("timeout must be a number of seconds above 0")
    if any("key" in name and name != "key_env" for name in section):
        raise refuse("never put a key in the instance; name its variable with key_env")
    key_env = section.get("key_env", DEFAULT_KEY_ENV.get(kind))
    return ProviderSettings(
        job=job,
        kind=kind,
        model=model,
        base_url=base_url if isinstance(base_url, str) else None,
        key_env=key_env if isinstance(key_env, str) else None,
        timeout_s=timeout,
    )


def make_provider(
    settings: ProviderSettings,
    *,
    env: Mapping[str, str],
    transport: httpx2.BaseTransport | None = None,
    log: Callable[[str], None] | None = None,
) -> Provider:
    """The provider the settings describe, with its key from `env`; sends nothing."""
    key = None
    if settings.key_env is not None:
        key = env.get(settings.key_env)
        if not key:
            raise MiyagiError(
                f"{settings.key_env} is not set: the `{settings.job}` provider "
                f"({settings.describe()}) reads its API key from it"
            )
    if settings.kind == "anthropic":
        assert key is not None  # anthropic always has a key_env
        return AnthropicProvider(
            model=settings.model,
            api_key=key,
            timeout_s=settings.timeout_s,
            transport=transport,
            log=log,
        )
    assert settings.base_url is not None  # checked when parsed
    return OpenAICompatibleProvider(
        model=settings.model,
        base_url=settings.base_url,
        api_key=key,
        timeout_s=settings.timeout_s,
        transport=transport,
        log=log,
    )


def check_jobs(
    instance: Instance,
    *,
    env: Mapping[str, str],
    transport: httpx2.BaseTransport | None = None,
) -> list[JobCheck]:
    """Each job's provider, and whether a minimal request to it succeeds."""
    results = []
    for job in JOBS:
        described = None
        try:
            settings = settings_for(instance, job)
            described = settings.describe()
            make_provider(settings, env=env, transport=transport).complete(
                system="You check that a connection works.",
                messages=[{"role": "user", "content": 'Answer with {"ok": true}.'}],
                schema=CHECK_SCHEMA,
            )
        except MiyagiError as error:
            results.append(JobCheck(job, described, ok=False, message=str(error).splitlines()[0]))
        else:
            results.append(JobCheck(job, described, ok=True, message="working"))
    return results
