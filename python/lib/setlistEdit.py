"""The songs of a setlist, moved about (#256).

A setlist is its positions, a bank in each and `empty` where there is none;
each function gives a new list of the same length. web/setlist.js does the
same in the browser.
"""


def last(banks: list, empty="") -> int:
    """The place of the last song, -1 with none."""
    return max((i for i, b in enumerate(banks) if b != empty), default=-1)


def move(banks: list, src: int, dst: int) -> list:
    """The song at src goes to dst, and those between close up."""
    out = list(banks)
    out.insert(dst, out.pop(src))
    return out


def insert(banks: list, i: int, empty=""):
    """An empty position at i for a song to come. The songs from there on go
    one down, as far as the next empty position; None when there is none left."""
    if empty not in banks[i:]:
        return None
    return move(banks, banks.index(empty, i), i)


def remove(banks: list, i: int, empty="") -> list:
    """Position i out, and the songs after it one up."""
    return banks[:i] + banks[i + 1:] + [empty]


def can(banks: list, i: int, empty="") -> dict:
    """What can be done at position i."""
    end, song = last(banks, empty), banks[i] != empty
    return {"up": song and i > 0, "down": song and i < end,
            "insert": song and empty in banks[i:], "remove": i <= end}
