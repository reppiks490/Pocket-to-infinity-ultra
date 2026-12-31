"""Fixed offline supplied-chunk JSONL integrity and classification receipt.

No paths, execution, recovery of missing bytes, or output of parsed records.
The JSON CLI buffers a bounded envelope; the physical line scanner retains
only a root-sized line prefix and incremental hashes, never a joined source.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import json
import sys

from portable_lattice.l16.quarantine import MAX_LINE_BYTES, Rejected, _parse

MAX_TOTAL_BYTES = 16 * 1024 * 1024
MAX_CHUNK_BYTES = 1024 * 1024
MAX_CHUNKS = 1024
MAX_LINES = 20_000
MAX_ENVELOPE_BYTES = 24 * 1024 * 1024
MAX_RESULT_BYTES = 8 * 1024 * 1024
_HEX = frozenset("0123456789abcdef")


class Refused(ValueError):
    """Stable reason, no input text."""


def _require(condition, reason):
    if not condition:
        raise Refused(reason)


def _sha(value):
    return type(value) is str and len(value) == 64 and all(x in _HEX for x in value)


def _int(value, low, high):
    return type(value) is int and low <= value <= high


def _pairs(pairs):
    out = {}
    for key, value in pairs:
        _require(key not in out, "duplicate_key")
        out[key] = value
    return out


def _integer(token):
    _require(len(token) <= 9 and token != "-0", "invalid_number")
    return int(token)


def _bad_number(_):
    raise Refused("invalid_number")


class _Scanner:
    def __init__(self):
        self.source = hashlib.sha256()
        self.line_hash = hashlib.sha256()
        self.line_prefix = bytearray()
        self.line_length = 0
        self.offset = 0
        self.lines = []
        self.accepted = 0

    def _part(self, part):
        self.line_hash.update(part)
        self.line_length += len(part)
        if self.line_length <= MAX_LINE_BYTES:
            self.line_prefix.extend(part)
        else:
            # Once too long, do not retain or parse this line's payload.
            self.line_prefix.clear()

    def _end(self):
        _require(len(self.lines) < MAX_LINES, "too_many_lines")
        item = {"line": len(self.lines)+1, "offset": self.offset,
                "length": self.line_length, "sha256": self.line_hash.hexdigest()}
        if self.line_length > MAX_LINE_BYTES:
            item.update(status="rejected", reason="line_too_long")
        else:
            try:
                _parse(bytes(self.line_prefix))
            except Rejected as exc:
                item.update(status="rejected", reason=str(exc))
            else:
                item.update(status="accepted")
                self.accepted += 1
        self.lines.append(item)
        self.offset += self.line_length
        self.line_length = 0
        self.line_hash = hashlib.sha256()
        self.line_prefix.clear()

    def consume(self, data):
        self.source.update(data)
        pos = 0
        while pos < len(data):
            delimiter = data.find(b"\n", pos)
            stop = len(data) if delimiter < 0 else delimiter+1
            self._part(memoryview(data)[pos:stop])
            if delimiter >= 0:
                self._end()
            pos = stop

    def finish(self):
        if self.line_length:
            self._end()


def audit(request):
    """Validate ordered supplied chunks and return only whole-source/line receipts.

    All declared offsets/lengths/digests must match before a result is returned.
    Chunk partitions are not included in the output, which is partition invariant.
    """
    _require(type(request) is dict and set(request) == {"total_bytes","source_sha256","chunks"}, "invalid_envelope")
    total, expected, chunks = request["total_bytes"], request["source_sha256"], request["chunks"]
    _require(_int(total,0,MAX_TOTAL_BYTES), "invalid_total_bytes")
    _require(_sha(expected), "invalid_source_sha256")
    _require(type(chunks) is list and len(chunks) <= MAX_CHUNKS, "invalid_chunks")
    scanner = _Scanner()
    offset = 0
    for chunk in chunks:
        _require(type(chunk) is dict and set(chunk) == {"offset","length","sha256","base64"}, "invalid_chunk")
        length, start, digest, encoded = (chunk["length"],chunk["offset"],chunk["sha256"],chunk["base64"])
        _require(_int(start,0,MAX_TOTAL_BYTES) and start == offset, "invalid_offset")
        _require(_int(length,1,MAX_CHUNK_BYTES) and length <= total-offset, "invalid_chunk_length")
        _require(_sha(digest), "invalid_chunk_sha256")
        _require(type(encoded) is str and len(encoded) == 4*((length+2)//3), "invalid_base64")
        try:
            data = base64.b64decode(encoded,validate=True)
        except (ValueError,binascii.Error):
            raise Refused("invalid_base64") from None
        _require(len(data)==length, "chunk_length_mismatch")
        _require(base64.b64encode(data).decode("ascii")==encoded, "invalid_base64")
        _require(hashlib.sha256(data).hexdigest()==digest, "chunk_sha256_mismatch")
        scanner.consume(data)
        offset += length
    _require(offset==total, "total_bytes_mismatch")
    _require(scanner.source.hexdigest()==expected, "source_sha256_mismatch")
    scanner.finish()
    _require(scanner.offset==total, "line_conservation_failure")
    return {"source_sha256":expected,"total_bytes":total,
            "counts":{"lines":len(scanner.lines),"accepted":scanner.accepted,
                      "rejected":len(scanner.lines)-scanner.accepted},
            "line_receipts":scanner.lines}


def _encode(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=True,allow_nan=False,
                      separators=(",",":")).encode("ascii")+b"\n"


def main():
    try:
        wire=sys.stdin.buffer.read(MAX_ENVELOPE_BYTES+1)
        _require(len(wire)<=MAX_ENVELOPE_BYTES,"envelope_too_large")
        try:
            request=json.loads(wire.decode("utf-8","strict"),object_pairs_hook=_pairs,
                               parse_int=_integer,parse_float=_bad_number,
                               parse_constant=_bad_number)
        except (UnicodeDecodeError,json.JSONDecodeError,RecursionError):
            raise Refused("invalid_json") from None
        result=_encode(audit(request))
        _require(len(result)<=MAX_RESULT_BYTES,"result_too_large")
    except Refused as e:
        sys.stdout.buffer.write(_encode({"error":str(e)}))
        return 2
    sys.stdout.buffer.write(result)
    return 0


if __name__=="__main__":
    raise SystemExit(main())
