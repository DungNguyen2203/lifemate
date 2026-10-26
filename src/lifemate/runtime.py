"""Adapter for the separately downloaded, unmodified split-specific SDK."""
from __future__ import annotations

import importlib
import sys
from pathlib import Path

from .contracts import Environment
from .data import Dataset, require_safe_path


class _EnvironmentView:
    """Expose only the API the agent needs, not full-state/debug shortcuts.

    This is an integration boundary, not a sandbox against hostile Python code.
    """
    def __init__(self, session):
        self._session = session

    def validate(self, name: str, arguments: dict) -> dict:
        return self._session.validate(name, arguments)

    def call(self, name: str, arguments: dict) -> dict:
        return self._session.call(name, arguments)

    def get_tool_calls(self) -> list[dict]:
        return self._session.get_tool_calls()

    def get_state_hash(self) -> str:
        return self._session.get_state_hash()


class ToolEnvFactory:
    """Keep one factory per run; refuses reset of an already opened sample.

    Use a fresh process for another split. Do not create additional factories
    to retry the same sample or search alternate trajectories.
    """
    def __init__(self, dataset: Dataset):
        self.dataset = dataset
        self._created: set[str] = set()

    def __call__(self, sample_id: str) -> Environment:
        if (not isinstance(sample_id, str) or not sample_id or sample_id in (".", "..")
                or any(c in sample_id for c in "/\\:")):
            raise ValueError("invalid sample ID for SDK")
        if sample_id in self._created:
            raise RuntimeError("sample environment already created; do not reset it")
        sdk = require_safe_path(self.dataset.folder / "zaic_tools")
        if not sdk.is_relative_to(self.dataset.folder) or not (sdk / "__init__.py").is_file():
            raise ValueError("split SDK is missing; download the official data package")
        for name, module in list(sys.modules.items()):
            if name == "zaic_tools" or name.startswith("zaic_tools."):
                origin = getattr(module, "__file__", None)
                if origin is None or not Path(origin).resolve().is_relative_to(sdk):
                    raise RuntimeError("another SDK is cached; start a fresh process for this split")
        old_path = sys.path[:]
        old_bytecode = sys.dont_write_bytecode
        try:
            sys.path.insert(0, str(self.dataset.folder))
            sys.dont_write_bytecode = True
            module = importlib.import_module("zaic_tools")
        finally:
            sys.path[:] = old_path
            sys.dont_write_bytecode = old_bytecode
        if Path(module.__file__).resolve() != sdk / "__init__.py":
            raise RuntimeError("unexpected SDK import origin; start a fresh process")
        # Mark before invoking: even a failed constructor must not be retried here.
        self._created.add(sample_id)
        session = module.ToolEnv(self.dataset.split, sample_id, root=self.dataset.root)
        return _EnvironmentView(session)
