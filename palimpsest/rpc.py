"""Message codec between the evaluation harness and a sandboxed scheme.

Only plain data crosses the boundary: None, bool, int, float, str, bytes, list, dict. Tuples arrive as
lists. Nothing is unpickled or evaluated on either side."""
import base64
import json
import math
import struct

MAX_MSG = 128 * 1024 * 1024
MAX_DEPTH = 64


class CodecError(Exception):
    pass


def enc(o, depth=0):
    if depth > MAX_DEPTH:
        raise CodecError("nesting too deep")
    if o is None or isinstance(o, (bool, str)):
        return o
    if isinstance(o, int):
        return o
    if isinstance(o, float):
        if not math.isfinite(o):
            raise CodecError("non-finite float")
        return o
    if isinstance(o, (bytes, bytearray, memoryview)):
        return {"$b": base64.b64encode(bytes(o)).decode()}
    if isinstance(o, (list, tuple)):
        return [enc(x, depth + 1) for x in o]
    if isinstance(o, dict):
        return {"$d": [[enc(k, depth + 1), enc(v, depth + 1)] for k, v in o.items()]}
    raise CodecError(f"type {type(o).__name__} cannot cross the sandbox boundary")


def dec(o, depth=0):
    if depth > MAX_DEPTH:
        raise CodecError("nesting too deep")
    if o is None or isinstance(o, (bool, int, float, str)):
        return o
    if isinstance(o, list):
        return [dec(x, depth + 1) for x in o]
    if isinstance(o, dict):
        if set(o) == {"$b"} and isinstance(o["$b"], str):
            return base64.b64decode(o["$b"], validate=True)
        if set(o) == {"$d"} and isinstance(o["$d"], list):
            out = {}
            for kv in o["$d"]:
                if not (isinstance(kv, list) and len(kv) == 2):
                    raise CodecError("bad dict item")
                k = dec(kv[0], depth + 1)
                if isinstance(k, list):
                    k = tuple(k)
                out[k] = dec(kv[1], depth + 1)
            return out
    raise CodecError("bad message element")


def send(f, msg):
    data = json.dumps(enc(msg), allow_nan=False, separators=(",", ":")).encode()
    if len(data) > MAX_MSG:
        raise CodecError("message too large")
    f.write(struct.pack(">Q", len(data)) + data)
    f.flush()


def recv_exact(f, n):
    buf = b""
    while len(buf) < n:
        chunk = f.read(n - len(buf))
        if not chunk:
            raise EOFError("peer closed the pipe")
        buf += chunk
    return buf


def recv(f):
    (n,) = struct.unpack(">Q", recv_exact(f, 8))
    if n > MAX_MSG:
        raise CodecError("message too large")
    return dec(json.loads(recv_exact(f, n)))
