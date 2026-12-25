"""WildForge Survival — çok oyunculu aracı sunucu (relay), Beta.

Farklı ağlardaki iki oyuncu (NAT/CGNAT arkasında, mobil veri dahil) doğrudan birbirine bağlanamaz.
Bu küçük sunucu herkese açık bir makinede (ör. bir VPS) çalışır; Host bir oda kodu ile kaydolur,
misafir aynı kodla katılır, sunucu iki bağlantının baytlarını birbirine aktarır. Oyun verisi
yorumlanmaz; kimlik ve kural denetimi yine Host'tadır.

Çalıştırma:  python3 tools/relay_server.py --port 47812
Gereksinim: Python 3.8+, açık bir TCP portu. Bir eşleşme 1 Host + 1 misafirdir; Host (1.0.0.4) kodu yeniden kaydeder.
Sınırlar: oda başına 10 dk eşleşme bekleme süresi, bağlantı başına bant genişliği sınırı yok (VPS'e göre ayarla)."""

import argparse
import asyncio
import re
import time

ROOM_RE = re.compile(r"^[A-Z0-9]{4,12}$")
WAIT_LIMIT = 600
MAX_ROOMS = 500


class Relay:
    def __init__(self):
        self.rooms = {}          # kod -> (reader, writer, t)
        self.stats = {"paired": 0, "rejected": 0}

    async def handle(self, reader, writer):
        try:
            line = (await asyncio.wait_for(reader.readline(), 10)).decode("ascii", "replace").split()
        except (asyncio.TimeoutError, ConnectionError):
            writer.close()
            return
        if len(line) != 3 or line[0] != "WFR1" or line[1] not in ("HOST", "JOIN") or not ROOM_RE.match(line[2]):
            await self._err(writer, "gecersiz istek")
            return
        role, room = line[1], line[2]
        self._expire()
        if role == "HOST":
            if room in self.rooms or len(self.rooms) >= MAX_ROOMS:
                await self._err(writer, "oda kodu kullanimda")
                return
            self.rooms[room] = (reader, writer, time.time())
            writer.write(b"OK\n")
            await writer.drain()
            return                       # misafir gelince pipe başlar
        host = self.rooms.pop(room, None)
        if host is None:
            await self._err(writer, "oda bulunamadi")
            return
        hr, hw, _ = host
        try:
            hw.write(b"PAIRED\n")
            await hw.drain()
            writer.write(b"OK\n")
            await writer.drain()
        except ConnectionError:
            await self._err(writer, "host baglantisi koptu")
            return
        self.stats["paired"] += 1
        await asyncio.gather(self._pipe(reader, hw), self._pipe(hr, writer))

    async def _pipe(self, r, w):
        try:
            while True:
                data = await r.read(65536)
                if not data:
                    break
                w.write(data)
                await w.drain()
        except (ConnectionError, asyncio.CancelledError):
            pass
        finally:
            try:
                w.close()
            except Exception:
                pass

    async def _err(self, writer, why):
        self.stats["rejected"] += 1
        try:
            writer.write(("ERR %s\n" % why).encode("ascii"))
            await writer.drain()
        finally:
            writer.close()

    def _expire(self):
        now = time.time()
        for k in [k for k, v in self.rooms.items() if now - v[2] > WAIT_LIMIT]:
            _, w, _ = self.rooms.pop(k)
            w.close()


async def main(host, port):
    relay = Relay()
    server = await asyncio.start_server(relay.handle, host, port)
    print("WildForge relay dinliyor: %s:%d" % (host, port))
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="0.0.0.0")
    ap.add_argument("--port", type=int, default=47812)
    a = ap.parse_args()
    asyncio.run(main(a.host, a.port))
