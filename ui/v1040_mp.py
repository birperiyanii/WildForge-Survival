"""1.0.0.4 çok oyunculu eklentileri (kullanıcı: "Hayır ekstra bir buton olacak çok oyunculunun içinde sadece" ve
"Normal çok oyunculu ayarlarını bozma bu arada"): mevcut bölümler yerinde kalır; tek ek düğme "Ücretsiz Sunucu Kur"
üç yolu gösterir (bu telefon, bilgisayar programı, sürekli açık online sunucu rehberi). Ayrıca şifreli dünya penceresi
ve şifre sorma satırı."""

import shlex

from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.widget import Widget

from game import config as C
from game.modes import MODES
from ui.hud import PANEL_BORDER
from ui.sprites import ui_path
from ui.theme import IconButton, title, CREAM, GOLD, MUTED

REPO = "https://github.com/birperiyanii/wildforge-survival"
CLOUD = "https://www.oracle.com/cloud/free/"
ACCESS_TXT = {"open": "Açık", "password": "Şifreli"}


def release_url(name):
    return "%s/releases/download/v%s/%s" % (REPO, C.VERSION, name)


def guide_url():
    return "%s/blob/v%s/docs/SUNUCU_REHBERI.md" % (REPO, C.VERSION)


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


def setup_text(name, password):
    """Bulut sunucusunun açılırken çalıştıracağı kurulum metni."""
    return "#!/bin/bash\ncurl -fsSL %s | bash -s -- %s %s %s\n" % (
        release_url("sunucu-kur.sh"), shlex.quote(name.strip()[:40] or "Wildera Sunucusu"),
        shlex.quote(password.strip()[:60]), C.VERSION)


def wrap(text, size=14, color=CREAM):
    from ui.multiplayer import wrap_label
    return wrap_label(text, size, color)


# ---------------------------------------------------------------------- şifreli dünya
class AccessPanel(ModalView):
    """Dünyaya giriş: Açık ya da Şifreli."""

    def __init__(self, sess, on_done=None, **kw):
        from ui.frontend import wood_input
        super().__init__(size_hint=(0.56, None), height=dp(296), auto_dismiss=True, background=ui_path("ui_panel_wood"),
                         border=PANEL_BORDER, background_color=(1, 1, 1, 1), overlay_color=(0, 0, 0, 0.45), **kw)
        self.s, self.on_done = sess, on_done
        root = BoxLayout(orientation="vertical", padding=(dp(22), dp(14)), spacing=dp(8))
        root.add_widget(title("Dünyaya Giriş", 20))
        now = sess.access_mode()
        root.add_widget(wrap("Şu an: [b]%s[/b]. Şifreli dünyaya, senin koyduğun şifreyi yazan girer; ayrıca onay "
                             "sorulmaz. Şifreyi değiştirince içeridekiler çıkmaz." % ACCESS_TXT[now], 14))
        self.inp = wood_input("Yeni şifre", size_hint_y=None, height=dp(48))
        root.add_widget(self.inp)
        self.note = Label(text="", color=(1, 0.6, 0.53, 1), font_size=sp(13), size_hint_y=None, height=dp(20))
        root.add_widget(self.note)
        row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        self.btn_set = IconButton("lock", "Şifreyi Koy", kind="green")
        self.btn_set.bind(on_release=lambda *a: self._set())
        row.add_widget(self.btn_set)
        self.btn_open = IconButton("door", "Şifreyi Kaldır", kind="wood")
        self.btn_open.bind(on_release=lambda *a: self._open())
        if now == "password":
            row.add_widget(self.btn_open)
        cl = IconButton("back", "Kapat", kind="red")
        cl.bind(on_release=lambda *a: self.dismiss())
        row.add_widget(cl)
        root.add_widget(row)
        root.add_widget(Widget())
        self.add_widget(root)

    def _set(self):
        t = self.inp.text.strip()
        if len(t) < 3:
            self.note.text = "En az 3 karakter yaz."
            return
        self.s.set_password(t)
        self._end()

    def _open(self):
        self.s.set_open()
        self._end()

    def _end(self):
        if self.s.save_fn:
            self.s.save_fn()
        self.dismiss()
        if self.on_done:
            self.on_done()


def access_button(sess, on_done, **kw):
    m = sess.access_mode()
    b = IconButton("lock" if m == "password" else "door", "Dünyaya giriş: %s" % ACCESS_TXT[m],
                   kind="green" if m == "password" else "wood", **kw)
    b.bind(on_release=lambda *a: AccessPanel(sess, on_done).open())
    return b


def password_row(box, sess):
    """Misafir: şifreli dünyanın şifresini yazar."""
    from ui.frontend import wood_input
    left = (sess.need_pw or {}).get("left", 5)
    box.add_widget(wrap("[color=ffd27a]Bu dünya şifreli.[/color] Dünya sahibinden aldığın şifreyi yaz." if left >= 5 else
                        "[color=ff9a88]Şifre yanlış.[/color] Yeniden dene (%d hak kaldı)." % left, 14))
    row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
    inp = wood_input("Şifre")
    go = IconButton("play", "Gir", kind="green", size_hint_x=0.3)
    send = lambda *a: inp.text.strip() and sess.send_password(inp.text)      # noqa: E731
    go.bind(on_release=send)
    inp.bind(on_text_validate=send)
    row.add_widget(inp)
    row.add_widget(go)
    box.add_widget(row)
    return inp, go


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
        "[b]3.[/b] Dünyanın adını, modunu ve şifresini yaz. Pencerede adres ve port görünür.\n"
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
        "[b]2. Ad ve şifre belirle.[/b] Kurulum metni bunlarla hazırlanır:", 14))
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
    _copied(mp, setup_text(mp.srv_name.text, mp.srv_pw.text))
    mp.srv_note.text = "Kurulum metni kopyalandı. Bilgisayarda yapıyorsan metni kendine gönder."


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
