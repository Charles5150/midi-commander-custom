"""Undo and redo's steps (#210), as lib/undoHistory.py keeps them."""

from lib.undoHistory import LIMIT, Undo


def test_undo_and_redo_go_back_and_forth():
    u = Undo()
    u.reset("a")
    assert not u.can_undo
    assert u.note("a") is False             # the same configuration is no change
    u.note("b")
    u.note("c")
    assert u.undo() == "b"
    assert u.undo() == "a"
    assert u.undo() is None
    assert u.redo() == "b"
    assert u.can_redo
    u.note("d")
    assert not u.can_redo                    # a new change drops what could be redone
    assert u.undo() == "b"


def test_only_the_newest_changes_are_kept():
    u = Undo()
    u.reset("0")
    for i in range(1, LIMIT + 11):
        u.note(str(i))
    steps = []
    while (s := u.undo()) is not None:
        steps.append(s)
    assert len(steps) == LIMIT
    assert steps[-1] == "10"


def test_opening_another_configuration_forgets_the_changes():
    u = Undo()
    u.reset("a")
    u.note("b")
    u.reset("x")
    assert not u.can_undo and u.current == "x"
