"""P-10 undo/redo stack foundation: 30-step depth and file snapshot semantics."""
from __future__ import annotations

import pytest

from pdf_toolbox.execution.undo import Command, FileSnapshot, UndoStack, capture_before, make_file_command


def test_undo_redo_command_sequence():
    stack = UndoStack(max_depth=30)
    state = []

    for i in range(30):
        stack.execute(
            Command(
                label=f"step-{i}",
                do=lambda v=i: state.append(v),
                undo=lambda v=i: state.remove(v),
            )
        )
    assert state == list(range(30))
    assert stack.undo_labels[-1] == "step-29"
    for _ in range(30):
        stack.undo()
    assert state == []
    assert not stack.can_undo
    for _ in range(30):
        stack.redo()
    assert state == list(range(30))
    assert not stack.can_redo


def test_max_depth_drops_oldest_and_new_action_clears_redo():
    stack = UndoStack(max_depth=3)
    for i in range(5):
        stack.execute(Command(f"c{i}", lambda: None, lambda: None))
    assert stack.undo_labels == ["c2", "c3", "c4"]
    stack.undo()
    assert stack.redo_labels == ["c4"]
    stack.execute(Command("new", lambda: None, lambda: None))
    assert not stack.can_redo
    assert stack.undo_labels == ["c2", "c3", "new"]


def test_file_snapshot_undo_and_redo(tmp_path):
    target = tmp_path / "doc.pdf"
    target.write_bytes(b"ORIGINAL")
    before = capture_before([target])
    assert before[0].before == b"ORIGINAL"
    cmd = make_file_command("replace-doc", [FileSnapshot(target, b"ORIGINAL", b"MODIFIED")])
    stack = UndoStack()
    stack.execute(cmd)
    assert target.read_bytes() == b"MODIFIED"
    assert stack.undo() == "replace-doc"
    assert target.read_bytes() == b"ORIGINAL"
    assert stack.redo() == "replace-doc"
    assert target.read_bytes() == b"MODIFIED"


def test_empty_stack_raises():
    stack = UndoStack()
    with pytest.raises(IndexError):
        stack.undo()
    with pytest.raises(IndexError):
        stack.redo()
