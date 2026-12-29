"""Hard-constraint filtering plus deterministic engine ranking."""
from __future__ import annotations

import platform
from typing import Iterable, Sequence

from pdf_toolbox.engines.contracts import EngineAdapter


class EngineRouter:
    def __init__(self, adapters: Sequence[EngineAdapter]) -> None:
        self.adapters = list(adapters)

    def select(self, operation: str, offline: bool = True) -> EngineAdapter:
        current_platform = platform.system()
        eligible: list[tuple[tuple, EngineAdapter]] = []
        for adapter in self.adapters:
            caps = adapter.get_capabilities()
            if operation not in caps.operations:
                continue
            if current_platform not in caps.platforms:
                continue
            if offline and caps.needs_network:
                continue
            rank = (
                0 if caps.license_policy_id.startswith("TierA") else 1,
                caps.engine_id,
            )
            eligible.append((rank, adapter))
        if not eligible:
            raise RuntimeError(f"no eligible engine for operation {operation!r}")
        eligible.sort(key=lambda item: item[0])
        return eligible[0][1]

    def list_adapters(self) -> Iterable[EngineAdapter]:
        return tuple(self.adapters)
