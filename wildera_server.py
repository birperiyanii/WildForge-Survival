#!/usr/bin/env python3
"""Wildera Survival sunucu programı (1.0.0.4). Ekran gerektirmez, Python 3.9+ yeter; ek paket kurulmaz.

Dünya bu bilgisayarda durur, 6 kişiye kadar herkes istediği zaman girer. İlk açılışta sorduğu bilgileri
sunucu-ayar.json'a yazar; sonraki açılışlarda sormaz.

    python3 wildera_server.py                 ilk açılışta sorar, sonra doğrudan başlar
    python3 wildera_server.py --sorma         hiç sormaz (bulut sunucusu, arka plan)
    python3 wildera_server.py --ad "Bizim Dünya" --mod normal --sifre elma --port 47810

Çalışırken yazılabilen komutlar: oyuncular, mesaj <yazı>, kaydet, kapat"""

import argparse
import json
import os
import queue
import signal
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

MODES = (("normal", "Normal"), ("infinite", "Sonsuz Hayatta Kalma"), ("peaceful", "Barışçıl Keşif"),
         ("creative", "Yaratıcı"))
DEFAULTS = {"ad": "Wildera Sunucusu", "mod": "normal", "tohum": "", "sifre": "", "davetli": False, "yonetici": "", "port": 47810}
SAVE_EVERY = 60.0
TICK = 1 / 30.0


def log(text):
    print("[%s] %s" % (time.strftime("%d.%m %H:%M:%S"), text), flush=True)


def ask(text, default):
    try:
        v = input("%s [%s]: " % (text, default if default != "" else "boş")).strip()
    except EOFError:
        v = ""
    return v or default


def settings(args):
    path = os.path.join(args.klasor, "sunucu-ayar.json")
    cfg, first = dict(DEFAULTS), True
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, dict):
            cfg.update({k: d[k] for k in cfg if k in d})
            first = False
    except (OSError, ValueError):
        pass
    if first and not args.sorma and sys.stdin and sys.stdin.isatty():
        print("Wildera Survival sunucusu ilk kez açılıyor. Boş bırakıp Enter'a basarsan parantez içindeki kullanılır.\n")
        cfg["ad"] = ask("Dünyanın adı", cfg["ad"])
        print("Modlar: " + ", ".join("%d) %s" % (i + 1, n) for i, (_, n) in enumerate(MODES)))
        m = ask("Mod numarası", "1")
        cfg["mod"] = MODES[int(m) - 1][0] if m.isdigit() and 1 <= int(m) <= len(MODES) else "normal"
        cfg["tohum"] = ask("Dünya tohumu (seed)", "")
        w = ask("Giriş: 1 açık, 2 şifreli, 3 davetli", "2")
        cfg["davetli"] = w == "3"
        cfg["sifre"] = ask("Giriş şifresi", "") if w == "2" else ""
        cfg["yonetici"] = ask("Yönetici şifresi (oyunda oyuncu çıkarmak ve ayar değiştirmek için)", "")
    for k in ("ad", "mod", "tohum", "sifre", "yonetici", "port"):
        v = getattr(args, k)
        if v is not None:
            cfg[k] = v
    if args.davetli:
        cfg["davetli"] = True
    elif args.sifre is not None:
        cfg["davetli"] = False
    if cfg["mod"] not in dict(MODES):
        cfg["mod"] = "normal"
    os.makedirs(args.klasor, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    return cfg


class Server:
    def __init__(self, folder, cfg, lan=True):
        from game import config as C
        from game.net import access
        from game.net.server_game import ServerGame
        from game.net.session import HostSession
        from game.save import read_save
        self.path = os.path.join(folder, "dunya", "dunya.json")
        data = read_save(self.path)
        if data is None and os.path.exists(self.path):
            raise SystemExit("Dünya kaydı okunamadı: %s\nDosyanın yedeğini al; üstüne yeni dünya yazılmadı." % self.path)
        if data is not None:
            self.g = ServerGame.from_save(data)
            log("Dünya yüklendi: %s (Gün %d)" % (self.g.world_name, self.g.day))
        else:
            self.g = ServerGame(seed=cfg["tohum"] or None, mode=cfg["mod"], name=cfg["ad"])
            log("Yeni dünya kuruldu: %s · seed %s" % (self.g.world_name, self.g.seed))
        self.ac = access
        # giriş biçimi: ayar dosyası değişmediyse oyunda yöneticinin seçtiği biçim kalır
        old = access._data(self.g).get("cfg") or {}
        want = "davetli" if cfg.get("davetli") else "sifre:" + str(cfg["sifre"]) if cfg["sifre"] else "acik"
        if not old or access.key(want, old.get("salt", "")) != old.get("key"):
            if cfg.get("davetli"):
                access.set_invite(self.g)                # kodlar ve üyeler dünyayla birlikte kayıtlı
            elif cfg["sifre"]:
                access.set_password(self.g, cfg["sifre"])
            else:
                access.set_open(self.g)
            access._put(self.g, "cfg", access.make(want))
        self.s = HostSession(self.g, "Sunucu", accept="auto", lobby=False, save_fn=self.save, dedicated=True)
        self.s.set_admin(cfg["yonetici"])
        port = self.s.open_lan(int(cfg["port"]))
        if port != int(cfg["port"]):
            log("DİKKAT: %s portu dolu, %d kullanılıyor." % (cfg["port"], port))
        log("Wildera Survival %s sunucusu açık. Port: %d (TCP)" % (C.VERSION, port))
        log("Aynı ağdaki adres: %s" % ("  ".join(self.s.addresses()) or "yok"))
        log("Giriş: %s · en fazla 6 oyuncu" % {"open": "açık", "password": "şifreli", "invite": "davetli"}[access.mode(self.g)])
        log("Yönetici şifresi: %s" % ("var" if cfg["yonetici"] else "yok (oyun içinden yönetilemez)"))
        if access.mode(self.g) == "invite":
            log("Kullanılmamış davet kodları: %s · yeni kod için: davet" % (", ".join(access.codes(self.g)) or "yok"))
        self._saved = time.time()
        self.running = True
        self.dirty = data is None

    def save(self):
        from game.save import write_save
        write_save(self.path, self.g.to_save())
        self._saved, self.dirty = time.time(), False

    def step(self, dt):
        if self.g.guests:
            self.g.update(min(dt, 0.1))
            self.dirty = True
        self.s.poll(dt)
        for e in self.s.events:
            log(e)
        self.s.events.clear()
        if self.dirty and time.time() - self._saved > SAVE_EVERY:
            self.save()

    def command(self, line):
        cmd, _, rest = line.strip().partition(" ")
        if cmd == "oyuncular":
            log("%d oyuncu: %s" % (len(self.s.links), ", ".join(self.s.players) or "kimse yok"))
        elif cmd == "mesaj" and rest.strip():
            self.s.say(rest)
        elif cmd == "davet":
            if self.ac.mode(self.g) != "invite":
                log("Dünya davetli değil. Programı --davetli ile başlat ya da oyunda yönetici olarak davetli yap.")
            else:
                code = self.s.new_invite()
                self.save()
                log("Davet kodu (bir kişilik): %s" % code if code else "Önce bekleyen kodlar kullanılsın: %s" %
                    ", ".join(self.ac.codes(self.g)))
        elif cmd == "kaydet":
            self.save()
            log("Kaydedildi.")
        elif cmd == "kapat":
            self.running = False
        elif cmd:
            log("Komutlar: oyuncular, davet, mesaj <yazı>, kaydet, kapat")

    def close(self):
        self.s.close()
        self.save()
        log("Dünya kaydedildi, sunucu kapandı.")


def main(argv=None):
    for st in (sys.stdout, sys.stderr):               # Windows penceresinde Türkçe harfler
        try:
            st.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="Wildera Survival sunucu programı")
    ap.add_argument("--ad", help="dünyanın adı")
    ap.add_argument("--mod", choices=[m for m, _ in MODES], help="oyun modu (yalnız yeni dünyada)")
    ap.add_argument("--tohum", help="dünya tohumu / seed (yalnız yeni dünyada)")
    ap.add_argument("--sifre", help="giriş şifresi; boş verilirse herkes girer")
    ap.add_argument("--yonetici", help="yönetici şifresi: oyunda bunu yazan oyuncu çıkarır, ayarları değiştirir")
    ap.add_argument("--davetli", action="store_true", help="yalnız davet koduyla girilir (kod: davet komutu)")
    ap.add_argument("--port", type=int, help="TCP portu (47810)")
    ap.add_argument("--klasor", default=HERE, help="ayar ve dünya kaydının klasörü")
    ap.add_argument("--sorma", action="store_true", help="ilk açılışta soru sorma")
    args = ap.parse_args(argv)
    srv = Server(args.klasor, settings(args))
    stop = lambda *a: setattr(srv, "running", False)      # noqa: E731
    signal.signal(signal.SIGINT, stop)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, stop)
    lines = queue.Queue()

    def reader():
        try:
            for ln in sys.stdin:
                lines.put(ln)
        except (OSError, ValueError):
            pass
    if sys.stdin and not args.sorma:
        threading.Thread(target=reader, daemon=True).start()
    last = time.time()
    try:
        while srv.running:
            now = time.time()
            dt, last = now - last, now
            srv.step(dt)
            while not lines.empty():
                srv.command(lines.get())
            time.sleep(max(0.002, TICK - (time.time() - now)) if srv.g.guests else 0.1)
    finally:
        srv.close()


if __name__ == "__main__":
    main()
