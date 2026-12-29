"""Command-pattern undo/redo stack (P-10 foundation).

M0 provides the reusable in-memory stack and a file-snapshot command factory.
Persistent cross-session history and UI wiring arrive with the TaskStore in M1.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable


@dataclass(frozen=True)
class Command:
    label: str
    do: Callable[[], None]
    undo: Callable[[], None]


@dataclass(frozen=True)
class FileSnapshot:
    path: Path
    before: bytes | None  # None means the file did not exist before
    after: bytes | None


def capture_before(paths: list[Path]) -> list[FileSnapshot]:
    return [FileSnapshot(Path(p), Path(p).read_bytes() if Path(p).exists() else None, None) for p in paths]


def make_file_command(label: str, snapshots: list[FileSnapshot]) -> Command:
    def _apply(use_after: bool) -> None:
        for snap in snapshots:
            data = snap.after if use_after else snap.before
            if data is None:
                snap.path.unlink(missing_ok=True)
            else:
                snap.path.parent.mkdir(parents=True, exist_ok=True)
                snap.path.write_bytes(data)

    return Command(label=label, do=lambda: _apply(True), undo=lambda: _apply(False))


class UndoStack:
    def __init__(self, max_depth: int = 30) -> None:
        if max_depth < 1:
            raise ValueError("max_depth must be >= 1")
        self.max_depth = max_depth
        self._undo: list[Command] = []
        self._redo: list[Command] = []

    @property
    def can_undo(self) -> bool:
        return bool(self._undo)

    @property
    def can_redo(self) -> bool:
        return bool(self._redo)

    @property
    def undo_labels(self) -> list[str]:
        return [c.label for c in self._undo]

    @property
    def redo_labels(self) -> list[str]:
        return [c.label for c in self._redo]

    def execute(self, command: Command) -> None:
        command.do()
        self._undo.append(command)
        if len(self._undo) > self.max_depth:
            self._undo.pop(0)
        self._redo.clear()

    def undo(self) -> str:
        if not self._undo:
            raise IndexError("nothing to undo")
        command = self._undo.pop()
        command.undo()
        self._redo.append(command)
        return command.label

    def redo(self) -> str:
        if not self._redo:
            raise IndexError("nothing to redo")
        command = self._redo.pop()
        command.do()
        self._undo.append(command)
        return command.label
