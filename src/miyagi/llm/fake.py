"""A provider for tests: canned answers and scripted failures, in order."""

from dataclasses import dataclass, field

from miyagi.llm.provider import Message, Schema


@dataclass(frozen=True)
class Call:
    """What the fake was asked."""

    system: str
    messages: list[Message]
    schema: Schema


@dataclass
class FakeProvider:
    """Answers with the next item of `script`, raising it if it is an exception."""

    script: list[dict[str, object] | Exception]
    model: str = "fake-model"
    label: str = "fake fake-model"
    calls: list[Call] = field(default_factory=list)

    def complete(
        self, *, system: str, messages: list[Message], schema: Schema
    ) -> dict[str, object]:
        """The next scripted answer."""
        self.calls.append(Call(system=system, messages=list(messages), schema=schema))
        assert self.script, "FakeProvider called more often than scripted"
        answer = self.script.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer
