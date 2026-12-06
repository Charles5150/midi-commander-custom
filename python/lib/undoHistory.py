"""Undo and redo (#210): the configuration after each change, as text, the
newest LIMIT kept. As web/undo.js does in the browser."""

LIMIT = 100


class Undo:
    def __init__(self):
        self.reset(None)

    def reset(self, snap):
        """A configuration opened: nothing to undo or redo."""
        self.past, self.future, self.current = [], [], snap

    def note(self, snap) -> bool:
        """The configuration after a change; False when it is the same."""
        if snap == self.current:
            return False
        if self.current is not None:
            self.past.append(self.current)
        del self.past[:-LIMIT]
        self.current = snap
        self.future = []
        return True

    @property
    def can_undo(self):
        return bool(self.past)

    @property
    def can_redo(self):
        return bool(self.future)

    def undo(self):
        """The configuration to go back to, or None."""
        if not self.past:
            return None
        self.future.append(self.current)
        self.current = self.past.pop()
        return self.current

    def redo(self):
        if not self.future:
            return None
        self.past.append(self.current)
        self.current = self.future.pop()
        return self.current
