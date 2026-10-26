"""Small plugin boundaries shared by the two contributors."""
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Protocol


@dataclass(frozen=True)
class Sample:
    id: str
    audio: Path
    context: dict
    history: list[dict]


@dataclass(frozen=True)
class ToolCall:
    name: str
    arguments: dict


@dataclass(frozen=True)
class Request:
    sample_id: str
    text: str
    context: dict
    history: list[dict]


@dataclass(frozen=True)
class Observation:
    call: ToolCall
    result: dict
    executed: bool


class Transcriber(Protocol):
    def transcribe(self, audio: Path) -> str:
        """Offline ASR for both latest and history user audio."""
        ...


class Planner(Protocol):
    def next_call(self, request: Request, tools: list[dict],
                  observations: list[Observation]) -> ToolCall | None:
        """Return one next call, or None to stop; observations are ordered."""
        ...


class Environment(Protocol):
    def validate(self, name: str, arguments: dict) -> dict: ...
    def call(self, name: str, arguments: dict) -> dict: ...
    def get_tool_calls(self) -> list[dict]: ...
    def get_state_hash(self) -> str: ...


EnvironmentFactory = Callable[[str], Environment]
