"""In-game JSON mod discovery and local activation controls."""

import threading

from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label

from game.mods import ModError, example_mods, fetch_catalog, fetch_package
from .hud import panel_bg
from .sidepanel import SidePanel, note
from .theme import IconButton, CREAM, MUTED


class ModManagerPanel(SidePanel):
    """Browse HTTPS JSON catalogs, install data-only mods, and select new-world mods.
    v1.0.0.3.4: solda bölümler, sağda içerik; her modun açıklaması tam görünür; sağ üstte arama ve Kapat."""
    TITLE = "Modlar"
    TABS = (("installed", "Yüklü Modlar", "book"), ("catalog", "Katalog", "store"),
            ("sources", "Kaynaklar", "web"), ("guide", "Kendi Modunu Yap", "hammer"))

    def __init__(self, app, **kwargs):
        self.app = app
        self.catalogs = {}
        self._busy = False
        super().__init__(**kwargs)
        self.status = Label(text="Hazır", color=MUTED, font_size=sp(13), halign="left", valign="middle",
                            size_hint_y=None, height=dp(24))
        self.status.bind(size=lambda l, s_: setattr(l, "text_size", s_))
        self.sub.parent.add_widget(self.status)
        self.show("installed")

    @property
    def rows(self):                          # eski adla uyumluluk
        return self.body

    def build_tab(self, key, add):
        if key == "guide":                       # v1.0.0.3.5: oyuncuların kendi modlarını yapma rehberi
            from game.mod_guide import SECTIONS
            from kivy.uix.label import Label as L_
            for head, text, code in SECTIONS:
                h = L_(text="[b]%s[/b]" % head, markup=True, color=(1, 0.86, 0.45, 1), font_size=sp(16),
                       size_hint_y=None, height=dp(30), halign="left", valign="middle")
                h.bind(size=lambda l, s_: setattr(l, "text_size", s_))
                h.search_text = head + " " + text
                add(h)
                n_ = note(text)
                n_.search_text = head + " " + text
                add(n_)
                if code:
                    c = note("[font=RobotoMono-Regular][color=c8e0a0]%s[/color][/font]" % code.replace("[", "&bl;")
                             .replace("]", "&br;"))
                    c.search_text = head + " " + code
                    add(c)
            return
        store = self.app.mod_store
        installed = {m["id"]: m for m in store.installed()}
        if key == "installed":
            add(note("Modlar yeni eşyalar, tarifler ve PNG görselleri taşıyabilir; çalıştırılabilir kod içeremez. "
                     "Açık modlar yeni oluşturulan dünyalara uygulanır."))
            ex = IconButton("", "Örnek modları kur", kind="green", size_hint_y=None, height=dp(46))
            ex.bind(on_release=lambda *a: self._install_examples())
            add(ex)
            enabled = store.enabled_ids()
            for mod_id, manifest in installed.items():
                selected = mod_id in enabled
                state = "Yeni dünyalar için açık" if selected else "Yeni dünyalar için kapalı"
                actions = [("Kapat" if selected else "Aç",
                            lambda mid=mod_id, on=not selected: self._toggle(mid, on),
                            "green" if selected else "wood"),
                           ("Kaldır", lambda mid=mod_id: self._remove(mid), "red")]
                add(self._row("%s  v%s" % (manifest["name"], manifest["version"]),
                              "%s\n%s · %d eşya · %d tarif" % (manifest.get("description") or "Açıklama yok.", state,
                                                               len(manifest.get("items", ())),
                                                               len(manifest["recipes"])), actions))
            if not installed:
                add(note("Henüz yüklü mod yok. Örnek modları kurabilir ya da Katalog'dan indirebilirsin."))
        elif key == "catalog":
            sync = IconButton("reload", "Kaynakları yenile", kind="wood", size_hint_y=None, height=dp(46))
            sync.bind(on_release=lambda *a: self._sync())
            add(sync)
            remote = [m for mid, m in self.catalogs.items() if mid not in installed or
                      installed[mid]["version"] != m["version"]]
            for manifest in remote:
                add(self._row("%s  v%s" % (manifest["name"], manifest["version"]),
                              "%s\n%d eşya · %d tarif" % (manifest.get("description") or "Açıklama yok.",
                                                          len(manifest.get("items", ())), len(manifest["recipes"])), [
                    ("İndir / Güncelle" if manifest.get("package_url") else "Yükle",
                     lambda m=manifest: self._install(m), "green")]))
            if not remote:
                add(note("Katalogda yeni mod yok. Kaynaklar bölümünden HTTPS JSON kataloğu ekleyip yenile."))
        else:
            from .frontend import wood_input
            row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(6))
            self.source_input = wood_input("HTTPS katalog adresi", size_hint_x=0.72)
            row.add_widget(self.source_input)
            b = IconButton("", "Kaynak ekle", kind="green", size_hint_x=0.28)
            b.bind(on_release=lambda *a: self._add_source())
            row.add_widget(b)
            add(row)
            for source in store.sources():
                add(self._row(source.get("name", "Mod kaynağı"), source["url"], [
                    ("Kaldır", lambda u=source["url"]: self._remove_source(u), "red")]))

    def _add_source(self):
        url = self.source_input.text.strip()
        try:
            added = self.app.mod_store.add_source(url)
        except ModError as exc:
            self.status.text = str(exc)
            return
        self.source_input.text = ""
        self.status.text = "Kaynak eklendi." if added else "Bu kaynak zaten kayıtlı."
        self._sync()

    def _install_examples(self):
        installed_ids = {m["id"] for m in self.app.mod_store.installed()}
        added = 0
        try:
            for manifest in example_mods():
                if manifest["id"] not in installed_ids:
                    self.app.mod_store.install(manifest)
                    added += 1
            self.status.text = ("%d örnek mod kuruldu. Denemek için modları Açıp yeni dünya oluştur."
                                % added if added else "Üç örnek mod zaten kurulu.")
        except ModError as exc:
            self.status.text = str(exc)
        self.refresh()

    def _sync(self):
        if self._busy:
            return
        sources = self.app.mod_store.sources()
        if not sources:
            self.status.text = "Önce HTTPS katalog adresi ekle."
            self.refresh()
            return
        self._busy = True
        self.status.text = "Kataloglar indiriliyor…"

        def work():
            found, errors = {}, []
            for source in sources:
                try:
                    for manifest in fetch_catalog(source["url"]):
                        found.setdefault(manifest["id"], manifest)
                except ModError as exc:
                    errors.append("%s: %s" % (source.get("name", "Kaynak"), exc))
            Clock.schedule_once(lambda dt: self._sync_done(found, errors), 0)

        threading.Thread(target=work, name="wildforge-mod-catalog", daemon=True).start()

    def _sync_done(self, found, errors):
        self._busy = False
        if found:
            self.catalogs = found
        if errors:
            self.status.text = " · ".join(errors[:2])[:240]
        else:
            self.status.text = "%d mod bulundu." % len(found)
        self.refresh()

    def _row(self, title, detail, buttons):
        """Bir mod satırı: ad, tam açıklama (kısaltılmaz, satıra sarılır) ve düğmeler."""
        row = BoxLayout(size_hint_y=None, height=dp(84), spacing=dp(8), padding=(dp(8), dp(6)))
        row.search_text = title + " " + detail
        panel_bg(row, "ui_panel_dark")
        labels = BoxLayout(orientation="vertical", spacing=dp(2))
        name = Label(text=title, color=CREAM, bold=True, font_size=sp(16), halign="left", valign="middle",
                     size_hint_y=None, height=dp(24))
        name.bind(size=lambda l, s_: setattr(l, "text_size", s_))
        description = Label(text=detail, color=(0.86, 0.8, 0.68, 1), font_size=sp(13), halign="left", valign="top")

        def fit(*a):
            description.text_size = (description.width, None)
            need = description.texture_size[1] + dp(24) + dp(18)
            row.height = max(dp(84), need)
        description.bind(width=fit, texture_size=fit)
        labels.add_widget(name)
        labels.add_widget(description)
        row.add_widget(labels)
        for text, fn, kind in buttons:
            button = IconButton("", text, kind=kind, size_hint_x=None, width=dp(118))
            button.bind(on_release=lambda _b, f=fn: f())
            row.add_widget(button)
        return row

    def _toggle(self, mod_id, enabled):
        try:
            self.app.mod_store.set_enabled(mod_id, enabled)
            if getattr(self.app, "sprites", None):
                self.app.sprites.load_mod_icons(self.app.mod_store)
            self.status.text = "Değişiklik yeni dünyalara uygulanacak."
        except ModError as exc:
            self.status.text = str(exc)
        self.refresh()

    def _install(self, manifest):
        if manifest.get("package_url"):
            if self._busy:
                return
            self._busy = True
            self.status.text = "%s indiriliyor…" % manifest["name"]

            def work():
                try:
                    package = fetch_package(manifest["package_url"])
                    result = self.app.mod_store.install_package(package)
                    message = "%s v%s yüklendi; yeni dünyalar için Aç'a dokun." % (
                        result["name"], result["version"])
                    error = None
                except ModError as exc:
                    message, error = str(exc), exc
                Clock.schedule_once(lambda dt: self._package_done(message, error), 0)

            threading.Thread(target=work, name="wildforge-mod-download", daemon=True).start()
            return
        try:
            self.app.mod_store.install(manifest)
            self.status.text = "Mod yüklendi. Yeni dünyalarda kullanmak için Aç'a dokun."
        except ModError as exc:
            self.status.text = str(exc)
        self.refresh()

    def _package_done(self, message, error):
        self._busy = False
        self.status.text = message
        if not error and getattr(self.app, "sprites", None):
            self.app.sprites.load_mod_icons(self.app.mod_store)
        self.refresh()

    def _remove(self, mod_id):
        if self.app.mod_store.remove(mod_id):
            self.status.text = "Mod kaldırıldı; kayıtlı dünyalardaki kopyalar korundu."
        self.refresh()

    def _remove_source(self, url):
        self.app.mod_store.remove_source(url)
        self.status.text = "Kaynak kaldırıldı."
        self.refresh()
