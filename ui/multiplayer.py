"""Çok Oyunculu (Beta) arayüzü: ana menü bölümleri, Host lobisi, LAN taraması, IP/İnternet ile katılma,
sohbet penceresi ve oyun içi bağlantı göstergesi."""

import json
import os
import secrets
import time

from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.screenmanager import Screen
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget

from game.modes import MODES
from game.net.session import HostSession, ClientSession, MP_BLOCKED, PERM_KEYS, PERM_NAMES, mp_allowed
from game.net.protocol import LAN_PORT, RELAY_PORT
from ui.frontend import menu_layer, wood_box, wood_input, MODE_ICON
from ui.hud import panel_bg, PANEL_BORDER
from ui.sprites import ui_path
from ui.theme import IconButton, title, CREAM, GOLD, MUTED

QUICK = ("Buraya gel!", "Yardım et!", "Dikkat, düşman!", "Teşekkürler :)", "Hadi gidelim", "Tamam", "Bekle biraz",
         "Kaynak buldum!")
EMOJI = (":)", ":D", ";)", ":(", "<3", "^_^", "o/", "!!")


def wrap_label(text, size=14, color=CREAM, **kw):
    lb = Label(text=text, markup=True, color=color, font_size=sp(size), halign="left", valign="top",
               size_hint_y=None, **kw)
    lb.bind(width=lambda l, w: setattr(l, "text_size", (w, None)),
            texture_size=lambda l, s: setattr(l, "height", s[1] + dp(4)))
    return lb


class MPStore:
    """Çok oyunculu ayarlar ve geçmiş (cihazda): oyuncu adı, kimlik belirteci, aracı sunucu, geçmiş, arkadaşlar."""

    def __init__(self, folder):
        self.path = os.path.join(folder, "multiplayer.json")
        self.data = {"name": "", "token": secrets.token_hex(12), "relay": "", "history": [], "friends": [],
                     "auto_accept_friends": True}
        try:
            with open(self.path, encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, dict):
                self.data.update({k: v for k, v in d.items() if k in self.data})
        except (OSError, ValueError):
            pass
        self.save()

    def save(self):
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False)
        except OSError:
            pass

    def add_history(self, kind, who, where):
        h = self.data["history"]
        h.insert(0, [time.strftime("%d.%m.%Y %H:%M"), kind, who, where])
        del h[30:]
        self.save()

    def add_friend(self, name, where):
        fr = [f for f in self.data["friends"] if f[0] != name]
        fr.insert(0, [name, where])
        self.data["friends"] = fr[:20]
        self.save()


SECTIONS = (("host", "Dünyanı Aç / Davet Et", "sparkle"), ("join", "IP ile Katıl", "play"),
            ("lan", "Wi-Fi'de Dünya Ara", "globe"), ("net", "İnternetten Katıl", "globe"),
            ("bt", "Bluetooth", "bluetooth"), ("server", "Ücretsiz Sunucu Kur", "globe2"), ("history", "Bağlantı Geçmişi", "book"),
            ("friends", "Arkadaşlar / Cihazlar", "hand"), ("status", "Bağlantı Durumu", "quality"),
            ("settings", "Ayarlar (ad, sunucu)", "gear"), ("help", "Sorun Giderme", "info"))


class MultiplayerScreen(Screen):
    def __init__(self, app, **kw):
        super().__init__(name="mp", **kw)
        self.app = app
        self.game = None
        self.store = MPStore(app.user_data_dir)
        app.mp_store = self.store
        self.section = "host"
        self.scanner = None
        self.lobby_session = None       # HostSession ya da ClientSession (lobi aşaması)
        root = menu_layer(self, app.sprites)
        box = wood_box(orientation="vertical", size_hint=(0.96, 0.96), pos_hint={"center_x": 0.5, "center_y": 0.5},
                       padding=(dp(20), dp(12), dp(20), dp(14)), spacing=dp(8))
        from ui.sidepanel import title_row                     # v1.0.0.3.7: Kapat sağ üstte
        tr = title_row("Çok Oyunculu  [size=14sp](Beta — en fazla 6 oyuncu)[/size]", lambda: self.leave())
        tr.title_lbl.markup = True
        self.btn_close = tr.close_btn
        box.add_widget(tr)
        body = BoxLayout(spacing=dp(12))
        menu_sv = ScrollView(size_hint_x=0.34, do_scroll_x=False)
        menu = GridLayout(cols=1, spacing=dp(5), size_hint_y=None)
        menu.bind(minimum_height=menu.setter("height"))
        self.menu_btns = {}
        for key, name, icon in SECTIONS:
            b = IconButton(icon, name, kind="wood", size_hint_y=None, height=dp(44))
            b.row = True
            b.bind(on_release=lambda btn, k=key: self.show(k))
            menu.add_widget(b)
            self.menu_btns[key] = b
        from ui.v1044_zoom import watch
        watch(menu, lambda: self.menu_btns.values())
        menu_sv.add_widget(menu)
        body.add_widget(menu_sv)
        right = BoxLayout(orientation="vertical", spacing=dp(6))
        panel_bg(right, "ui_panel_dark")
        right.padding = (dp(14), dp(10))
        # v1.0.0.3.7: bölüm içeriği alçak ekranda kendi içinde kaydırılır; başlık kutunun üstüne taşmaz
        self.content = BoxLayout(orientation="vertical", spacing=dp(6), size_hint_y=None)
        self.csv = csv = ScrollView(do_scroll_x=False, bar_width=dp(4))
        csv.add_widget(self.content)

        def _ch(*a):
            self.content.height = max(self.content.minimum_height, csv.height)
        self.content.bind(minimum_height=_ch)
        csv.bind(height=_ch)
        right.add_widget(csv)
        body.add_widget(right)
        box.add_widget(body)
        back = IconButton("back", "Ana Menü", kind="red", size_hint_y=None, height=dp(48))
        back.bind(on_release=lambda *a: self.leave())
        box.add_widget(back)
        root.add_widget(box)
        self._ev = None

    # ------------------------------------------------------------ yaşam döngüsü
    def on_pre_enter(self, *a):
        if not self.store.data["name"]:
            self.show("settings")
        elif self.lobby_session is not None:
            self.show("lobby")
        else:
            self.show(self.section if self.section != "lobby" else "host")
        self._ev = Clock.schedule_interval(self._tick, 0.1)

    def on_leave(self, *a):
        if self._ev:
            self._ev.cancel()
            self._ev = None
        self._stop_scan()

    def back(self):
        if self.section == "lobby":
            self.cancel_lobby()
            return True
        return False

    def leave(self):
        self.cancel_lobby()
        self.app.goto("menu")

    def cancel_lobby(self):
        s = self.lobby_session
        if s is not None:
            s.close() if hasattr(s, "close") else None
            self.lobby_session = None
            self.app.lobby_game = None
        self.show("host")

    def _tick(self, dt):
        s = self.lobby_session
        if isinstance(s, HostSession):
            s.poll(dt)
            if self.section == "lobby":
                self._refresh_lobby()
        elif isinstance(s, ClientSession):
            s.poll(dt)
            if s.pending_start is not None:
                self._client_enter(s)
                return
            # v0.5.1: hata, bağlantının yapıldığı bölümde gösterilir (Bluetooth hatası IP ile Katıl'da görünmesin)
            back = {"bt": "bt", "relay": "net"}.get((s.addr or ("ip",))[0], "join")
            if s.ended:
                msg = s.end_reason or s.error
                self.lobby_session = None
                self.show(back, note="[color=ff9a88]%s[/color]" % msg)
                return
            if s.error and s.conn is None and s.status == "Bağlantı başarısız":
                self.lobby_session = None
                self.show(back, note="[color=ff9a88]%s[/color]" % s.error)
                return
            if self.section == "lobby":
                self._refresh_lobby()
        if self.section == "lan" and self.scanner is not None:
            self._t_scan = getattr(self, "_t_scan", 0) - dt
            if self._t_scan <= 0:
                self._t_scan = 1.0
                self._fill_scan()

    # ------------------------------------------------------------ bölümler
    def show(self, key, note=""):
        if key != "lan":
            self._stop_scan()
        if key != self.section:
            self.csv.scroll_y = 1                        # yeni bölüm hep baştan açılır
        self.section = key
        for k, b in self.menu_btns.items():
            b.restyle("green" if k == key else "wood")
        c = self.content
        c.clear_widgets()
        if note:
            c.add_widget(wrap_label(note, 14))
        getattr(self, "_sec_" + key)(c)
        if not any(w.size_hint_y is not None for w in c.children):
            c.add_widget(Widget())                       # kısa bölüm üstten başlar, boşluk altta kalır

    def _heading(self, c, text):
        lb = Label(text=text, bold=True, color=GOLD, font_size=sp(17), size_hint_y=None, height=dp(26),
                   halign="left", valign="middle")
        lb.bind(size=lambda l, z: setattr(l, "text_size", z))      # v1.0.0.3.7: başlık kutunun içinde, solda
        c.add_widget(lb)

    def _scroll(self, c):
        # v1.0.0.3.7: liste tam boyunda; bölümün tamamı dıştaki kaydırmayla kayar (iç içe kaydırma yok)
        grid = GridLayout(cols=1, spacing=dp(6), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        c.add_widget(grid)
        return grid

    # --- Host: dünya seç
    def _sec_host(self, c):
        self._heading(c, "Bir dünyayı arkadaşına aç")
        c.add_widget(wrap_label("Desteklenen modlar: Sonsuz Hayatta Kalma, Normal, Barışçıl Keşif, Yaratıcı. "
                                "Acımasız ve Kıyamet'te çok oyunculu kapalı (kurallar çok oyunculuda adil uygulanamıyor).",
                                12, MUTED))
        grid = self._scroll(c)
        new = IconButton("sparkle", "Yeni dünya oluştur ve aç (Sonsuz)", kind="green", size_hint_y=None, height=dp(48))
        new.bind(on_release=lambda *a: self._host_new("infinite"))
        grid.add_widget(new)
        row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        for m in ("peaceful", "creative"):
            b = IconButton(MODE_ICON[m], "Yeni: %s" % MODES[m]["name"], kind="wood")
            b.bind(on_release=lambda btn, mm=m: self._host_new(mm))
            row.add_widget(b)
        grid.add_widget(row)
        worlds = self.app.store.list()
        if worlds:
            grid.add_widget(Label(text="Kayıtlı dünyalar", color=GOLD, size_hint_y=None, height=dp(24), bold=True))
        for w in worlds:
            modded = bool(w.get("mods"))
            ok = mp_allowed(w["mode"]) and not modded
            b = IconButton(MODE_ICON.get(w["mode"], "globe"), "%s  ·  %s  ·  Gün %d%s" % (
                w["name"], MODES.get(w["mode"], MODES["infinite"])["name"], w["day"],
                "  ·  Modlu (çok oyunculu kapalı)" if modded else
                ("" if ok else "  (çok oyunculu kapalı)")), kind="wood", size_hint_y=None, height=dp(46))
            if ok:
                b.bind(on_release=lambda btn, wid=w["id"]: self._host_saved(wid))
            else:
                b.opacity = 0.55
                note = "Modlu dünyalar çok oyunculuda desteklenmiyor." if modded else MP_BLOCKED.get(w["mode"], "")
                b.bind(on_release=lambda btn, msg=note: self.show("host", note=msg))
            grid.add_widget(b)

    def _sec_server(self, c):
        from ui.v1040_mp import server_section
        server_section(self, c)

    def _new_client(self):
        s = ClientSession(self.store.data["name"], self.store.data["token"])
        s.look = self.app.settings.get("look")               # 1.0.0.4: öteki oyuncular kendi karakterini görür
        return s

    def _host_new(self, mode, serve=False):
        from game.game_state import Game

        def gen():
            g = yield 0.05, "Dünya oluşturuluyor…", lambda: Game(mode=mode, name="%s'in dünyası" % self.store.data["name"]), 0.9
            wid = self.app.store.new_id(g.world_name)
            self.app.store.save(wid, g.to_save())
            return (g, wid)
        self.app.loading.run(gen(), lambda r: (self._serve if serve else self._open_lobby)(*r),
                             lambda e: self.app.goto("mp"))

    def _host_saved(self, wid, serve=False):
        from game.game_state import Game

        def gen():
            data = yield 0.05, "Dünya yükleniyor…", lambda: self.app.store.load(wid), 0.3
            if data is None:
                raise ValueError("kayıt okunamadı")
            if data.get("mods"):
                raise ValueError("Modlu dünyalar çok oyunculuda desteklenmiyor")
            g = yield 0.3, "Dünya yükleniyor…", lambda: Game.from_save(data), 0.95
            return (g, wid)
        self.app.loading.run(gen(), lambda r: (self._serve if serve else self._open_lobby)(*r),
                             lambda e: self.app.goto("mp"))

    def _serve(self, g, wid):
        """1.0.0.4 telefon sunucusu: dünya lobisiz açılır, sahibi hemen oynar, ötekiler istedikleri an girer."""
        app = self.app
        s = HostSession(g, self.store.data["name"], accept="ask", lobby=False,
                        save_fn=lambda: app.store.save(wid, g.to_save()))
        try:
            s.open_lan()
        except OSError as e:
            app.goto("mp")
            self.show("server", note="[color=ff9a88]Dünya açılamadı: %s[/color]" % e)
            return
        s.known = {f[0] for f in self.store.data["friends"]} if self.store.data["auto_accept_friends"] else set()
        s.serve = True
        self.store.add_history("Sunucu", g.world_name, "Bu telefon")
        app.game_screen.start(g, wid, session=s)
        app.sm.current = "game"
        g.msg("Dünyan açık. Adres: %s  ·  Şifre ya da davet için çok oyunculu göstergesine dokun." %
              ("  ".join(s.addresses()) or "Wi-Fi kapalı"), 8)

    def _open_lobby(self, g, wid):
        app = self.app
        s = HostSession(g, self.store.data["name"], accept="ask", lobby=True,
                        save_fn=lambda: app.store.save(wid, g.to_save()))
        try:
            s.open_lan()
        except OSError as e:
            app.goto("mp")
            self.show("host", note="[color=ff9a88]LAN açılamadı: %s[/color]" % e)
            return
        s.known = {f[0] for f in self.store.data["friends"]} if self.store.data["auto_accept_friends"] else set()
        self.lobby_session = s
        app.lobby_game = (g, wid)
        app.goto("mp")
        self.show("lobby")

    # --- lobi (Host ve misafir ortak)
    def _sec_lobby(self, c):
        s = self.lobby_session
        if s is None:
            self.show("host")
            return
        self._heading(c, "Lobi")
        self.lobby_info = wrap_label("", 14)
        c.add_widget(self.lobby_info)
        self.lobby_extra = BoxLayout(orientation="vertical", spacing=dp(5), size_hint_y=None)
        self.lobby_extra.bind(minimum_height=self.lobby_extra.setter("height"))
        sv = ScrollView(do_scroll_x=False)
        sv.add_widget(self.lobby_extra)
        c.add_widget(sv)
        row = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(8))
        self.ready_btn = IconButton("hand", "Hazırım", kind="wood")
        self.ready_btn.bind(on_release=lambda *a: self._toggle_ready())
        row.add_widget(self.ready_btn)
        if isinstance(s, HostSession):
            self.start_btn = IconButton("play", "Oyunu Başlat", kind="green")
            self.start_btn.bind(on_release=lambda *a: self._host_start())
            row.add_widget(self.start_btn)
        cancel = IconButton("back", "Lobiden Çık", kind="red")
        cancel.bind(on_release=lambda *a: self.cancel_lobby())
        row.add_widget(cancel)
        c.add_widget(row)
        self._lobby_sig = None
        self._refresh_lobby()

    def _refresh_lobby(self):
        s = self.lobby_session
        if s is None or not hasattr(self, "lobby_info"):
            return
        if isinstance(s, HostSession):
            info = s.lobby_info()
            ready = info["ready"]
            addrs = s.addresses()
            txt = ("[b]Dünya:[/b] %s   [b]Host:[/b] %s   [b]Mod:[/b] %s   [b]Seed:[/b] %s\n"
                   "[b]Oyuncular:[/b] %s  (%d/%d)   [b]Bağlantı:[/b] %s   [b]Durum:[/b] %s\n"
                   "[b]Hazır:[/b] %s   [b]Dünya:[/b] yüklendi\n"
                   "[color=f0c860]Aynı Wi-Fi:[/color] arkadaşın 'LAN Dünyalarını Tara' ile bulur ya da şu adresi girer: "
                   "[b]%s[/b]\n[color=f0c860]Oda kodu:[/color] [b]%s[/b]   %s") % (
                info["world"], info["host"], MODES[info["mode"]]["name"], info["seed"], ", ".join(info["players"]),
                len(info["players"]), info["max"], info["method"], info["status"],
                " · ".join(["Sen %s" % ("✓" if ready["host"] else "—")] +
                           ["%s %s" % (n, "✓" if on else "—") for n, on in info["readys"].items()]),
                "  ".join(addrs) or "ağ bulunamadı (Wi-Fi açık mı?)", s.code,
                ("· " + s.relay_status) if s.relay_status else "")
            self.lobby_info.text = txt.replace("✓", "Evet").replace("—", "Hayır")
            self.start_btn.disabled = not s.can_start()
            self.start_btn.opacity = 1 if s.can_start() else 0.6
            self.ready_btn.text = "Hazırım: Evet" if s.host_ready else "Hazırım"
            self.ready_btn.restyle("green" if s.host_ready else "wood")
            sig = (len(s.requests), bool(s.conn), tuple(sorted(s.perms.items())), s.accept,
                   bool(s.server and s.server.accepting), bool(s.relay_status), s.access_mode(), s.count())
            if sig != self._lobby_sig:
                self._lobby_sig = sig
                self._lobby_host_controls(s)
        else:
            lb = s.lobby or {}
            w = s.welcome or {}
            self.lobby_info.text = ("[b]Dünya:[/b] %s   [b]Host:[/b] %s   [b]Mod:[/b] %s   [b]Seed:[/b] %s\n"
                                    "[b]Oyuncular:[/b] %s   [b]Durum:[/b] %s\n[b]Hazır:[/b] Host %s · Sen %s\n"
                                    "Host oyunu başlatınca dünya yüklenecek.") % (
                w.get("world", "?"), w.get("host", "?"), MODES.get(w.get("mode"), {"name": "?"})["name"],
                w.get("seed", "?"), ", ".join(lb.get("players", [])), s.status,
                "Evet" if lb.get("ready", {}).get("host") else "Hayır", "Evet" if s.ready else "Hayır")
            others = [(n, on) for n, on in (lb.get("readys") or {}).items() if n != s.name]
            if others:
                self.lobby_info.text += "\n" + " · ".join("%s %s" % (n, "Evet" if on else "Hayır") for n, on in others)
            self.ready_btn.text = "Hazırım: Evet" if s.ready else "Hazırım"
            self.ready_btn.restyle("green" if s.ready else "wood")
            m = s.need_pw                                  # 1.0.0.4 şifreli dünya
            sig = (m["nonce"] if m and not s.password else None)
            if sig != self._lobby_sig:
                self._lobby_sig = sig
                self.lobby_extra.clear_widgets()
                if sig is not None:
                    from ui.v1040_mp import password_row
                    self.pw_in, self.pw_go = password_row(self.lobby_extra, s)

    def _lobby_host_controls(self, s):
        box = self.lobby_extra
        box.clear_widgets()
        for i, (conn, hello) in enumerate(s.requests):
            name = hello.get("name", "?")
            if name in getattr(s, "known", set()):
                Clock.schedule_once(lambda dt, ii=i: s.answer_request(ii, True), 0)
                continue
            row = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(6))
            row.add_widget(Label(text="[b]%s[/b] katılmak istiyor (%s)" % (name, conn.label), markup=True,
                                 color=CREAM))
            ok = IconButton("", "Kabul", kind="green", size_hint_x=None, width=dp(110))
            ok.bind(on_release=lambda b, ii=i: s.answer_request(ii, True))
            no = IconButton("", "Reddet", kind="red", size_hint_x=None, width=dp(110))
            no.bind(on_release=lambda b, ii=i: s.answer_request(ii, False))
            row.add_widget(ok)
            row.add_widget(no)
            box.add_widget(row)
        row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        acc = s.server and s.server.accepting
        b1 = IconButton("", "Bağlantı kabulü: %s" % ("Açık" if acc else "Kapalı"), kind="green" if acc else "wood")
        b1.bind(on_release=lambda *a: s.set_accepting(not (s.server and s.server.accepting)))
        b2 = IconButton("", "Onay: %s" % ("Her istek sorulur" if s.accept == "ask" else "Otomatik"), kind="wood")
        b2.bind(on_release=lambda *a: setattr(s, "accept", "auto" if s.accept == "ask" else "ask"))
        row.add_widget(b1)
        row.add_widget(b2)
        box.add_widget(row)
        from ui.v1040_mp import access_button                 # 1.0.0.4: şifreli dünya
        self.acc_btn = access_button(s, lambda: self._refresh_lobby(), size_hint_y=None, height=dp(44))
        box.add_widget(self.acc_btn)
        relay = self.store.data["relay"]
        if relay and not s.relay_status:
            rb = IconButton("globe", "İnternetten de aç (aracı sunucu: %s)" % relay, kind="wood",
                            size_hint_y=None, height=dp(44))
            rb.bind(on_release=lambda *a: s.open_relay(*self._split_host(relay, RELAY_PORT)))
            box.add_widget(rb)
        elif not relay:
            box.add_widget(wrap_label("İnternet üzerinden oynamak için Multiplayer Ayarları'na bir aracı sunucu "
                                      "adresi gir (bkz. Bağlantı Sorunlarını Giderme).", 12, MUTED))
        box.add_widget(Label(text="Arkadaşlarının izinleri", color=GOLD, bold=True, size_hint_y=None, height=dp(24)))
        grid = GridLayout(cols=3, spacing=dp(5), size_hint_y=None, height=dp(2 * 44 + 5))
        for k in PERM_KEYS:
            on = s.perms[k]
            dis = k == "creative" and s.g.mode != "creative"
            b = IconButton("", "%s: %s" % (PERM_NAMES[k], "Açık" if on else "Kapalı"), kind="green" if on else "wood")
            if dis:
                b.opacity = 0.5
                b.text = "%s: yok (mod)" % PERM_NAMES[k]
            else:
                b.bind(on_release=lambda btn, kk=k: s.set_perm(kk, not s.perms[kk]))
            grid.add_widget(b)
        box.add_widget(grid)

    @staticmethod
    def _split_host(text, default_port):
        text = text.strip()
        if ":" in text:
            h, p = text.rsplit(":", 1)
            try:
                return h, int(p)
            except ValueError:
                return text, default_port
        return text, default_port

    def _toggle_ready(self):
        s = self.lobby_session
        if isinstance(s, HostSession):
            s.set_ready(not s.host_ready)
        elif isinstance(s, ClientSession):
            s.set_ready(not s.ready)
        self._refresh_lobby()

    def _host_start(self):
        s = self.lobby_session
        if not isinstance(s, HostSession) or not s.start_game():
            return
        g, wid = self.app.lobby_game
        names = [ln.peer_name for ln in s.links]
        self.store.add_history("Host", ", ".join(names) or "?", s.method_name())
        for n in names:
            self.store.add_friend(n, s.method_name())
        self.lobby_session = None
        self.app.lobby_game = None
        self.app.game_screen.start(g, wid, session=s)
        self.app.sm.current = "game"

    def _client_enter(self, s):
        self.lobby_session = None
        try:
            g = s.build_game()
        except Exception as e:
            self.app.log_crash("%r" % e)
            self.show("join", note="[color=ff9a88]Dünya yüklenemedi: %s[/color]" % e)
            s.close("yüklenemedi")
            return
        w = s.welcome or {}
        self.store.add_history("Katıldı", w.get("host", "?"), s.addr[0] if s.addr else "?")
        self.store.add_friend(w.get("host", "?"), "%s" % (s.addr[1] if s.addr else "?"))
        self.app.game_screen.start(g, None, session=s)
        self.app.sm.current = "game"

    # --- katılma
    def _sec_join(self, c, prefill=None):
        self._heading(c, "Mevcut bir dünyaya katıl")
        c.add_widget(wrap_label("Aynı Wi-Fi ağındaysanız önce [b]LAN Dünyalarını Tara[/b]'yı dene. Bulunamazsa "
                                "arkadaşının lobide gördüğü adresi (IP ve port) buraya gir.", 13, MUTED))
        row = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(8))
        self.ip_in = wood_input("IP adresi (ör. 192.168.1.23)")
        self.port_in = wood_input("Port", size_hint_x=0.3)
        self.port_in.text = str(LAN_PORT)
        if prefill:
            self.ip_in.text = prefill
        row.add_widget(self.ip_in)
        row.add_widget(self.port_in)
        c.add_widget(row)
        go = IconButton("play", "Bağlan", kind="green", size_hint_y=None, height=dp(50))
        go.bind(on_release=lambda *a: self._join_ip(self.ip_in.text, self.port_in.text))
        c.add_widget(go)
        c.add_widget(Widget())

    def _join_ip(self, ip, port):
        ip = ip.strip()
        try:
            port = int(port.strip() or LAN_PORT)
        except ValueError:
            port = -1
        if not ip or not (0 < port < 65536):
            self.show("join", note="[color=ff9a88]Geçerli bir IP adresi ve port gir.[/color]")
            return
        s = self._new_client()
        s.connect_ip(ip, port)
        self.lobby_session = s
        self.show("lobby")

    def _sec_lan(self, c):
        self._heading(c, "Aynı ağdaki açık dünyalar")
        self.scan_status = wrap_label("Taranıyor… (aynı Wi-Fi'ye bağlı olmalısınız)", 13, MUTED)
        c.add_widget(self.scan_status)
        self.scan_grid = self._scroll(c)
        if self.scanner is None:
            from game.net.transport import Scanner
            self.scanner = Scanner()
            if self.scanner.error:
                self.scan_status.text = "[color=ff9a88]%s[/color]" % self.scanner.error
        self._fill_scan()

    def _fill_scan(self):
        if self.scanner is None or not hasattr(self, "scan_grid"):
            return
        self.scan_grid.clear_widgets()
        found = list(self.scanner.found.values())
        if not found and not self.scanner.error:
            self.scan_status.text = "Taranıyor… henüz dünya bulunamadı. Arkadaşın lobide mi? Aynı Wi-Fi'de misiniz?"
        for info in found:
            ok = info.get("open", True) and info.get("players", 1) < info.get("max", 6)
            b = IconButton(MODE_ICON.get(info.get("mode"), "globe"), "%s  ·  Host: %s  ·  %s  ·  %d/%d  ·  %s%s" % (
                str(info.get("name", "?"))[:30], str(info.get("host", "?"))[:18],
                MODES.get(info.get("mode"), {"name": "?"})["name"], info.get("players", 1), info.get("max", 6),
                info.get("ver", "?"), {"password": "  ·  Şifreli", "invite": "  ·  Davetli"}.get(info.get("lock"), "") + ("" if ok else "  (dolu/kapalı)")),
                kind="wood", size_hint_y=None, height=dp(50))
            if ok:
                b.bind(on_release=lambda btn, i=info: self._join_ip(i["ip"], str(i["port"])))
            self.scan_grid.add_widget(b)
        if found:
            self.scan_status.text = "%d dünya bulundu. Katılmak için dokun." % len(found)

    def _stop_scan(self):
        if self.scanner is not None:
            self.scanner.close()
            self.scanner = None

    def _sec_net(self, c):
        self._heading(c, "İnternet üzerinden katıl (Wi-Fi ya da mobil veri)")
        relay = self.store.data["relay"]
        c.add_widget(wrap_label(
            "Farklı ağlardaki iki cihaz çoğu zaman doğrudan bağlanamaz (modem NAT'ı, operatör CGNAT'ı). Bu yüzden "
            "internet bağlantısı bir [b]aracı sunucu[/b] üzerinden kurulur: Host lobide 'İnternetten de aç' der, "
            "sana bir oda kodu verir, sen kodu buraya girersin.\n"
            "[color=ff9a88]Bu Beta sürümünde herkese açık bir aracı sunucu çalışmıyor.[/color] Sunucu programı "
            "projede hazır (tools/relay_server.py); bir sunucuda çalıştırıp adresini Multiplayer Ayarları'na "
            "girmen gerekir. Host modem ayarlarından port yönlendirdiyse 'Mevcut Dünyaya Katıl' ile genel IP'ye "
            "doğrudan da bağlanılabilir.", 13, MUTED))
        row = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(8))
        self.relay_in = wood_input("Aracı sunucu (adres:port)")
        self.relay_in.text = relay
        self.code_in = wood_input("Oda kodu", size_hint_x=0.45)
        row.add_widget(self.relay_in)
        row.add_widget(self.code_in)
        c.add_widget(row)
        go = IconButton("globe", "Odaya Katıl", kind="green", size_hint_y=None, height=dp(50))
        go.bind(on_release=lambda *a: self._join_relay())
        c.add_widget(go)
        c.add_widget(Widget())

    def _join_relay(self):
        relay = self.relay_in.text.strip()
        code = self.code_in.text.strip().upper()
        if not relay or len(code) < 4:
            self.show("net", note="[color=ff9a88]Aracı sunucu adresini ve oda kodunu gir.[/color]")
            return
        self.store.data["relay"] = relay
        self.store.save()
        h, p = self._split_host(relay, RELAY_PORT)
        s = self._new_client()
        s.connect_relay(h, code, p)
        self.lobby_session = s
        self.show("lobby")

    def _sec_bt(self, c):
        """v0.5.1 Bluetooth (Classic RFCOMM, Android). Önce izin istenir, sonra eşleşmiş cihazlar listelenir."""
        from game.net import bt
        self._heading(c, "Bluetooth")
        ok, why = bt.adapter_state()
        c.add_widget(wrap_label(
            "1) İki telefonu önce Android [b]Bluetooth ayarlarından[/b] eşleştir.\n"
            "2) Host: dünyasını açıp [b]Duraklat > Bluetooth[/b] düğmesine dokunur.\n"
            "3) Sen: aşağıda Host'un telefonunu seç.\n"
            "[color=ffd27a]Beta: iki gerçek telefonda henüz doğrulanmadı; sorun olursa Wi-Fi (hotspot) kullan.[/color]",
            14))
        c.add_widget(wrap_label("[color=%s]%s[/color]" % ("a8f0a0" if ok else "ff9a88", why), 14))
        row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        rb = IconButton("reload", "Yenile", kind="wood")
        rb.bind(on_release=lambda *a: self._bt_refresh())
        sb = IconButton("bluetooth", "Bluetooth Ayarları", kind="wood")
        sb.bind(on_release=lambda *a: bt.open_settings())
        scan = IconButton("search", "Tara", kind="green")     # v1.0.0.3.4: eşleşmemiş cihazları da bul
        scan.bind(on_release=lambda *a: self._bt_scan())
        row.add_widget(rb)
        row.add_widget(scan)
        row.add_widget(sb)
        c.add_widget(row)
        if not ok:
            c.add_widget(Widget())
            return
        if not bt.has_permission():
            c.add_widget(wrap_label("[color=ffd27a]Eşleşmiş cihazları görmek için Bluetooth izni gerekiyor. "
                                    "Açılan pencerede 'İzin ver'e dokun.[/color]", 14))
            pb = IconButton("bluetooth", "İzin Ver", kind="green", size_hint_y=None, height=dp(50))
            pb.bind(on_release=lambda *a: self._bt_refresh())
            c.add_widget(pb)
            c.add_widget(Widget())
            if not getattr(self, "_bt_auto", False):          # yalnızca bir kez kendiliğinden sorulur
                self._bt_auto = True
                Clock.schedule_once(lambda dt: self._bt_refresh(), 0.3)
            return
        grid = self._scroll(c)
        devs = bt.bonded_devices()
        disc = getattr(self, "_bt_disc", None)
        if disc is not None:
            known = {a for _, a in devs}
            devs = devs + [(nm + "  (yeni)", ad) for ad, nm in disc.found.items() if ad not in known]
            if disc.running:
                grid.add_widget(wrap_label("[color=ffd27a]Yakındaki cihazlar taranıyor…[/color]", 14))
        if not devs:
            err = bt.last_error()
            grid.add_widget(wrap_label("Eşleşmiş cihaz bulunamadı. Telefonları Bluetooth ayarlarından eşleştirip "
                                       "'Yenile'ye dokun." + ("\n[color=ff9a88]%s[/color]" % err if err else ""), 14,
                                       MUTED))
        for name, addr in devs:
            b = IconButton("bluetooth", "%s  ·  %s" % (name, addr), kind="wood", size_hint_y=None, height=dp(50))
            b.bind(on_release=lambda btn, a=addr: self._join_bt(a))
            grid.add_widget(b)

    def _bt_scan(self):
        from game.net import bt

        def go(granted):
            if not granted:
                self.show("bt", note="[color=ff9a88]Bluetooth izni verilmedi.[/color]")
                return
            if getattr(self, "_bt_disc", None) is None:
                self._bt_disc = bt.Discovery()
            self._bt_disc.start()
            self.show("bt")
            for k in range(1, 7):                          # tarama sürerken listeyi yenile
                Clock.schedule_once(lambda dt: getattr(self, "section", "bt") == "bt" and self.show("bt"), 2.0 * k)
        bt.request_permissions(lambda gr: Clock.schedule_once(lambda dt: go(True), 0), scan=True)

    def _bt_refresh(self):
        from game.net import bt
        if getattr(self, "_bt_asking", False):
            return
        self._bt_asking = True

        def done(granted):
            self._bt_asking = False
            Clock.schedule_once(lambda dt: self.show("bt"), 0)
        bt.request_permissions(done)

    def _join_bt(self, addr):
        from game.net import bt

        def go(granted):
            if not granted:
                self.show("bt", note="[color=ff9a88]Bluetooth izni verilmedi.[/color]")
                return
            s = self._new_client()
            s.connect_bt(addr)
            self.lobby_session = s
            self.show("lobby")
        bt.request_permissions(lambda gr: Clock.schedule_once(lambda dt: go(gr), 0))

    def _sec_history(self, c):
        self._heading(c, "Bağlantı geçmişi")
        grid = self._scroll(c)
        h = self.store.data["history"]
        if not h:
            grid.add_widget(wrap_label("Henüz bir çok oyunculu oturum yok.", 14, MUTED))
        for t, kind, who, where in h:
            grid.add_widget(wrap_label("[b]%s[/b]  ·  %s  ·  %s  ·  %s" % (t, kind, who, where), 14))

    def _sec_friends(self, c):
        self._heading(c, "Kayıtlı arkadaşlar / cihazlar")
        c.add_widget(wrap_label("Birlikte oynadığın oyuncular burada tutulur. Host olduğunda bu kişilerin "
                                "istekleri (Ayarlar'da açıksa) otomatik kabul edilir. Yeniden bağlanma, "
                                "cihazına özel bir kimlik belirteciyle doğrulanır.", 12, MUTED))
        grid = self._scroll(c)
        fr = self.store.data["friends"]
        if not fr:
            grid.add_widget(wrap_label("Henüz kayıtlı arkadaş yok.", 14, MUTED))
        for name, where in fr:
            row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
            row.add_widget(Label(text="[b]%s[/b]  ·  %s" % (name, where), markup=True, color=CREAM))
            if where and where[0].isdigit():
                j = IconButton("play", "Katıl", kind="green", size_hint_x=None, width=dp(110))
                j.bind(on_release=lambda b, w=where: self.show("join", note="") or setattr(self.ip_in, "text", w))
                row.add_widget(j)
            rm = IconButton("", "Sil", kind="red", size_hint_x=None, width=dp(90))
            rm.bind(on_release=lambda b, n=name: (self.store.data.__setitem__(
                "friends", [f for f in self.store.data["friends"] if f[0] != n]), self.store.save(), self.show("friends")))
            row.add_widget(rm)
            grid.add_widget(row)

    def _sec_status(self, c):
        self._heading(c, "Bağlantı durumu")
        from game.net.transport import local_ips
        ips = local_ips()
        gs = self.app.game_screen
        sess = getattr(gs, "session", None)
        lines = ["[b]Bu cihazın yerel adresleri:[/b] %s" % (", ".join(ips) or "yok (Wi-Fi kapalı olabilir)"),
                 "[b]LAN portu:[/b] %d   [b]Keşif portu:[/b] %d (UDP)" % (LAN_PORT, LAN_PORT + 1),
                 "[b]Aracı sunucu:[/b] %s" % (self.store.data["relay"] or "ayarlanmadı"),
                 "[b]Etkin oturum:[/b] %s" % (sess.status if sess else "yok")]
        if sess is not None and getattr(sess, "conn", None):
            cn = sess.conn
            lines.append("[b]Gecikme:[/b] %s   [b]Gelen/giden veri:[/b] %.1f / %.1f KB" % (
                ("%d ms" % (sess.rtt * 1000)) if sess.rtt else "?", cn.bytes_in / 1024.0, cn.bytes_out / 1024.0))
        c.add_widget(wrap_label("\n".join(lines), 14))
        c.add_widget(Widget())

    def _sec_settings(self, c):
        self._heading(c, "Multiplayer ayarları")
        row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        self.name_in = wood_input("Oyuncu adın (diğer oyuncu bunu görür)")
        self.name_in.text = self.store.data["name"]
        row.add_widget(self.name_in)
        c.add_widget(row)
        row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        self.relay_set = wood_input("Aracı sunucu adresi (isteğe bağlı, adres:port)")
        self.relay_set.text = self.store.data["relay"]
        row.add_widget(self.relay_set)
        c.add_widget(row)
        auto = self.store.data["auto_accept_friends"]
        b = IconButton("", "Kayıtlı arkadaşları otomatik kabul et: %s" % ("Açık" if auto else "Kapalı"),
                       kind="green" if auto else "wood", size_hint_y=None, height=dp(42))
        b.bind(on_release=lambda *a: (self.store.data.__setitem__("auto_accept_friends", not auto), self.store.save(),
                                      self.show("settings")))
        c.add_widget(b)
        sv = IconButton("", "Kaydet", kind="green", size_hint_y=None, height=dp(42))
        sv.bind(on_release=lambda *a: self._save_settings())
        c.add_widget(sv)
        c.add_widget(wrap_label("Veri kullanımı (ölçülen değil, tahmini): oyun sırasında ~4–15 KB/sn; katılırken "
                                "dünya bir kez gönderilir (keşfedilen alana göre 50 KB – birkaç MB). Gerçek "
                                "değerler 'Bağlantı Durumu'nda görünür.", 12, MUTED))
        c.add_widget(Widget())

    def _save_settings(self):
        from game.net.protocol import clean_name
        name = clean_name(self.name_in.text, "")
        if not name:
            self.show("settings", note="[color=ff9a88]Bir oyuncu adı gir.[/color]")
            return
        self.store.data["name"] = name
        self.store.data["relay"] = self.relay_set.text.strip()
        self.store.save()
        self.show("host", note="[color=a8f0a0]Kaydedildi. Merhaba %s![/color]" % name)

    def _sec_help(self, c):
        self._heading(c, "Bağlantı sorunlarını giderme")
        grid = self._scroll(c)
        grid.add_widget(wrap_label(
            "[b]Dünya taramada görünmüyor[/b]\n• Cihazlar aynı Wi-Fi ağında mı? Misafir ağları ve bazı okul/iş "
            "ağları cihazların birbirini görmesini engeller ('istemci yalıtımı').\n• Host lobide mi ve 'Bağlantı "
            "kabulü' açık mı?\n• IP adresini elle girmeyi dene (lobide yazar).\n\n"
            "[b]Bağlanılamadı / zaman aşımı[/b]\n• Telefonların pil tasarrufu uygulamayı arka planda durdurabilir; "
            "oyunu açık tutun.\n• Mobil veriyle doğrudan bağlantı çoğu operatörde mümkün değildir (CGNAT); aracı "
            "sunucu gerekir.\n\n[b]Sürüm uyumsuz[/b]\n• Bütün cihazlara aynı APK sürümünü yükleyin.\n\n"
            "[b]Bağlantı koptu[/b]\n• Misafir 5 kez otomatik yeniden bağlanmayı dener. Envanteri ve konumu Host "
            "dünyasında saklanır; tekrar katılınca geri gelir.\n• Host oyunu kapatırsa oturum biter (Host devri "
            "yok: dünya Host'un cihazındadır).\n\n[b]Aracı sunucu kurmak[/b]\n• Herkese açık bir Linux "
            "sunucuda: python3 tools/relay_server.py --port 47812 (TCP 47812 açık olmalı). Adresi iki cihazda "
            "Multiplayer Ayarları'na gir. Sunucu oyun verisini yalnızca aktarır, saklamaz.", 14))


# ---------------------------------------------------------------------- oyun içi sohbet
class ChatPanel(ModalView):
    def __init__(self, screen, **kw):
        from ui.v1044_zoom import enter
        super().__init__(size_hint=(0.72, 0.94), auto_dismiss=True, background=ui_path("ui_panel_wood"),
                         border=PANEL_BORDER, background_color=(1, 1, 1, 1), overlay_color=(0, 0, 0, 0.35), **kw)
        enter(self)                                        # 1.0.0.4.4 Pencere içi boyutu
        self.screen = screen
        self.sess = screen.session
        root = BoxLayout(orientation="vertical", padding=(dp(20), dp(12)), spacing=dp(6))
        root.add_widget(title("Sohbet", 20))
        sv = ScrollView(do_scroll_x=False)
        self.log = wrap_label("", 14)
        sv.add_widget(self.log)
        self.sv = sv
        root.add_widget(sv)
        quick = GridLayout(cols=4, spacing=dp(4), size_hint_y=None, height=dp(2 * 34 + 4))
        for q in QUICK:
            b = IconButton("", q, kind="wood")
            b.bind(on_release=lambda btn, t=q: self._send(t))
            quick.add_widget(b)
        root.add_widget(quick)
        emo = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(4))
        for e in EMOJI:
            b = IconButton("", e, kind="wood")
            b.bind(on_release=lambda btn, t=e: setattr(self.inp, "text", self.inp.text + " " + t))
            emo.add_widget(b)
        root.add_widget(emo)
        coop = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(4))   # v1.0.0 yardımlaşma
        self.coop_btns = {}
        for key, txt, fn in (("give", "Seçili Eşyayı Ver", lambda: self._coop("give")),
                             ("heal", "Arkadaşını İyileştir", lambda: self._coop("heal")),
                             ("mark", "Ortak İşaret Bırak", self._mark)):
            b = IconButton("", txt, kind="green" if key != "mark" else "wood")
            b.bind(on_release=lambda btn, f=fn: f())
            coop.add_widget(b)
            self.coop_btns[key] = b
        root.add_widget(coop)
        self.coop_lbl = Label(text="", color=MUTED, font_size=sp(12), size_hint_y=None, height=dp(18))
        root.add_widget(self.coop_lbl)
        row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(6))
        self.inp = wood_input("Mesaj yaz…")
        self.inp.bind(on_text_validate=lambda *a: self._send(self.inp.text))
        send = IconButton("play", "Gönder", kind="green", size_hint_x=None, width=dp(130))
        send.bind(on_release=lambda *a: self._send(self.inp.text))
        row.add_widget(self.inp)
        row.add_widget(send)
        root.add_widget(row)
        self.add_widget(root)
        self._refresh()
        self._ev = Clock.schedule_interval(lambda dt: self._refresh(), 0.5)
        self.bind(on_dismiss=lambda *a: self._ev.cancel())

    def _coop(self, action):
        g = self.screen.game
        if g is None:
            return
        g.coop_action(action, g.hotbar_index if action == "give" else -1)
        if g.messages:
            self.coop_lbl.text = g.messages[-1][0]

    def _mark(self):
        g = self.screen.game
        if g is not None:
            g.add_custom_marker()
            if g.messages:
                self.coop_lbl.text = g.messages[-1][0]

    def _send(self, text):
        if text.strip():
            self.sess.say(text)
            self.inp.text = ""
            self._refresh()

    def _refresh(self):
        lines = ["[color=8fd0ff]%s[/color] [size=11sp][color=c8b898]%s[/color][/size]: %s" % (
            who, time.strftime("%H:%M", time.localtime(t)), msg.replace("[", "(").replace("]", ")"))
            for who, msg, t in self.sess.chat[-60:]]
        new = len(self.sess.chat) != getattr(self, "_n_chat", -1)
        self._n_chat = len(self.sess.chat)
        self.log.text = "\n".join(lines) or "[color=c8b898]Henüz mesaj yok. Hızlı mesajları kullanabilirsin.[/color]"
        if new and lines:                                # yeni mesaj gelince en sona iner
            Clock.schedule_once(lambda dt: setattr(self.sv, "scroll_y", 0 if self.log.height > self.sv.height else 1), 0.05)


class HostPanel(ModalView):
    """Oyun içinde Host: oyuncu, izinler, istekler, at (kick)."""

    def __init__(self, screen, **kw):
        from ui.v1044_zoom import enter
        super().__init__(size_hint=(0.7, 0.86), auto_dismiss=True, background=ui_path("ui_panel_wood"),
                         border=PANEL_BORDER, background_color=(1, 1, 1, 1), overlay_color=(0, 0, 0, 0.45), **kw)
        enter(self)                                        # 1.0.0.4.4 Pencere içi boyutu
        self.screen = screen
        self.s = screen.session
        self.remote = isinstance(self.s, ClientSession)      # 1.0.0.4: sahipsiz sunucuda yönetici
        if self.remote:
            self.s = self.s.admin
        box = BoxLayout(orientation="vertical", padding=(dp(20), dp(12)), spacing=dp(6))
        box.add_widget(title("Sunucu Yönetimi" if self.remote else "Çok Oyunculu (Host)", 20))
        self.root_ = BoxLayout(orientation="vertical", spacing=dp(6), size_hint_y=None)
        self.root_.bind(minimum_height=self.root_.setter("height"))
        sv = ScrollView(do_scroll_x=False, bar_width=dp(4))       # 1.0.0.4: 5 oyuncu ve istekler sığmazsa kayar
        sv.add_widget(self.root_)
        box.add_widget(sv)
        close = IconButton("back", "Kapat", kind="green", size_hint_y=None, height=dp(48))
        close.bind(on_release=lambda *a: self.dismiss())
        box.add_widget(close)
        self.add_widget(box)
        self.build()
        self._ev = Clock.schedule_interval(self._live, 0.5)
        self.bind(on_dismiss=lambda *a: self._ev.cancel())

    def _sig_now(self):
        s = self.s
        return (s.count(), len(s.requests), s.relay_status, s.access_mode(), tuple(s.out_names()),
                s.option("mp_sleep"), tuple(sorted(s.perms.items())))

    def _live(self, dt):
        if self.remote and not self.s.on:                    # bağlantı koptu ya da yetki bitti
            self.dismiss()
            return
        if self._sig_now() != getattr(self, "_sig", None):
            self.build()

    def build(self):
        s = self.s
        self._sig = self._sig_now()
        r = self.root_
        r.clear_widgets()
        r.add_widget(wrap_label("[b]Oyuncular:[/b] %d/%d   [b]Durum:[/b] %s\n[b]Adres:[/b] %s%s %s" % (
            s.count(), s.lobby_info()["max"], s.status, "  ".join(s.addresses()),
            "   [b]Oda kodu:[/b] %s" % s.code if s.code else "",
            ("· " + s.relay_status) if s.relay_status else ""), 13))
        # 1.0.0.4: her misafir kendi satırında; Çıkar yalnız onu çıkarır
        self.kick_btns = {}
        if s.links:
            pg = GridLayout(cols=2, spacing=dp(5), size_hint_y=None)
            pg.bind(minimum_height=pg.setter("height"))
            for ln in s.links:
                row = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(4))
                lb = Label(text="[b]%s[/b]  %s" % (ln.peer_name, ("%d ms" % (ln.rtt * 1000)) if ln.rtt else "…"),
                           markup=True, color=CREAM, font_size=sp(14), halign="left", valign="middle", shorten=True)
                lb.bind(size=lambda l, z: setattr(l, "text_size", z))
                k = IconButton("", "Çıkar", kind="red", size_hint_x=None, width=dp(78))
                k.bind(on_release=lambda btn, n=ln.peer_name: (s.kick(n), self.build()))
                row.add_widget(lb)
                row.add_widget(k)
                pg.add_widget(row)
                self.kick_btns[ln.peer_name] = k
            r.add_widget(pg)
        self.back_btns = {}
        if s.access_mode() != "invite":                      # davetli dünyada dönüş yeni kodla olur
            for n in s.out_names():
                row = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6))
                row.add_widget(wrap_label("[b]%s[/b] çıkarıldı, yeniden giremez." % n, 13))
                k = IconButton("", "Geri Al", kind="wood", size_hint_x=None, width=dp(110))
                k.bind(on_release=lambda btn, nn=n: (s.unblock(nn), self.build()))
                row.add_widget(k)
                r.add_widget(row)
                self.back_btns[n] = k
        for i, (conn, hello) in enumerate(s.requests):
            row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
            row.add_widget(Label(text="%s katılmak istiyor" % hello.get("name", "?"), color=CREAM))
            ok = IconButton("", "Kabul", kind="green", size_hint_x=None, width=dp(100))
            ok.bind(on_release=lambda b, ii=i: (s.answer_request(ii, True), self.build()))
            no = IconButton("", "Reddet", kind="red", size_hint_x=None, width=dp(100))
            no.bind(on_release=lambda b, ii=i: (s.answer_request(ii, False), self.build()))
            row.add_widget(ok)
            row.add_widget(no)
            r.add_widget(row)
        grid = GridLayout(cols=3, spacing=dp(5), size_hint_y=None, height=dp(2 * 44 + 5))
        for k in PERM_KEYS:
            on = s.perms[k]
            b = IconButton("", "%s: %s" % (PERM_NAMES[k], "Açık" if on else "Kapalı"), kind="green" if on else "wood")
            if k == "creative" and s.g.mode != "creative":
                b.opacity = 0.5
            else:
                b.bind(on_release=lambda btn, kk=k: (s.set_perm(kk, not s.perms[kk]), self.build()))
            grid.add_widget(b)
        r.add_widget(grid)
        row = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(6))
        if not self.remote:
            acc = s.server and s.server.accepting
            b1 = IconButton("", "Yeni bağlantı: %s" % ("Açık" if acc else "Kapalı"), kind="green" if acc else "wood")
            b1.bind(on_release=lambda *a: (s.set_accepting(not acc), self.build()))
            row.add_widget(b1)
        from ui.v1040_mp import access_button, ServerOptions
        self.acc_btn = access_button(s, self.build)
        row.add_widget(self.acc_btn)
        half = s.option("mp_sleep") == "half"                # 1.0.0.4 (kullanıcı): gece kaç kişi yatınca geçer
        self.sleep_btn = IconButton("bed", "Uyku: %s" % ("Yarısı" if half else "Herkes"), kind="wood")
        self.sleep_btn.bind(on_release=lambda *a: (s.set_options({"mp_sleep": "all" if half else "half"}), self.build()))
        row.add_widget(self.sleep_btn)
        if self.remote:
            self.opt_btn = IconButton("gears", "Oynanış Ayarları", kind="wood")
            self.opt_btn.bind(on_release=lambda *a: ServerOptions(s).open())
            row.add_widget(self.opt_btn)
        relay = getattr(self.screen.app, "mp_store", None)
        relay = relay.data["relay"] if relay else ""
        if relay and not s.relay_status:
            ib = IconButton("globe", "İnternetten aç", kind="wood")
            ib.bind(on_release=lambda *a: (s.open_relay(*MultiplayerScreen._split_host(relay, RELAY_PORT)),
                                           self.build()))
            row.add_widget(ib)
        r.add_widget(row)


class TakeoverPanel(ModalView):
    """v0.5.1 Host devri: Host ayrıldığında misafire dünyayı devralma seçeneği."""

    def __init__(self, app, snap, why, **kw):
        from ui.theme import IconButton
        from ui.hud import panel_bg
        from ui.v1044_zoom import enter
        super().__init__(size_hint=(0.62, 0.6), auto_dismiss=False, background_color=(0, 0, 0, 0),
                         overlay_color=(0, 0, 0, 0.55), **kw)
        enter(self)                                        # 1.0.0.4.4 Pencere içi boyutu
        self.app, self.snap = app, snap
        box = BoxLayout(orientation="vertical", padding=dp(18), spacing=dp(10))
        panel_bg(box, "ui_panel_wood")
        box.add_widget(Label(text="[b]Host ayrıldı[/b]", markup=True, color=GOLD, font_size=sp(22),
                             size_hint_y=None, height=dp(36)))
        box.add_widget(wrap_label(
            "Bağlantı sona erdi (%s).\n\nDünyanın elindeki güncel kopyasını kendi cihazına kaydedip "
            "[b]sen sürdürebilirsin[/b]: karakterin, çantan ve Host'tan gelen bütün değişiklikler korunur. "
            "Bu, Host'un dünyasından ayrı bir kopyadır; istersen sonra arkadaşını davet edip yeni Host sen olursun."
            % why, 15))
        row = BoxLayout(size_hint_y=None, height=dp(54), spacing=dp(10))
        yes = IconButton("play", "Devral ve Devam Et", kind="green")
        yes.bind(on_release=lambda *a: self._yes())
        no = IconButton("back", "Hayır", kind="red")
        no.bind(on_release=lambda *a: self.dismiss())
        row.add_widget(yes)
        row.add_widget(no)
        box.add_widget(row)
        self.add_widget(box)
        self.btn_yes = yes

    def _yes(self):
        self.dismiss()
        self.app.game_screen.takeover_world(self.snap)
