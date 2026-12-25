"""WildForge çok oyunculu ağ protokolü (Beta).

Çerçeve: b"WF" + 4 bayt uzunluk (büyük endian) + 1 bayt bayrak (bit0 = zlib) + JSON (UTF-8).
Her mesaj bir sözlüktür ve "t" (tür) alanı taşır. Türler, yön ve alan tipleri burada tanımlanır;
tanımsız, eksik ya da hatalı mesajlar reddedilir (oyunu çökertmez)."""

import json
import struct
import zlib

PROTO_VERSION = 1
MAGIC = b"WF"
HEADER = struct.Struct(">2sI")
MAX_FRAME = 4 * 1024 * 1024          # sıkıştırılmış çerçeve üst sınırı (dünya anlık görüntüsü dahil)
MAX_SMALL = 96 * 1024                # dünya dışı mesajlar için üst sınır
MAX_INFLATED = 24 * 1024 * 1024      # açılmış veri üst sınırı (sıkıştırma bombası koruması)
COMPRESS_OVER = 2048
LAN_PORT = 47810
BEACON_PORT = 47811
RELAY_PORT = 47812

# yön: "c" istemciden Host'a, "h" Host'tan istemciye
NUM = (int, float)
SCHEMA = {
    # --- istemci → Host
    "hello": ("c", {"name": str, "token": str, "ver": str, "proto": int, "save": int, "gen": int}),
    "ready": ("c", {"on": bool}),
    "input": ("c", {"x": NUM, "y": NUM, "fx": NUM, "fy": NUM, "dir": str, "mv": bool, "run": bool, "held": bool,
                    "hb": int, "blk": bool, "seq": int}),
    "rpc": ("c", {"m": str, "a": list}),
    "inv_set": ("c", {"slots": list}),
    "chest_set": ("c", {"id": str, "items": list, "slots": list}),
    "auth": ("c", {"proof": str}),                        # 1.0.0.4 şifreli dünya
    "veh_set": ("c", {"items": list, "slots": list}),     # 1.0.0.4 araç / tekne deposu
    "adm": ("*", {"op": str}),                            # 1.0.0.4 sahipsiz sunucunun yönetimi (admin.py)
    "chat": ("*", {"text": str}),
    "ping": ("*", {"n": int}),
    "pong": ("*", {"n": int}),
    "bye": ("*", {"why": str}),
    # --- Host → istemci
    "welcome": ("h", {"host": str, "world": str, "mode": str, "seed": int, "perms": dict, "lobby": bool}),
    "need_pw": ("h", {"salt": str, "nonce": str, "left": int, "kind": str}),
    "reject": ("h", {"why": str}),
    "lobby": ("h", {"info": dict}),
    "start": ("h", {"world": dict, "me": dict}),
    "state": ("h", {}),
    "world": ("h", {}),
    "ui": ("h", {"kind": str}),
    "fix": ("h", {"x": NUM, "y": NUM}),
    "perms": ("h", {"perms": dict}),
    "rules": ("h", {"options": dict}),                    # 1.0.0.4 oynanış ayarı değişti
    "layer": ("h", {"depth": int, "x": NUM, "y": NUM}),
}
BIG_TYPES = {"start", "world"}


class ProtocolError(Exception):
    pass


def encode(msg):
    raw = json.dumps(msg, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    flag = 0
    if len(raw) > COMPRESS_OVER:
        raw = zlib.compress(raw, 6)
        flag = 1
    body = bytes([flag]) + raw
    if len(body) > MAX_FRAME:
        raise ProtocolError("mesaj çok büyük (%d bayt)" % len(body))
    return HEADER.pack(MAGIC, len(body)) + body


class Decoder:
    """Akıştan çerçeve çıkarır. Bozuk akışta ProtocolError fırlatır (bağlantı kapatılır)."""

    def __init__(self):
        self.buf = bytearray()

    def feed(self, data):
        self.buf += data
        out = []
        while True:
            if len(self.buf) < HEADER.size:
                break
            magic, n = HEADER.unpack_from(self.buf)
            if magic != MAGIC:
                raise ProtocolError("geçersiz çerçeve başlığı")
            if n < 1 or n > MAX_FRAME:
                raise ProtocolError("geçersiz çerçeve boyu")
            if len(self.buf) < HEADER.size + n:
                break
            body = bytes(self.buf[HEADER.size:HEADER.size + n])
            del self.buf[:HEADER.size + n]
            flag, raw = body[0], body[1:]
            if flag & 1:
                d = zlib.decompressobj()
                raw = d.decompress(raw, MAX_INFLATED)
                if d.unconsumed_tail:
                    raise ProtocolError("açılmış veri sınırı aşıldı")
            try:
                msg = json.loads(raw.decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                raise ProtocolError("JSON çözülemedi")
            if not isinstance(msg, dict) or not isinstance(msg.get("t"), str):
                raise ProtocolError("mesaj türü yok")
            if msg["t"] not in BIG_TYPES and n > MAX_SMALL:
                raise ProtocolError("mesaj bu tür için fazla büyük")
            out.append(msg)
        return out


def valid(msg, side):
    """side: mesajı ALAN taraf ('h' = Host alıyor, 'c' = istemci alıyor). Türü ve alanları denetler."""
    t = msg.get("t")
    spec = SCHEMA.get(t)
    if spec is None:
        return False
    direction, fields = spec
    sender = "c" if side == "h" else "h"
    if direction != "*" and direction != sender:
        return False
    for k, typ in fields.items():
        v = msg.get(k)
        if typ is bool:
            if not isinstance(v, bool):
                return False
        elif typ is NUM:
            if isinstance(v, bool) or not isinstance(v, NUM) or v != v or abs(v) > 1e9:
                return False
        elif not isinstance(v, typ) or isinstance(v, bool) and typ is int:
            return False
        if typ is str and len(v) > 400:
            return False
    return True


def clean_name(s, default="Oyuncu"):
    s = "".join(ch for ch in str(s) if ch.isprintable())[:18].strip()
    return s or default
