"""1.0.0.4 sahipsiz sunucunun yönetimi (kullanıcı 2026-12-25: "Yönetici şifresi").

Sunucuyu kuran kişi bir yönetici şifresi belirler. Oyunda bu şifreyi yazan oyuncu Host penceresindeki işleri yapar:
oyuncu çıkarma ve geri alma, izinler, dünyaya giriş biçimi, davet kodu, oynanış ayarları. Şifre ağdan düz yazı geçmez
(access.py ile aynı soru / kanıt yolu). Yetki bağlantıya bağlıdır; kopunca biter."""

import secrets
import time

from . import access as AC

TRIES = 5
WAIT = 60.0


def option_keys(mode):
    from ..modes import edit_keys_for_world
    ks = tuple(edit_keys_for_world(mode))
    return ks if "mp_sleep" in ks else ks + ("mp_sleep",)


def clean_options(mode, d):
    """Yalnız kayıtlı dünyada değiştirilebilen ayarlar ve bilinen değerler."""
    from ..modes import ALL_OPTIONS
    vals = {o[0]: [v for v, _ in o[2]] for o in ALL_OPTIONS}
    return {k: v for k, v in d.items() if k in option_keys(mode) and v in vals.get(k, ())}


class AdminHost:
    """HostSession'a eklenen bölüm."""

    def _admin_init(self):
        self.admin_key = None              # {"salt", "key"}: yalnız sunucu programında
        self._adm_fail = {}
        self._adm_t = 0.0
        if self.dedicated:
            p = AC._data(self.g).get("perms")
            if isinstance(p, dict):
                self.perms.update({k: bool(v) for k, v in p.items() if k in self.perms})

    def set_admin(self, text):
        self.admin_key = AC.make(text) if str(text or "").strip() else None

    # ------------------------------------------------------------ Host penceresinin ortak yüzü
    def invite_codes(self):
        return AC.codes(self.g)

    def drop_invite(self, code):
        AC.drop_code(self.g, code)

    def set_digest(self, d):
        AC.set_digest(self.g, d)

    def out_names(self):
        return sorted(AC.out(self.g))

    def unblock(self, name):
        AC.unblock(self.g, name)

    def option(self, key):
        from ..modes import CUSTOM_DEFAULTS
        d = "mild" if key == "diseases" else CUSTOM_DEFAULTS.get(key)
        return self.g.options.get(key, d)

    def options(self):
        return {k: self.option(k) for k in option_keys(self.g.mode)}

    def set_options(self, d):
        from ..modes import rules_for
        g = self.g
        d = clean_options(g.mode, d)
        if d:
            g.options.update(d)
            g.rules = rules_for(g.mode, g.options)
            self.send_all({"t": "rules", "options": d})

    # ------------------------------------------------------------ yöneticiden gelenler
    def _admin_msg(self, m):
        c, op, now = self.conn, m["op"], time.time()
        ln = self.link()
        if not self.dedicated or self.admin_key is None:
            c.send({"t": "adm", "op": "none"})
            return
        ip = self._ip(c)
        f = self._adm_fail.get(ip)
        if op in ("hi", "proof") and f and f[0] >= TRIES:
            if now - f[1] < WAIT:
                c.send({"t": "adm", "op": "wait"})
                return
            self._adm_fail.pop(ip)
        if op == "hi":
            ln.adm_nonce = secrets.token_hex(12)
            c.send({"t": "adm", "op": "ask", "salt": self.admin_key["salt"], "nonce": ln.adm_nonce})
        elif op == "proof":
            nonce, ln.adm_nonce = ln.adm_nonce, ""
            if nonce and AC._same(self.admin_key["key"], nonce, m.get("proof")):
                self._adm_fail.pop(ip, None)
                ln.admin, ln.adm_last = True, ""
                self.events.append("%s yönetici olarak girdi." % ln.peer_name)
                self._admin_push(ln)
            else:
                f = self._adm_fail.setdefault(ip, [0, now])
                f[0] += 1
                f[1] = now
                c.send({"t": "adm", "op": "bad", "left": max(0, TRIES - f[0])})
        elif not ln.admin:
            c.send({"t": "adm", "op": "bad", "left": TRIES})
        else:
            self._admin_do(ln, op, m)
            if self.save_fn:
                self.save_fn()
            for q in list(self.links):
                if q.admin:
                    self._admin_push(q)

    def _admin_do(self, ln, op, m):
        v = m.get("v")
        if op == "kick" and isinstance(v, str) and v != ln.peer_name:
            self.kick(v) if self.link_of(v) is not None else None
        elif op == "unblock" and isinstance(v, str):
            self.unblock(v)
        elif op == "perm" and isinstance(v, str):
            self.set_perm(v, m.get("on") is True)
        elif op == "open":
            self.set_open()
        elif op == "password" and isinstance(v, dict) and all(isinstance(v.get(k), str) and v[k].isalnum()
                                                              for k in ("salt", "key")):
            self.set_digest(v)
        elif op == "invite":
            self.set_invite()
        elif op == "code":
            self.new_invite()
        elif op == "uncode" and isinstance(v, str):
            self.drop_invite(v)
        elif op == "options" and isinstance(v, dict):
            self.set_options(v)

    def admin_state(self):
        return {"access": self.access_mode(), "codes": self.invite_codes(), "out": self.out_names(),
                "options": self.options(),
                "players": [[ln.peer_name, int((ln.rtt or 0) * 100) * 10, 1 if ln.admin else 0] for ln in self.links]}

    def _admin_push(self, ln):
        d = self.admin_state()
        r = repr(d)
        if ln.conn is not None and r != ln.adm_last:
            ln.adm_last = r
            ln.conn.send({"t": "adm", "op": "state", "d": d})

    def admin_tick(self, now):
        if now - self._adm_t > 1.0:
            self._adm_t = now
            for ln in list(self.links):
                if ln.admin:
                    self._admin_push(ln)


class _Row:
    def __init__(self, name, ms):
        self.peer_name, self.rtt = name, ms / 1000.0


class RemoteHost:
    """Misafirin cihazında: yöneticiyken HostSession'ın pencere yüzünü taşır (HostPanel ve AccessPanel bunu kullanır)."""
    remote = True
    code = relay_status = ""

    def __init__(self, sess):
        self.sess = sess
        self.srv = False                   # sunucu programının dünyası mı
        self.on = False                    # yönetici olarak girildi
        self.note = ""
        self.d = {}
        self._pw = ""
        self.requests = []
        self.save_fn = None
        self.server = None

    # ------------------------------------------------------------ giriş
    def _send(self, op, **kw):
        c = self.sess.conn
        if c is not None and not c.closed:
            c.send(dict(kw, t="adm", op=op))

    def on_welcome(self, m):
        self.srv = bool(m.get("srv"))
        self.on = False
        if self.srv and self._pw:          # yeniden bağlanınca yetki kendiliğinden geri gelir
            self._send("hi")

    def login(self, text):
        self._pw = str(text).strip()
        self.note = "Denetleniyor…"
        self._send("hi")

    def logout(self):
        self._pw, self.on = "", False

    def on_msg(self, m):
        op = m["op"]
        if op == "ask" and self._pw and isinstance(m.get("salt"), str) and isinstance(m.get("nonce"), str):
            self._send("proof", proof=AC.proof(AC.key(self._pw, m["salt"]), m["nonce"]))
        elif op == "state" and isinstance(m.get("d"), dict):
            self.on, self.note, self.d = True, "", m["d"]
        elif op in ("none", "wait", "bad"):
            self.on, self._pw = False, ""
            self.note = {"none": "Bu sunucuda yönetici şifresi konmamış.",
                         "wait": "Çok fazla yanlış deneme. Bir dakika sonra yeniden dene."}.get(
                op, "Yönetici şifresi yanlış (%s hak kaldı)." % m.get("left", 0))

    # ------------------------------------------------------------ HostSession yüzü
    @property
    def g(self):
        return self.sess.game

    @property
    def perms(self):
        return self.sess.perms

    @property
    def status(self):
        return "Yönetici olarak girdin"

    @property
    def links(self):
        me = self.sess.name
        return [_Row(p[0], p[1]) for p in self.d.get("players", ()) if p[0] != me]

    def count(self):
        return len(self.d.get("players", ()))

    def lobby_info(self):
        from .session import MAX_PLAYERS
        return {"max": MAX_PLAYERS}

    def addresses(self):
        return ["%s:%s" % (self.sess.addr[1], self.sess.addr[2])] if (self.sess.addr or ("",))[0] == "ip" else []

    def access_mode(self):
        return self.d.get("access", "open")

    def invite_codes(self):
        return [str(c) for c in self.d.get("codes", ())]

    def out_names(self):
        return [str(n) for n in self.d.get("out", ())]

    def options(self):
        return dict(self.d.get("options") or {})

    def option(self, key):
        return self.options().get(key)

    def kick(self, name):
        self._send("kick", v=name)

    def unblock(self, name):
        self._send("unblock", v=name)

    def set_perm(self, key, on):
        self._send("perm", v=key, on=bool(on))

    def set_open(self):
        self._send("open")

    def set_password(self, text):
        self._send("password", v=AC.make(text))

    def set_invite(self):
        self._send("invite")

    def new_invite(self):
        if len(self.invite_codes()) >= AC.MAX_CODES:
            return None
        self._send("code")
        return ""

    def drop_invite(self, code):
        self._send("uncode", v=code)

    def set_options(self, d):
        self._send("options", v=dict(d))
