"""The OBS bridge (lib/obsBridge.py, OBS_Bridge.py, #226): the pedal's CCs as
obs-websocket requests, OBS's events as CCs and text back, and the WebSocket
it talks over, against a stand-in OBS on a local socket."""
import base64
import hashlib
import json
import os
import socket
import sys
import threading
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from lib import obsBridge as ob  # noqa: E402
from lib.configCsv import read_config_csv  # noqa: E402
from lib.midiDevice import text_sysex  # noqa: E402

import OBS_Bridge  # noqa: E402

CH = 0xB0                   # channel 1


def scene_list(*names, current=None):
    """obs-websocket's GetSceneList: the bottom of the dock first, sceneIndex 0."""
    n = len(names)
    scenes = [{"sceneName": name, "sceneIndex": n - 1 - i} for i, name in enumerate(names)]
    return {"currentProgramSceneName": current or names[0], "scenes": list(reversed(scenes))}


def lit(midi, first=ob.FIRST_SCENE):
    """The scene buttons' CCs in `midi`, {button: value}, 1 the first."""
    return {m[1] - first + 1: m[2] for m in midi if m[0] == CH and first <= m[1] < first + ob.SCENES}


class BridgeTest(unittest.TestCase):
    def connected(self, **kw):
        b = ob.ObsBridge(**kw)
        midi = b.response("GetSceneList", scene_list("Cam", "Screen", "BRB", current="Screen"), True)
        return b, midi

    def test_the_scenes_in_the_docks_order(self):
        b, midi = self.connected()
        self.assertEqual(b.scenes, ["Cam", "Screen", "BRB"], "top first, as OBS's Scenes dock")
        self.assertEqual(lit(midi), {1: 0, 2: 127, 3: 0, 4: 0, 5: 0, 6: 0, 7: 0, 8: 0})
        self.assertEqual(midi[-1], text_sysex("Screen", "info", "always"), "its name on the info line")

    def test_a_scene_button_asks_for_its_scene(self):
        b, _ = self.connected()
        self.assertEqual(b.from_pedal([CH, 30, 127]), ([("SetCurrentProgramScene", {"sceneName": "Cam"})], []))
        self.assertEqual(b.from_pedal([CH, 31, 0]), ([], []), "its group switching it off: nothing")
        requests, midi = b.from_pedal([CH, 34, 127])
        self.assertEqual(requests, [])
        self.assertEqual(lit(midi)[2], 127, "no fifth scene: the program scene's button lit again")
        self.assertEqual(lit(midi)[5], 0)
        self.assertIn("no scene 5 in OBS", b.notes)
        self.assertEqual(b.from_pedal([0xB1, 30, 127]), ([], []), "another channel")
        self.assertEqual(b.from_pedal([0xC0, 3]), ([], []))

    def test_scenes_chosen_by_name(self):
        b, _ = self.connected(scenes=["BRB", "Cam"])
        self.assertEqual(b.from_pedal([CH, 30, 127])[0], [("SetCurrentProgramScene", {"sceneName": "BRB"})])
        midi = b.event("CurrentProgramSceneChanged", {"sceneName": "Cam"})
        self.assertEqual(lit(midi), {1: 0, 2: 127, 3: 0, 4: 0, 5: 0, 6: 0, 7: 0, 8: 0})

    def test_a_scene_chosen_by_name_is_renamed(self):
        b, _ = self.connected(scenes=["BRB", "Cam"])
        b.event("SceneNameChanged", {"oldSceneName": "Cam", "sceneName": "Camera"})
        self.assertEqual(b.from_pedal([CH, 31, 127])[0], [("SetCurrentProgramScene", {"sceneName": "Camera"})])
        midi = b.event("CurrentProgramSceneChanged", {"sceneName": "Camera"})
        self.assertEqual(lit(midi)[2], 127)

    def test_obs_switching_scene_lights_its_button(self):
        b, _ = self.connected()
        midi = b.event("CurrentProgramSceneChanged", {"sceneName": "BRB"})
        self.assertEqual(lit(midi)[3], 127)
        self.assertEqual(lit(midi)[2], 0)
        self.assertEqual(midi[-1], text_sysex("BRB", "info", "always"))
        midi = b.event("SceneNameChanged", {"oldSceneName": "BRB", "sceneName": "Be right back"})
        self.assertEqual(midi[-1], text_sysex("Be right back", "info", "always"))
        self.assertEqual(b.scenes[2], "Be right back")
        midi = b.event("SceneListChanged", {"scenes": scene_list("New", "Cam", "Screen", "Be right back")["scenes"]})
        self.assertEqual(lit(midi)[4], 127, "the program scene moved down the dock")

    def test_record_and_stream(self):
        b, _ = self.connected()
        self.assertEqual(b.response("GetRecordStatus", {"outputActive": False, "outputPaused": False}, True),
                         [[CH, ob.RECORD, 0], [CH, ob.PAUSE, 0]])
        self.assertEqual(b.from_pedal([CH, ob.RECORD, 127]), ([("StartRecord", {})], []))
        self.assertEqual(b.event("RecordStateChanged", {"outputActive": False, "outputState": "OBS_WEBSOCKET_OUTPUT_STARTING"}), [])
        self.assertEqual(b.event("RecordStateChanged", {"outputActive": True, "outputState": "OBS_WEBSOCKET_OUTPUT_STARTED"}),
                         [[CH, ob.RECORD, 127]])
        self.assertEqual(b.from_pedal([CH, ob.PAUSE, 127]), ([("PauseRecord", {})], []))
        self.assertEqual(b.event("RecordStateChanged", {"outputActive": True, "outputState": "OBS_WEBSOCKET_OUTPUT_PAUSED"}),
                         [[CH, ob.PAUSE, 127]])
        self.assertEqual(b.event("RecordStateChanged", {"outputActive": False, "outputState": "OBS_WEBSOCKET_OUTPUT_STOPPED"}),
                         [[CH, ob.RECORD, 0], [CH, ob.PAUSE, 0]], "stopped from OBS: REC and PAUS go dark")
        self.assertEqual(b.from_pedal([CH, ob.STREAM, 127]), ([("StartStream", {})], []))
        self.assertEqual(b.from_pedal([CH, ob.STREAM, 0]), ([("StopStream", {})], []))
        self.assertEqual(b.event("StreamStateChanged", {"outputActive": True, "outputState": "OBS_WEBSOCKET_OUTPUT_STARTED"}),
                         [[CH, ob.STREAM, 127]])

    def test_a_press_obs_refuses_puts_the_led_back(self):
        b, _ = self.connected()
        b.response("GetRecordStatus", {"outputActive": True}, True)
        b.from_pedal([CH, ob.RECORD, 0])
        self.assertEqual(b.response("StopRecord", None, False, "busy"), [[CH, ob.RECORD, 127]], "still recording")
        b.from_pedal([CH, ob.VIRTUAL_CAM, 127])
        self.assertEqual(b.response("StartVirtualCam", None, False, "not available"), [[CH, ob.VIRTUAL_CAM, 0]])
        self.assertIn("StartVirtualCam: not available", b.notes)
        self.assertEqual(lit(b.response("SetCurrentProgramScene", None, False))[2], 127)

    def test_mute(self):
        b, _ = self.connected(mic="Mic")
        self.assertEqual(b.response("GetInputMute", {"inputMuted": True}, True, sent={"inputName": "Mic"}),
                         [[CH, ob.MIC, 127]])
        self.assertEqual(b.from_pedal([CH, ob.MIC, 0]),
                         ([("SetInputMute", {"inputName": "Mic", "inputMuted": False})], []))
        self.assertEqual(b.from_pedal([CH, ob.DESKTOP, 127]),
                         ([("SetInputMute", {"inputName": "Desktop Audio", "inputMuted": True})], []))
        self.assertEqual(b.event("InputMuteStateChanged", {"inputName": "Mic", "inputMuted": True}), [[CH, ob.MIC, 127]])
        self.assertEqual(b.event("InputMuteStateChanged", {"inputName": "Other", "inputMuted": True}), [])
        b.event("InputNameChanged", {"oldInputName": "Mic", "inputName": "Voice"})
        self.assertEqual(b.from_pedal([CH, ob.MIC, 127])[0][0][1]["inputName"], "Voice")
        b.from_pedal([CH, ob.DESKTOP, 0])
        self.assertEqual(b.response("SetInputMute", None, False, "no such input", {"inputName": "Desktop Audio"}),
                         [[CH, ob.DESKTOP, 127]])

    def test_the_replay_buffer(self):
        b, _ = self.connected()
        self.assertEqual(b.from_pedal([CH, ob.SAVE_REPLAY, 127]), ([("SaveReplayBuffer", {})], []))
        self.assertEqual(b.event("ReplayBufferSaved", {"savedReplayPath": "/x.mkv"}),
                         [text_sysex("Replay saved", "info", "moment")])
        self.assertEqual(b.from_pedal([CH, ob.REPLAY, 127]), ([("StartReplayBuffer", {})], []))

    def test_on_the_way_out(self):
        b, _ = self.connected()
        b.event("StreamStateChanged", {"outputActive": True})
        self.assertEqual(b.stop(), [[CH, ob.STREAM, 0], [CH, ob.FIRST_SCENE + 1, 0], text_sysex("", "info", "always")])
        self.assertEqual(b.start()[0], ("GetSceneList", {}))

    def test_another_channel(self):
        b = ob.ObsBridge(channel=16)
        self.assertEqual(b.from_pedal([0xBF, ob.STREAM, 127])[0], [("StartStream", {})])
        self.assertEqual(b.event("StreamStateChanged", {"outputActive": True}), [[0xBF, ob.STREAM, 127]])
        with self.assertRaises(ValueError):
            ob.ObsBridge(channel=17)


class TemplateTest(unittest.TestCase):
    def test_the_template_sends_what_the_bridge_reads(self):
        sections = read_config_csv(os.path.join(ROOT, "templates", "OBS.csv"))
        settings = dict(zip(sections["Global_Settings"]["Label"], sections["Global_Settings"]["Value"]))
        self.assertEqual(settings["LED_Feedback"], "Y", "the bridge lights the buttons through it")
        rows = sections["Button_Settings"]
        rows = rows[rows["A_CommandType"] == "CC"]
        sent = {(int(r["Bank_Number"]), r["Button_Identifier"]): int(r["A_Number_(PC/CC/Note)"]) for _, r in rows.iterrows()}
        self.assertEqual([sent[(0, str(i))] for i in range(1, 5)] + [sent[(1, str(i))] for i in range(1, 5)],
                         list(range(ob.FIRST_SCENE, ob.FIRST_SCENE + ob.SCENES)))
        self.assertEqual({sent[(0, b)] for b in "ABCD"} | {sent[(1, b)] for b in "ABCD"},
                         {ob.RECORD, ob.STREAM, ob.MIC, ob.SAVE_REPLAY, ob.PAUSE, ob.REPLAY, ob.VIRTUAL_CAM, ob.DESKTOP})
        bridge = ob.ObsBridge()
        for number in sent.values():
            self.assertNotEqual(bridge.from_pedal([CH, number, 127]), ([], []), number)


class FakeObs(threading.Thread):
    """obs-websocket 5 as far as the bridge needs it, on a local socket."""

    def __init__(self, password=""):
        super().__init__(daemon=True)
        self.password = password
        self.server = socket.socket()
        self.server.bind(("127.0.0.1", 0))
        self.server.listen(1)
        self.port = self.server.getsockname()[1]
        self.requests = []
        self.conn = None
        self.ready = threading.Event()

    def send(self, message, opcode=ob.TEXT):
        payload = message if isinstance(message, bytes) else json.dumps(message).encode()
        if len(payload) > 200:          # in two frames, as a server may
            self.conn.sendall(bytes([opcode]) + ob.frame(opcode, payload[:100])[1:])
            self.conn.sendall(ob.frame(ob.CONTINUATION, payload[100:]))
        else:
            self.conn.sendall(ob.frame(opcode, payload))

    def receive(self, buffer):
        while True:
            found = ob.parse(buffer)
            if found:
                return found
            chunk = self.conn.recv(4096)
            if not chunk:
                return None
            buffer += chunk

    def run(self):
        self.conn, _ = self.server.accept()
        head = b""
        while b"\r\n\r\n" not in head:
            head += self.conn.recv(4096)
        key = next(ln.split(":", 1)[1].strip() for ln in head.decode().split("\r\n")
                   if ln.lower().startswith("sec-websocket-key"))
        accept = base64.b64encode(hashlib.sha1((key + ob.GUID).encode()).digest()).decode()
        self.conn.sendall(f"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                          f"Sec-WebSocket-Accept: {accept}\r\nSec-WebSocket-Protocol: obswebsocket.json\r\n\r\n".encode())
        hello = {"obsWebSocketVersion": "5.5.0", "rpcVersion": 1}
        if self.password:
            hello["authentication"] = {"challenge": "c+h/a==", "salt": "s+a/l=="}
        self.send({"op": 0, "d": hello})
        buffer = bytearray()
        while True:
            found = self.receive(buffer)
            if found is None:
                return
            fin, opcode, payload = found
            if opcode == ob.CLOSE:
                return
            if opcode == ob.PONG:
                self.requests.append(("pong", payload.decode()))
                continue
            m = json.loads(payload)
            if m["op"] == 1:
                expected = ob.authentication(self.password, "s+a/l==", "c+h/a==") if self.password else None
                if m["d"].get("authentication") != expected:
                    self.conn.sendall(ob.frame(ob.CLOSE, (ob.AUTHENTICATION_FAILED).to_bytes(2, "big")))
                    return
                self.send({"op": 2, "d": {"negotiatedRpcVersion": 1}})
                self.ready.set()
            elif m["op"] == 6:
                d = m["d"]
                self.requests.append((d["requestType"], d["requestData"]))
                data = {}
                if d["requestType"] == "GetSceneList":
                    data = scene_list("Cam", "Screen with a long name to come in two frames", current="Cam")
                ok = d["requestType"] != "GetVirtualCamStatus"
                self.send({"op": 7, "d": {"requestType": d["requestType"], "requestId": d["requestId"],
                                          "requestStatus": {"result": ok, "code": 100 if ok else 600},
                                          "responseData": data}})


class SessionTest(unittest.TestCase):
    def session(self, password=""):
        obs = FakeObs(password)
        obs.start()
        ws = ob.WebSocket.connect("127.0.0.1", obs.port)
        self.addCleanup(ws.close)
        midi, said = [], []
        return obs, OBS_Bridge.Session(ws, ob.ObsBridge(), midi.append, said.append), midi, said

    def run_until(self, session, test, pedal=()):
        pending = [list(pedal)]
        for _ in range(200):
            session.step(lambda: [pending.pop()] if pending and pending[0] else [], timeout=0.01)
            if test():
                return
        self.fail("never happened")

    def test_through_a_websocket(self):
        obs, session, midi, said = self.session("secret")
        self.assertEqual(session.identify("secret")["negotiatedRpcVersion"], 1)
        session.start()
        self.run_until(session, lambda: text_sysex("Cam", "info", "always") in midi)
        self.assertEqual(lit(midi)[1], 127)
        self.run_until(session, lambda: any("GetVirtualCamStatus" in s for s in said))
        self.run_until(session, lambda: ("SetCurrentProgramScene", {"sceneName": "Cam"}) in obs.requests,
                       pedal=[CH, 30, 127])
        obs.send({"op": 5, "d": {"eventType": "StreamStateChanged", "eventIntent": 64,
                                 "eventData": {"outputActive": True, "outputState": "OBS_WEBSOCKET_OUTPUT_STARTED"}}})
        self.run_until(session, lambda: [CH, ob.STREAM, 127] in midi)
        obs.send(b"hi", opcode=ob.PING)
        self.run_until(session, lambda: ("pong", "hi") in obs.requests)
        obs.conn.sendall(ob.frame(ob.CLOSE, (1001).to_bytes(2, "big")))
        with self.assertRaises(ob.Closed) as closed:
            for _ in range(100):
                session.step(lambda: [])
        self.assertEqual(closed.exception.code, 1001)

    def test_a_password_needed_or_wrong(self):
        _, session, _, _ = self.session("secret")
        with self.assertRaisesRegex(OBS_Bridge.Refused, "asks for a password"):
            session.identify("")
        _, session, _, _ = self.session("secret")
        with self.assertRaises(ob.Closed) as closed:
            session.identify("wrong")
        self.assertEqual(closed.exception.code, ob.AUTHENTICATION_FAILED)

    def test_not_a_websocket(self):
        server = socket.socket()
        server.bind(("127.0.0.1", 0))
        server.listen(1)
        self.addCleanup(server.close)

        def answer():
            conn, _ = server.accept()
            conn.recv(4096)
            conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 0\r\n\r\n")
            conn.close()
        threading.Thread(target=answer, daemon=True).start()
        with self.assertRaisesRegex(ConnectionError, "not a WebSocket server"):
            ob.WebSocket.connect("127.0.0.1", server.getsockname()[1])

    def test_frames(self):
        for n in (0, 5, 125, 126, 300, 70000):
            with self.subTest(n):
                payload = bytes(i % 251 for i in range(n))
                buffer = bytearray(ob.frame(ob.TEXT, payload, b"\x01\x02\x03\x04"))
                self.assertIsNone(ob.parse(bytearray(buffer[:-1])) if n else None)
                self.assertEqual(ob.parse(buffer), (True, ob.TEXT, payload))
                self.assertEqual(buffer, bytearray())

    def test_the_pedals_port(self):
        names = ["MIDI Commander Custom DIN", "IAC Driver Bus 1", "MIDI Commander Custom"]
        self.assertEqual(OBS_Bridge.pedal_port(names), "MIDI Commander Custom")
        self.assertEqual(OBS_Bridge.pedal_port(names, "iac"), "IAC Driver Bus 1")
        self.assertIsNone(OBS_Bridge.pedal_port(["IAC Driver Bus 1"]))


class PortTest(unittest.TestCase):
    def test_a_port_that_cannot_be_is_refused_at_once(self):
        import contextlib
        import io
        from unittest import mock
        import OBS_Bridge
        for argv in (['--port', '0'], ['--port', '99999']):
            with self.subTest(argv=argv), mock.patch("sys.argv", ["OBS_Bridge.py", *argv]), \
                    contextlib.redirect_stderr(io.StringIO()) as said, self.assertRaises(SystemExit) as end:
                OBS_Bridge.main()
            self.assertEqual(end.exception.code, 2)
            self.assertIn("1 to 65535", said.getvalue())


if __name__ == "__main__":
    unittest.main()
