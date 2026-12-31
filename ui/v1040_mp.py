"""1.0.0.4 çok oyunculu eklentileri (kullanıcı: "Hayır ekstra bir buton olacak çok oyunculunun içinde sadece" ve
"Normal çok oyunculu ayarlarını bozma bu arada"): mevcut bölümler yerinde kalır; tek ek düğme "Ücretsiz Sunucu Kur"
üç yolu gösterir (bu telefon, bilgisayar programı, sürekli açık online sunucu rehberi). Ayrıca şifreli dünya penceresi
ve şifre sorma satırı."""

import shlex

from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget

from game import config as C
from game.modes import MODES
from ui.hud import PANEL_BORDER
from ui.sprites import ui_path
from ui.theme import IconButton, title, CREAM, GOLD, MUTED

REPO = "https://github.com/birperiyanii/wildforge-survival"
CLOUD = "https://www.oracle.com/cloud/free/"
ACCESS_TXT = {"open": "Açık", "password": "Şifreli", "invite": "Davetli"}
ACCESS_ICON = {"open": "door", "password": "lock", "invite": "key"}


def release_url(name):
    return "%s/releases/download/v%s/%s" % (REPO, C.VERSION, name)


def guide_url():
    # aynı adda etiket de var: adres dalı açıkça gösterir
    return "%s/blob/refs/heads/v%s/docs/SUNUCU_REHBERI.md" % (REPO, C.VERSION)


def open_url(url):
    try:
        import webbrowser
        webbrowser.open(url)
        return True
    except Exception:
        return False


def copy(text):
    try:
        from kivy.core.clipboard import Clipboard
        Clipboard.copy(text)
        return True
    except Exception:
        return False


def setup_text(name, password, admin):
    """Bulut sunucusunun açılırken çalıştıracağı kurulum metni."""
    return "#!/bin/bash\ncurl -fsSL %s | bash -s -- %s %s %s %s\n" % (
        release_url("sunucu-kur.sh"), shlex.quote(name.strip()[:40] or "Wildera Sunucusu"),
        shlex.quote(password.strip()[:60]), C.VERSION, shlex.quote(admin.strip()[:60]))


def wrap(text, size=14, color=CREAM):
    from ui.multiplayer import wrap_label
    return wrap_label(text, size, color)


# ---------------------------------------------------------------------- şifreli dünya
class AccessPanel(ModalView):
    """Dünyaya giriş: Açık, Şifreli ya da Davetli (tek kullanımlık kod)."""

    def __init__(self, sess, on_done=None, **kw):
        from ui.v1044_zoom import enter
        super().__init__(size_hint=(0.6, 0.86), auto_dismiss=True, background=ui_path("ui_panel_wood"),
                         border=PANEL_BORDER, background_color=(1, 1, 1, 1), overlay_color=(0, 0, 0, 0.45), **kw)
        enter(self)                                        # 1.0.0.4.4 Pencere içi boyutu
        self.s, self.on_done = sess, on_done
        self.tab = sess.access_mode()
        root = BoxLayout(orientation="vertical", padding=(dp(22), dp(14)), spacing=dp(8))
        root.add_widget(title("Dünyaya Giriş", 20))
        row = GridLayout(cols=3, spacing=dp(6), size_hint_y=None, height=dp(46))
        self.tabs = {}
        for k, n in ACCESS_TXT.items():
            b = IconButton(ACCESS_ICON[k], n, kind="wood")
            b.bind(on_release=lambda btn, kk=k: self.show(kk))
            row.add_widget(b)
            self.tabs[k] = b
        root.add_widget(row)
        sv = ScrollView(do_scroll_x=False, bar_width=dp(4))
        self.body = GridLayout(cols=1, spacing=dp(8), size_hint_y=None)
        self.body.bind(minimum_height=self.body.setter("height"))
        sv.add_widget(self.body)
        root.add_widget(sv)
        self.btn_close = IconButton("back", "Kapat", kind="red", size_hint_y=None, height=dp(48))
        self.btn_close.bind(on_release=lambda *a: self.dismiss())
        root.add_widget(self.btn_close)
        self.add_widget(root)
        self.show(self.tab)
        self._ev = Clock.schedule_interval(self._live, 0.5)
        self.bind(on_dismiss=self._closed)

    def _closed(self, *a):
        self._ev.cancel()
        if self.on_done:
            self.on_done()

    def _live(self, dt):
        now = (self.s.access_mode(),) + tuple(self.s.invite_codes())
        if self._live_sig != now and (self.tab == "invite" or self._live_sig[0] != now[0]):   # biri kodu kullandı / değişti
            self.show(self.tab)

    def _btn(self, icon, text, fn, kind="green"):
        b = IconButton(icon, text, kind=kind, size_hint_y=None, height=dp(48))
        b.bind(on_release=lambda *a: fn())
        self.body.add_widget(b)
        return b

    def show(self, tab):
        from ui.frontend import wood_input
        self.tab = tab
        now = self.s.access_mode()
        self._sig = tuple(self.s.invite_codes())
        self._live_sig = (now,) + self._sig
        for k, b in self.tabs.items():
            b.restyle("green" if k == tab else "wood")
        c = self.body
        c.clear_widgets()
        state = "[color=ffd27a]Şu an: %s.[/color] " % ACCESS_TXT[now]
        self.btn_open = self.btn_set = self.btn_inv = self.btn_code = None
        self.code_btns = {}
        self.note = Label(text="", color=(1, 0.6, 0.53, 1), font_size=sp(13), size_hint_y=None, height=0)
        if tab == "open":
            c.add_widget(wrap(state + "Katılmak isteyenin isteği sana gelir ya da onay otomatikse "
                              "hemen kabul edilir.", 14))
            if now != "open":
                self.btn_open = self._btn("door", "Dünyayı Aç", lambda: self._set("open"))
        elif tab == "password":
            c.add_widget(wrap(state + "Şifreli dünyaya, senin koyduğun şifreyi yazan girer; ayrıca onay sorulmaz. "
                              "Şifreyi değiştirince içeridekiler çıkmaz.", 14))
            self.inp = wood_input("Yeni şifre", size_hint_y=None, height=dp(48))
            c.add_widget(self.inp)
            c.add_widget(self.note)
            self.btn_set = self._btn("lock", "Şifreyi Koy", self._password)
        else:
            c.add_widget(wrap(state + "Her kod bir kişiliktir ve bir kez çalışır. Giren arkadaşın sonra kodsuz "
                              "döner, çıkardığın oyuncuya yeni kod gerekir.", 14))
            if now != "invite":
                self.btn_inv = self._btn("key", "Dünyayı Davetli Yap", lambda: self._set("invite"))
                return
            self.btn_code = self._btn("key", "Yeni Davet Kodu", self._code)
            c.add_widget(self.note)
            for code in reversed(self._sig):
                row = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(6))
                row.add_widget(Label(text="[b]%s[/b]" % code, markup=True, color=CREAM, font_size=sp(20)))
                cp = IconButton("copy", "Kopyala", kind="wood", size_hint_x=0.7)
                cp.bind(on_release=lambda b, k=code: self._say("Kopyalandı: %s" % k if copy(k) else "Kopyalanamadı."))
                rm = IconButton("", "Sil", kind="red", size_hint_x=0.36)
                rm.bind(on_release=lambda b, k=code: (self.s.drop_invite(k), self._saved(), self.show("invite")))
                row.add_widget(cp)
                row.add_widget(rm)
                c.add_widget(row)
                self.code_btns[code] = (cp, rm)

    def _say(self, text):
        self.note.text, self.note.height = text, dp(20)

    def _saved(self):
        if self.s.save_fn:
            self.s.save_fn()

    def _set(self, mode):
        self.s.set_open() if mode == "open" else self.s.set_invite()
        self._saved()
        self.show(mode)

    def _password(self):
        t = self.inp.text.strip()
        if len(t) < 3:
            self._say("En az 3 karakter yaz.")
            return
        self.s.set_password(t)
        self._saved()
        self.dismiss()

    def _code(self):
        if self.s.new_invite() is None:
            self._say("Önce bekleyen kodlar kullanılsın ya da birini sil.")
            return
        self._saved()
        self.show("invite")


def access_button(sess, on_done, **kw):
    m = sess.access_mode()
    b = IconButton(ACCESS_ICON[m], "Dünyaya giriş: %s" % ACCESS_TXT[m], kind="wood" if m == "open" else "green", **kw)
    b.bind(on_release=lambda *a: AccessPanel(sess, on_done).open())
    return b


def password_row(box, sess):
    """Misafir: şifreli dünyanın şifresini ya da davet kodunu yazar."""
    from ui.frontend import wood_input
    left = (sess.need_pw or {}).get("left", 5)
    inv = (sess.need_pw or {}).get("kind") == "invite"
    if inv:
        box.add_widget(wrap("[color=ffd27a]Bu dünya davetli.[/color] Dünya sahibinin sana verdiği kodu yaz." if left >= 5
                            else "[color=ff9a88]Bu kod geçersiz ya da kullanılmış.[/color] Yeniden dene (%d hak kaldı)."
                            % left, 14))
    else:
        _pw_note(box, left)
    row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
    inp = wood_input("Davet kodu" if inv else "Şifre")
    go = IconButton("play", "Gir", kind="green", size_hint_x=0.3)
    send = lambda *a: inp.text.strip() and sess.send_password(inp.text)      # noqa: E731
    go.bind(on_release=send)
    inp.bind(on_text_validate=send)
    row.add_widget(inp)
    row.add_widget(go)
    box.add_widget(row)
    return inp, go


def _pw_note(box, left):
    box.add_widget(wrap("[color=ffd27a]Bu dünya şifreli.[/color] Dünya sahibinden aldığın şifreyi yaz." if left >= 5 else
                        "[color=ff9a88]Şifre yanlış.[/color] Yeniden dene (%d hak kaldı)." % left, 14))


# ---------------------------------------------------------------------- Ücretsiz Sunucu Kur
TABS = (("phone", "Bu Telefon", "hand"), ("pc", "Bilgisayar", "gears"), ("online", "Online Sunucu", "globe2"))


def server_section(mp, c):
    """MultiplayerScreen'in 'server' bölümü."""
    from ui.multiplayer import MODE_ICON
    tab = getattr(mp, "srv_tab", "online")
    mp._heading(c, "Ücretsiz sunucu kur")
    row = GridLayout(cols=3, spacing=dp(6), size_hint_y=None, height=dp(44))
    mp.srv_btns = {}
    for key, name, icon in TABS:
        b = IconButton(icon, name, kind="green" if key == tab else "wood")
        b.bind(on_release=lambda btn, k=key: (setattr(mp, "srv_tab", k), mp.show("server")))
        row.add_widget(b)
        mp.srv_btns[key] = b
    c.add_widget(row)
    {"phone": _phone, "pc": _pc, "online": _online}[tab](mp, c, MODE_ICON)
    c.add_widget(Widget())                       # kısa içerik üstten başlar


def _phone(mp, c, icons):
    from game.net.session import mp_allowed
    c.add_widget(wrap("Dünya bu telefonda açılır, sen de içinde oynarsın. Lobi beklenmez: arkadaşların istedikleri an "
                      "girip çıkar (en fazla 6 oyuncu). Oyun açık kaldığı sürece dünya da açık kalır; ekran bu sırada "
                      "kapanmaz, şarjda tutman iyi olur.", 14))
    c.add_widget(wrap("Aynı Wi-Fi'dekiler [b]Wi-Fi'de Dünya Ara[/b] ile bulur. Hangi dünya açılsın?", 13, MUTED))
    grid = mp._scroll(c)
    mp.srv_worlds = []
    b = IconButton("sparkle", "Yeni dünya aç (Normal)", kind="green", size_hint_y=None, height=dp(46))
    b.bind(on_release=lambda *a: mp._host_new("normal", serve=True))
    grid.add_widget(b)
    mp.srv_worlds.append(b)
    for w in mp.app.store.list():
        if not mp_allowed(w["mode"]) or w.get("mods"):
            continue
        b = IconButton(icons.get(w["mode"], "globe"), "%s  ·  %s  ·  Gün %d" % (
            w["name"], MODES.get(w["mode"], MODES["infinite"])["name"], w["day"]), kind="wood", size_hint_y=None,
            height=dp(46))
        b.bind(on_release=lambda btn, wid=w["id"]: mp._host_saved(wid, serve=True))
        grid.add_widget(b)
        mp.srv_worlds.append(b)


def _pc(mp, c, icons):
    c.add_widget(wrap(
        "Evdeki bir bilgisayar dünyayı sürekli açık tutar; program ücretsizdir ve ekran açmaz.\n\n"
        "[b]1.[/b] Bilgisayarda aşağıdaki adresi aç, [b]wildera-sunucu-%s.zip[/b] dosyasını indirip klasöre çıkar.\n"
        "[b]2.[/b] Windows'ta python.org'dan Python kur, sonra [b]Baslat-Windows.bat[/b] dosyasına çift tıkla. "
        "Linux ve macOS'ta [b]baslat.sh[/b] dosyasını çalıştır.\n"
        "[b]3.[/b] Dünyanın adını, modunu, giriş ve yönetici şifresini yaz. Pencerede adres ve port görünür.\n"
        "[b]4.[/b] Aynı evdekiler [b]Wi-Fi'de Dünya Ara[/b] ile girer. Başka evlerden girilecekse modemde TCP 47810 "
        "portunu bu bilgisayara yönlendir." % C.VERSION, 14))
    _links(mp, c, (("Program Adresini Kopyala", "copy", lambda: _copied(mp, release_url("wildera-sunucu-%s.zip" % C.VERSION))),
                   ("İndirme Sayfasını Aç", "globe", lambda: open_url("%s/releases/tag/v%s" % (REPO, C.VERSION)))))


def _online(mp, c, icons):
    from ui.frontend import wood_input
    c.add_widget(wrap(
        "Dünya internette kalır, sahibi yoktur: herkes istediği an girer, kimsenin cihazı açık durmaz. Bunun için kendi "
        "adına ücretsiz bir bulut hesabı açılır. Adımları bilgisayarda yapmak daha kolaydır.", 14))
    c.add_widget(wrap(
        "[b]1. Hesap aç.[/b] Oracle Cloud'un sitesinde [b]Start for free[/b]'ye bas. Kimlik doğrulaması için banka ya da "
        "kredi kartı ister; Oracle'a göre ücretsiz sınırlar içinde ücret alınmaz. 18 yaşından küçüksen hesabı bir "
        "büyüğün açsın.\n\n"
        "[b]2. Ad ve şifreleri belirle.[/b] Kurulum metni bunlarla hazırlanır:", 14))
    row = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(8))
    mp.srv_name = wood_input("Dünyanın adı")
    mp.srv_name.text = getattr(mp, "_srv_name", "Wildera Sunucusu")
    mp.srv_pw = wood_input("Giriş şifresi")
    mp.srv_pw.text = getattr(mp, "_srv_pw", "")
    mp.srv_name.bind(text=lambda w, t: setattr(mp, "_srv_name", t))
    mp.srv_pw.bind(text=lambda w, t: setattr(mp, "_srv_pw", t))
    row.add_widget(mp.srv_name)
    row.add_widget(mp.srv_pw)
    c.add_widget(row)
    mp.srv_adm = wood_input("Yönetici şifresi", size_hint_y=None, height=dp(46))
    mp.srv_adm.text = getattr(mp, "_srv_adm", "")
    mp.srv_adm.bind(text=lambda w, t: setattr(mp, "_srv_adm", t))
    c.add_widget(mp.srv_adm)
    c.add_widget(wrap("Giriş şifresini arkadaşlarına verirsin. Yönetici şifresi sende kalır: oyunda onu yazan oyuncu "
                      "çıkarır ve ayarları değiştirir.", 12, MUTED))
    _links(mp, c, (("Kurulum Metnini Kopyala", "copy", lambda: _copy_setup(mp)),))
    c.add_widget(wrap(
        "[b]3. Sunucuyu oluştur.[/b] [b]Create a VM instance[/b]'a bas ve şunları seç:\n"
        "• Image: [b]Canonical Ubuntu[/b] · Shape: üstünde [b]Always Free-eligible[/b] yazan (Ampere A1 daha rahat çalışır)\n"
        "• Networking: [b]Create new virtual cloud network[/b] ve [b]Assign a public IPv4 address[/b]\n"
        "• Advanced options, Management, [b]Initialization script[/b]: kopyaladığın metni yapıştır; yalnız dosya "
        "istiyorsa metni [b]kur.sh[/b] adıyla kaydedip o dosyayı seç\n"
        "• SSH anahtarını indirip sakla, sonra [b]Create[/b]\n\n"
        "[b]4. Kapıyı aç.[/b] Networking, Virtual Cloud Networks, kendi ağın, alt ağın (subnet), [b]Default Security "
        "List[/b], [b]Add Ingress Rules[/b]: Source CIDR [b]0.0.0.0/0[/b], IP Protocol [b]TCP[/b], Destination Port "
        "[b]47810[/b].\n\n"
        "[b]5. Gir.[/b] Birkaç dakika sonra sunucunun sayfasındaki [b]Public IP address[/b] değerini oyunda "
        "[b]IP ile Katıl[/b]'a yaz, port 47810 kalsın. Aynı adresi ve şifreyi arkadaşlarına ver.", 14))
    c.add_widget(wrap(
        "Bilmen gerekenler: Oracle uzun süre boş duran ücretsiz sunucuyu geri alabilir; o zaman dünya da gider. Rehberin "
        "sonunda dünyayı yedekleme anlatılır. Oyunun yeni sürümü çıkınca sunucunun da güncellenmesi gerekir.", 12, MUTED))
    _links(mp, c, (("Oracle Cloud'u Aç", "globe", lambda: open_url(CLOUD)),
                   ("Rehberi Tarayıcıda Aç", "book", lambda: open_url(guide_url())),
                   ("Rehber Adresini Kopyala", "copy", lambda: _copied(mp, guide_url()))))


def _links(mp, c, items):
    row = GridLayout(cols=len(items), spacing=dp(6), size_hint_y=None, height=dp(46))
    for text, icon, fn in items:
        b = IconButton(icon, text, kind="wood")
        b.bind(on_release=lambda btn, f=fn: f())
        row.add_widget(b)
        mp.srv_btns[text] = b
    c.add_widget(row)
    if not any(getattr(w, "_srv_note", False) for w in c.children):
        n = Label(text="", markup=True, color=GOLD, font_size=sp(13), size_hint_y=None, height=dp(20))
        n._srv_note = True
        c.add_widget(n)
        mp.srv_note = n


def _copied(mp, text):
    mp.srv_note.text = "Kopyalandı." if copy(text) else "Kopyalanamadı."
    mp.srv_copied = text


def _copy_setup(mp):
    if len(mp.srv_pw.text.strip()) < 3:
        mp.srv_note.text = "[color=ff9a88]Önce en az 3 karakterlik bir şifre yaz: adresi bulan herkes girmesin.[/color]"
        return
    if len(mp.srv_adm.text.strip()) < 3 or mp.srv_adm.text.strip() == mp.srv_pw.text.strip():
        mp.srv_note.text = "[color=ff9a88]Giriş şifresinden farklı, en az 3 karakterlik bir yönetici şifresi yaz.[/color]"
        return
    _copied(mp, setup_text(mp.srv_name.text, mp.srv_pw.text, mp.srv_adm.text))
    mp.srv_note.text = "Kurulum metni kopyalandı. Bilgisayarda yapıyorsan metni kendine gönder."


# ---------------------------------------------------------------------- sahipsiz sunucuda yönetici
class AdminLogin(ModalView):
    """Sunucudaki oyuncular ve yönetici girişi."""

    def __init__(self, screen, **kw):
        from ui.frontend import wood_input
        from ui.v1044_zoom import enter, pre
        pre()
        super().__init__(size_hint=(0.56, None), height=dp(290), auto_dismiss=True, background=ui_path("ui_panel_wood"),
                         border=PANEL_BORDER, background_color=(1, 1, 1, 1), overlay_color=(0, 0, 0, 0.45), **kw)
        enter(self)                                        # 1.0.0.4.4 Pencere içi boyutu
        self.screen, self.a = screen, screen.session.admin
        root = BoxLayout(orientation="vertical", padding=(dp(22), dp(14)), spacing=dp(8))
        root.add_widget(title("Sunucu", 20))
        names = [screen.session.name] + list(screen.session.peers)
        root.add_widget(wrap("[b]Oyuncular:[/b] %s\nBu dünyanın sahibi yok. Oyuncu çıkarmak ve ayarları değiştirmek için "
                             "yönetici şifresini yaz." % ", ".join(names), 14))
        self.inp = wood_input("Yönetici şifresi", size_hint_y=None, height=dp(48))
        self.inp.bind(on_text_validate=lambda *a: self._go())
        root.add_widget(self.inp)
        self.note = Label(text="", color=(1, 0.6, 0.53, 1), font_size=sp(13), size_hint_y=None, height=dp(20))
        root.add_widget(self.note)
        row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        self.btn_go = IconButton("key", "Yönetici Girişi", kind="green")
        self.btn_go.bind(on_release=lambda *a: self._go())
        self.btn_close = IconButton("back", "Kapat", kind="red")
        self.btn_close.bind(on_release=lambda *a: self.dismiss())
        row.add_widget(self.btn_go)
        row.add_widget(self.btn_close)
        root.add_widget(row)
        root.add_widget(Widget())
        self.add_widget(root)
        self._ev = Clock.schedule_interval(self._live, 0.2)
        self.bind(on_dismiss=lambda *a: self._ev.cancel())

    def _go(self):
        if self.inp.text.strip():
            self.a.login(self.inp.text)

    def _live(self, dt):
        self.note.text = self.a.note
        if self.a.on:
            self.dismiss()
            self.screen.open_host_panel()


class ServerOptions(ModalView):
    """Yönetici: kayıtlı dünyada değiştirilebilen oynanış ayarları."""

    def __init__(self, host, **kw):
        from ui.panels6 import option_rows
        from ui.v1044_zoom import enter
        super().__init__(size_hint=(0.86, 0.94), auto_dismiss=True, background=ui_path("ui_panel_wood"),
                         border=PANEL_BORDER, background_color=(1, 1, 1, 1), overlay_color=(0, 0, 0, 0.45), **kw)
        enter(self)                                        # 1.0.0.4.4 Pencere içi boyutu
        self.host = host
        self.values = host.options()
        self.first = dict(self.values)
        root = BoxLayout(orientation="vertical", padding=(dp(22), dp(14)), spacing=dp(8))
        root.add_widget(title("Oynanış Ayarları", 20))
        sv = ScrollView(do_scroll_x=False, bar_width=dp(4))
        self.rows = option_rows(self.values, list(self.values))
        sv.add_widget(self.rows)
        root.add_widget(sv)
        row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        self.btn_cancel = IconButton("back", "Vazgeç", kind="wood")
        self.btn_cancel.bind(on_release=lambda *a: self.dismiss())
        self.btn_save = IconButton("save", "Kaydet", kind="green")
        self.btn_save.bind(on_release=lambda *a: self._save())
        row.add_widget(self.btn_cancel)
        row.add_widget(self.btn_save)
        root.add_widget(row)
        self.add_widget(root)

    def _save(self):
        d = {k: v for k, v in self.values.items() if v != self.first.get(k)}
        if d:
            self.host.set_options(d)
        self.dismiss()


# ---------------------------------------------------------------------- oyun içi gösterge
def plate_text(g, sess):
    """Sağ üstteki çok oyunculu göstergesi: en yakın oyuncu, uzaklığı ve kaç kişi olduğu."""
    import math
    peers = [r for r in g.remote_players.values()]
    if not peers:
        return None
    p = g.player
    rp = min(peers, key=lambda r: (not r.connected, r.layer != getattr(g, "depth", 0),
                                   (r.x - p.x) ** 2 + (r.y - p.y) ** 2))
    if not rp.connected:
        state = "[color=ff9a88]bağlantı koptu[/color]"
    else:
        rtt = sess.rtt if getattr(g, "is_client", False) else (sess.players.get(rp.name) or 0)
        col = "a8f0a0" if (rtt or 0) < 0.15 else ("ffd27a" if rtt < 0.4 else "ff9a88")
        state = "[color=%s]%s[/color]" % (col, ("%d ms" % (rtt * 1000)) if rtt else "…")
    where = "%d m" % (math.hypot(rp.x - p.x, rp.y - p.y) / 32.0) if rp.layer == getattr(g, "depth", 0) else "başka kat"
    more = "  [color=ffd27a]+%d[/color]" % (len(peers) - 1) if len(peers) > 1 else ""
    return "[b]%s[/b]%s  %s  %s" % (rp.name, more, where, state)


def keep_awake(on):
    """Bu telefon sunucuyken ekran kendiliğinden kapanmaz."""
    try:
        from kivy.core.window import Window
        Window.allow_screensaver = not on
    except Exception:
        pass
