"""OBS Studio and the pedal, both ways (OBS_Bridge.py, #226).

OBS Studio 28 and later has obs-websocket 5 built in (Tools > WebSocket Server
Settings): JSON over a WebSocket, by default on port 4455. The bridge turns
the CCs the OBS template's buttons send into its requests, and its events
into CCs back to the pedal, which LED_Feedback lights the buttons with, and
the scene's name on the display.

ObsBridge knows no socket and no port, so a test can drive it message by
message; WebSocket is a client small enough to need nothing beyond Python.
Protocol: https://github.com/obsproject/obs-websocket/blob/master/docs/generated/protocol.md
"""
import base64
import hashlib
import json
import os
import select
import socket
import struct

from lib.midiDevice import text_sysex

# The template's CCs (make_obs_template.py builds it from these)
RECORD, STREAM, MIC, SAVE_REPLAY, REPLAY, VIRTUAL_CAM, PAUSE, DESKTOP = range(21, 29)
FIRST_SCENE = 30
SCENES = 8                  # CCs 30 to 37: the first eight scenes, top first as OBS lists them

# A toggle's CC and the requests that switch it on and off
TOGGLES = {
    RECORD: ("StartRecord", "StopRecord"),
    STREAM: ("StartStream", "StopStream"),
    PAUSE: ("PauseRecord", "ResumeRecord"),
    REPLAY: ("StartReplayBuffer", "StopReplayBuffer"),
    VIRTUAL_CAM: ("StartVirtualCam", "StopVirtualCam"),
}
# What tells each one's state, on connecting
STATUS = {
    RECORD: "GetRecordStatus",
    STREAM: "GetStreamStatus",
    REPLAY: "GetReplayBufferStatus",
    VIRTUAL_CAM: "GetVirtualCamStatus",
}
OUTPUT_EVENTS = {
    "StreamStateChanged": STREAM,
    "ReplayBufferStateChanged": REPLAY,
    "VirtualcamStateChanged": VIRTUAL_CAM,
}

ON, OFF = 127, 0

# Events of the scenes, inputs and outputs: obs-websocket's EventSubscription bits
SUBSCRIPTIONS = (1 << 2) | (1 << 3) | (1 << 6)
RPC_VERSION = 1


def authentication(password: str, salt: str, challenge: str) -> str:
    """The Identify message's authentication string, as obs-websocket asks it."""
    secret = base64.b64encode(hashlib.sha256((password + salt).encode()).digest()).decode()
    return base64.b64encode(hashlib.sha256((secret + challenge).encode()).digest()).decode()


def identify(hello: dict, password: str = "") -> dict:
    """The Identify message (op 1) for the server's Hello (op 0).
    Raises ValueError when OBS asks for a password and none was given."""
    data = {"rpcVersion": RPC_VERSION, "eventSubscriptions": SUBSCRIPTIONS}
    auth = hello.get("authentication")
    if auth:
        if not password:
            raise ValueError("OBS asks for a password: give it with --password, as in "
                             "Tools > WebSocket Server Settings > Show Connect Info")
        data["authentication"] = authentication(password, auth["salt"], auth["challenge"])
    return {"op": 1, "d": data}


def cc(channel: int, number: int, value: int) -> list:
    return [0xB0 | (channel - 1), number, value]


class ObsBridge:
    """What goes each way. from_pedal returns (requests, midi): requests as
    (requestType, requestData) for OBS, midi as lists of bytes for the pedal;
    from_obs returns midi. `notes` collects what is worth printing."""

    def __init__(self, channel: int = 1, mic: str = "Mic/Aux", desktop: str = "Desktop Audio",
                 place: str = "info", scenes=None):
        if not 1 <= channel <= 16:
            raise ValueError("the channel is 1 to 16")
        self.channel = channel
        self.inputs = {MIC: mic, DESKTOP: desktop}
        self.place = place
        self.chosen = list(scenes or [])[:SCENES]   # scene names for the buttons, or OBS's first eight
        self.scenes = []            # OBS's scenes, top first, as its Scenes dock lists them
        self.current = None         # the program scene
        self.state = {}             # CC: on, as the pedal was last told
        self.before = {}            # CC: on, before a press OBS has yet to answer
        self.notes = []

    # --- the scenes the buttons pick -------------------------------------
    def button_scenes(self) -> list:
        return self.chosen or self.scenes[:SCENES]

    def set_scene_list(self, scenes: list):
        """obs-websocket's scenes, sceneIndex 0 at the bottom of the dock."""
        ordered = sorted(scenes, key=lambda s: s.get("sceneIndex", 0), reverse=True)
        self.scenes = [s["sceneName"] for s in ordered]

    def _scene_midi(self) -> list:
        """A CC for each scene button: 127 for the program scene, 0 for the rest."""
        names = self.button_scenes()
        out = []
        for i in range(SCENES):
            on = i < len(names) and names[i] == self.current
            out += self._set(FIRST_SCENE + i, on, force=True)
        return out

    def _show_scene(self) -> list:
        return [text_sysex(self.current or "", self.place, "always")]

    # --- the pedal's LEDs ------------------------------------------------
    def _set(self, number: int, on: bool, force: bool = False) -> list:
        """The CC that puts a button's LED where OBS is; nothing when the pedal knows."""
        if not force and self.state.get(number) == on:
            return []
        self.state[number] = on
        return [cc(self.channel, number, ON if on else OFF)]

    def _resend(self, number: int) -> list:
        """A press OBS did not follow: the LED back to what OBS has."""
        if FIRST_SCENE <= number < FIRST_SCENE + SCENES:
            return self._scene_midi()
        if number in self.state:
            return self._set(number, self.state[number], force=True)
        return []

    def start(self) -> list:
        """The requests that tell OBS's state, on connecting."""
        requests = [("GetSceneList", {})]
        requests += [(STATUS[n], {}) for n in (RECORD, STREAM, REPLAY, VIRTUAL_CAM)]
        requests += [("GetInputMute", {"inputName": name}) for name in self.inputs.values()]
        return requests

    def stop(self) -> list:
        """For the pedal on the way out: LEDs dark, the display its own again."""
        out = [cc(self.channel, n, OFF) for n, on in sorted(self.state.items()) if on]
        self.state = {}
        return out + [text_sysex("", self.place, "always")]

    # --- from the pedal --------------------------------------------------
    def from_pedal(self, msg) -> tuple:
        msg = list(msg)
        if len(msg) != 3 or msg[0] != 0xB0 | (self.channel - 1):
            return [], []
        number, value = msg[1], msg[2]
        on = value >= 64
        if FIRST_SCENE <= number < FIRST_SCENE + SCENES:
            names = self.button_scenes()
            i = number - FIRST_SCENE
            if not on:
                return [], []       # its group switching it off: OBS's event says where it is
            if i >= len(names):
                self.notes.append(f"no scene {i + 1} in OBS")
                return [], self._scene_midi()      # the program scene's button lit again
            return [("SetCurrentProgramScene", {"sceneName": names[i]})], []
        if number in TOGGLES or number in self.inputs:
            # The pedal's toggle has moved already; back to before if OBS says no
            self.before[number] = self.state.get(number, False)
            self.state[number] = on
        if number in TOGGLES:
            return [(TOGGLES[number][0 if on else 1], {})], []
        if number in self.inputs:
            return [("SetInputMute", {"inputName": self.inputs[number], "inputMuted": on})], []
        if number == SAVE_REPLAY and on:
            return [("SaveReplayBuffer", {})], []
        return [], []

    # --- from OBS --------------------------------------------------------
    def response(self, request: str, data: dict, ok: bool, comment: str = "", sent: dict = None) -> list:
        """The MIDI for a request's answer; `sent`, the request's own data."""
        data = data or {}
        if not ok:
            self.notes.append(f"{request}: {comment or 'OBS said no'}")
            number = next((n for n, pair in TOGGLES.items() if request in pair), None)
            if request == "SetInputMute":
                number = self._input_number((sent or {}).get("inputName"))
            if number is not None:
                self.state[number] = self.before.pop(number, False)
                return self._resend(number)
            if request == "SetCurrentProgramScene":
                return self._scene_midi()
            return []
        if request == "GetSceneList":
            self.set_scene_list(data.get("scenes", []))
            self.current = data.get("currentProgramSceneName")
            return self._scene_midi() + self._show_scene()
        if request == "GetRecordStatus":
            return (self._set(RECORD, bool(data.get("outputActive")))
                    + self._set(PAUSE, bool(data.get("outputPaused"))))
        for number, status in STATUS.items():
            if request == status:
                return self._set(number, bool(data.get("outputActive")))
        if request == "GetInputMute":
            number = self._input_number((sent or {}).get("inputName"))
            if number is not None:
                return self._set(number, bool(data.get("inputMuted")))
        return []

    def _input_number(self, name):
        for number, input_name in self.inputs.items():
            if input_name == name:
                return number
        return None

    def event(self, kind: str, data: dict) -> list:
        """The MIDI for one of OBS's events."""
        data = data or {}
        if kind == "CurrentProgramSceneChanged":
            self.current = data.get("sceneName")
            return self._scene_midi() + self._show_scene()
        if kind == "SceneListChanged":
            self.set_scene_list(data.get("scenes", []))
            return self._scene_midi()
        if kind == "SceneNameChanged":
            old, new = data.get("oldSceneName"), data.get("sceneName")
            self.scenes = [new if s == old else s for s in self.scenes]
            self.chosen = [new if s == old else s for s in self.chosen]
            if self.current == data.get("oldSceneName"):
                self.current = data.get("sceneName")
                return self._scene_midi() + self._show_scene()
            return self._scene_midi()
        if kind == "InputMuteStateChanged":
            number = self._input_number(data.get("inputName"))
            if number is not None:
                return self._set(number, bool(data.get("inputMuted")), force=True)
            return []
        if kind == "InputNameChanged":
            number = self._input_number(data.get("oldInputName"))
            if number is not None:
                self.inputs[number] = data.get("inputName")
            return []
        if kind == "RecordStateChanged":
            state = data.get("outputState", "")
            if state.endswith("_PAUSED"):
                return self._set(PAUSE, True, force=True)
            if state.endswith("_RESUMED"):
                return self._set(PAUSE, False, force=True)
            if state.endswith(("_STARTING", "_STOPPING")):
                return []
            active = bool(data.get("outputActive"))
            return self._set(RECORD, active, force=True) + (self._set(PAUSE, False) if not active else [])
        if kind in OUTPUT_EVENTS:
            if data.get("outputState", "").endswith(("_STARTING", "_STOPPING")):
                return []
            return self._set(OUTPUT_EVENTS[kind], bool(data.get("outputActive")), force=True)
        if kind == "ReplayBufferSaved":
            return [text_sysex("Replay saved", self.place, "moment")]
        return []

    def from_obs(self, message: dict, sent: dict) -> list:
        """The MIDI for a message from OBS after Identified: an event (op 5) or
        a request's response (op 7). `sent`, {requestId: (type, data)}."""
        op, d = message.get("op"), message.get("d", {})
        if op == 5:
            return self.event(d.get("eventType", ""), d.get("eventData"))
        if op == 7:
            status = d.get("requestStatus", {})
            request = sent.pop(d.get("requestId"), (d.get("requestType", ""), {}))
            return self.response(d.get("requestType", request[0]), d.get("responseData"),
                                 bool(status.get("result")), status.get("comment", ""), request[1])
        return []


# --- a WebSocket client, text frames only, as obs-websocket's JSON needs --------
GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
TEXT, CLOSE, PING, PONG, CONTINUATION = 0x1, 0x8, 0x9, 0xA, 0x0


AUTHENTICATION_FAILED = 4009     # obs-websocket's close code for a wrong password


class Closed(Exception):
    """The other side closed the connection; `code`, the close code it gave, or None."""

    def __init__(self, code=None):
        super().__init__(code)
        self.code = code


def frame(opcode: int, payload: bytes, mask: bytes = None) -> bytes:
    """One final frame; masked as a client's must be when `mask` is given."""
    head = bytes([0x80 | opcode])
    bit = 0x80 if mask else 0
    n = len(payload)
    if n < 126:
        head += bytes([bit | n])
    elif n < 1 << 16:
        head += bytes([bit | 126]) + struct.pack(">H", n)
    else:
        head += bytes([bit | 127]) + struct.pack(">Q", n)
    if mask:
        payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        head += mask
    return head + payload


def parse(buffer: bytearray):
    """(fin, opcode, payload) for the first whole frame in `buffer`, taken out
    of it, or None when it has not all arrived."""
    if len(buffer) < 2:
        return None
    fin, opcode = buffer[0] & 0x80, buffer[0] & 0x0F
    masked, n = buffer[1] & 0x80, buffer[1] & 0x7F
    at = 2
    if n == 126:
        if len(buffer) < 4:
            return None
        n, at = struct.unpack(">H", buffer[2:4])[0], 4
    elif n == 127:
        if len(buffer) < 10:
            return None
        n, at = struct.unpack(">Q", buffer[2:10])[0], 10
    mask = b""
    if masked:
        if len(buffer) < at + 4:
            return None
        mask, at = bytes(buffer[at:at + 4]), at + 4
    if len(buffer) < at + n:
        return None
    payload = bytes(buffer[at:at + n])
    del buffer[:at + n]
    if mask:
        payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
    return bool(fin), opcode, payload


class WebSocket:
    def __init__(self, sock):
        self.sock = sock
        self.buffer = bytearray()
        self.parts = []             # a fragmented message's frames so far

    @classmethod
    def connect(cls, host: str, port: int, timeout: float = 3.0, protocol: str = "obswebsocket.json"):
        sock = socket.create_connection((host, port), timeout=timeout)
        try:
            key = base64.b64encode(os.urandom(16)).decode()
            sock.sendall((f"GET / HTTP/1.1\r\nHost: {host}:{port}\r\nUpgrade: websocket\r\n"
                          f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\n"
                          f"Sec-WebSocket-Version: 13\r\nSec-WebSocket-Protocol: {protocol}\r\n\r\n").encode())
            reply = b""
            while b"\r\n\r\n" not in reply:
                chunk = sock.recv(4096)
                if not chunk:
                    raise ConnectionError("the server closed the connection")
                reply += chunk
            head, rest = reply.split(b"\r\n\r\n", 1)
            lines = head.decode("latin-1").split("\r\n")
            if " 101 " not in lines[0] + " ":
                raise ConnectionError(f"not a WebSocket server: {lines[0]}")
            headers = {k.strip().lower(): v.strip() for k, v in (ln.split(":", 1) for ln in lines[1:] if ":" in ln)}
            accept = base64.b64encode(hashlib.sha1((key + GUID).encode()).digest()).decode()
            if headers.get("sec-websocket-accept") != accept:
                raise ConnectionError("the server's handshake does not match")
        except BaseException:
            sock.close()
            raise
        ws = cls(sock)
        ws.buffer += rest
        return ws

    def send(self, message: dict):
        self.sock.sendall(frame(TEXT, json.dumps(message).encode(), os.urandom(4)))

    def poll(self, timeout: float = 0.0) -> list:
        """The whole messages that have arrived, as dicts, waiting up to
        `timeout` seconds for the first. Raises Closed when the server closes."""
        out = self._messages()
        if out:
            return out
        readable, _, _ = select.select([self.sock], [], [], timeout)
        if readable:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise Closed()
            self.buffer += chunk
        return self._messages()

    def _messages(self) -> list:
        out = []
        while True:
            found = parse(self.buffer)
            if found is None:
                return out
            fin, opcode, payload = found
            if opcode == CLOSE:
                code = struct.unpack(">H", payload[:2])[0] if len(payload) >= 2 else None
                try:
                    self.sock.sendall(frame(CLOSE, payload[:2], os.urandom(4)))
                except OSError:
                    pass
                raise Closed(code)
            if opcode == PING:
                self.sock.sendall(frame(PONG, payload, os.urandom(4)))
                continue
            if opcode == PONG:
                continue
            self.parts.append(payload)
            if fin:
                text = b"".join(self.parts).decode("utf-8")
                self.parts = []
                out.append(json.loads(text))

    def close(self):
        try:
            self.sock.sendall(frame(CLOSE, struct.pack(">H", 1000), os.urandom(4)))
        except OSError:
            pass
        self.sock.close()
