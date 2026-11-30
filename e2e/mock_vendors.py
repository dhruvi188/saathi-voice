import base64
import io
import json
import re
import sys
import wave
from http.server import BaseHTTPRequestHandler, HTTPServer

LOG = sys.argv[2]


def log(entry: dict) -> None:
    with open(LOG, "a") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def silent_wav() -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(22050)
        w.writeframes(b"\x00\x00" * 4410)
    return buffer.getvalue()


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        raw = self.rfile.read(int(self.headers["Content-Length"]))
        if self.path.startswith("/speech-to-text"):
            text = raw.decode("latin-1")
            fields = dict(re.findall(r'name="(\w+)"\r\n\r\n([^\r]*)', text))
            with wave.open(io.BytesIO(raw[raw.index(b"RIFF") :])) as w:
                info = {"rate": w.getframerate(), "channels": w.getnchannels(), "width": w.getsampwidth()}
            log(
                {
                    "vendor": "sarvam-stt",
                    "key": self.headers.get("api-subscription-key"),
                    "wav": info,
                    "model": fields.get("model"),
                    "mode": fields.get("mode"),
                    "language_code": fields.get("language_code"),
                    "keyterms": len(json.loads(fields.get("keyterms", "[]"))),
                }
            )
            self._json(
                {
                    "request_id": "s1",
                    "transcript": "My father needs a knee replacement in Rajkot. Which hospitals can we go to?",
                    "language_code": "en-IN",
                }
            )
            return
        body = json.loads(raw)
        if self.path.startswith("/text-to-speech"):
            log(
                {
                    "vendor": "sarvam-tts",
                    "language_code": body["language_code"],
                    "model": body["model"],
                    "chars": len(body["text"]),
                }
            )
            self._json({"request_id": "t1", "audios": [base64.b64encode(silent_wav()).decode()]})
            return
        if self.path.startswith("/v1/messages"):
            messages = body["messages"]
            last = messages[-1]["content"]
            has_result = isinstance(last, list) and any(b.get("type") == "tool_result" for b in last)
            tools = [t["name"] for t in body.get("tools", [])]
            log(
                {
                    "vendor": "anthropic",
                    "tools": tools,
                    "strict": all(t.get("strict") for t in body.get("tools", [])),
                    "tool_result": has_result,
                    "roles": [m["role"] for m in messages],
                }
            )
            if has_result:
                self._message(
                    [
                        {
                            "type": "text",
                            "text": "Here are two sample hospitals in Rajkot. Please confirm with the Ayushman Mitra.",
                        }
                    ],
                    "end_turn",
                    body,
                )
            elif tools and "Rajkot" in json.dumps(messages[-1], ensure_ascii=False):
                self._message(
                    [
                        {
                            "type": "tool_use",
                            "id": "toolu_01",
                            "name": "search_hospitals",
                            "input": {"city": "Rajkot", "treatment": "knee replacement"},
                        }
                    ],
                    "tool_use",
                    body,
                )
            else:
                self._message(
                    [{"type": "text", "text": "I am here to help. Please call 108 now if this is an emergency."}],
                    "end_turn",
                    body,
                )
            return
        self.send_response(404)
        self.end_headers()

    def _message(self, content: list, stop_reason: str, body: dict) -> None:
        self._json(
            {
                "id": "msg_1",
                "type": "message",
                "role": "assistant",
                "model": body["model"],
                "content": content,
                "stop_reason": stop_reason,
                "stop_sequence": None,
                "usage": {"input_tokens": 10, "output_tokens": 10},
            }
        )

    def _json(self, payload: dict) -> None:
        data = json.dumps(payload).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


HTTPServer(("127.0.0.1", int(sys.argv[1])), Handler).serve_forever()
