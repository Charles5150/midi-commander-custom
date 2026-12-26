"""The graphs of an Element session, for the pedal's preset names.

Element, Kushview's plugin host, saves a session, ``Name.els``, as XML: a
``Session`` whose ``graphs`` holds a node for each graph, with its ``name``
and, when it has one, its ``midiProgram``, from 0 where Element's window
shows it from 1. Only reading: the session is left as it is.
"""

import xml.etree.ElementTree as ElementTree

from lib.mainstageConcert import Patch


def _program(value):
    """The graph's MIDI Program from 0, None without one, which is -1."""
    try:
        program = int(float(value))
    except (TypeError, ValueError, OverflowError):
        return None
    return program if program >= 0 else None


def session_graphs(path: str) -> list:
    """Every graph of the session in its order, as mainstageConcert's Patch:
    its name and its Program Change, None without one."""
    try:
        root = ElementTree.parse(path).getroot()
    except (ElementTree.ParseError, UnicodeDecodeError, ValueError) as e:
        raise ValueError(f"{path}: not an Element session, or a damaged one ({e})") from None
    if root.tag.lower() != "session":       # lower case in the oldest
        raise ValueError(f"{path}: not an Element session (.els)")
    return [Patch(g.get("name") or "Graph", _program(g.get("midiProgram")), None, None)
            for g in root.iterfind("graphs/*")]
