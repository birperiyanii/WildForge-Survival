"""In-game JSON mod discovery and local activation controls."""

import threading

from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView

from game.mods import ModError, example_mods, fetch_catalog, fetch_package
from .panels6 import WoodModal
from .theme import IconButton, CREAM, GOLD, MUTED


class ModManagerPanel(WoodModal):
    """Browse HTTPS JSON catalogs, install data-only mods, and select new-world mods."""

    def __init__(self, app, **kwargs):
        super().__init__(**kwargs)
        from .frontend import wood_input
        self.app = app
        self.catalogs = {}
        self._busy = False
        self.root_box.add_widget(Label(text="Mod Yöneticisi", color=GOLD, bold=True, font_size=sp(23),
                                       size_hint_y=None, height=dp(38)))
        self.root_box.add_widget(Label(
            text="Modları katalogdan indirip tek dokunuşla aç. Paketler yeni eşyalar, tarifler ve PNG görselleri "
                 "taşıyabilir; çalıştırılabilir kod içeremez. Modlar yeni dünyalara uygulanır.",
            color=CREAM, font_size=sp(13), size_hint_y=None, height=dp(50), halign="left", valign="middle"))
        source_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        self.source_input = wood_input("HTTPS katalog adresi", size_hint_x=0.78)
        source_row.add_widget(self.source_input)
        add = IconButton("", "Kaynak ekle", kind="green", size_hint_x=0.22)
        add.bind(on_release=lambda *a: self._add_source())
        source_row.add_widget(add)
        self.root_box.add_widget(source_row)
        example_row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        example_row.add_widget(Label(
            text="Canlı deneme için üç basit mod", color=MUTED, font_size=sp(12),
            halign="left", valign="middle"))
        examples = IconButton("", "Örnekleri kur", kind="green", size_hint_x=None, width=dp(150))
        examples.bind(on_release=lambda *a: self._install_examples())
        example_row.add_widget(examples)
        self.root_box.add_widget(example_row)
        action_row = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        self.status = Label(text="Hazır", color=MUTED, font_size=sp(13), halign="left", valign="middle")
        action_row.add_widget(self.status)
        sync = IconButton("", "Kaynakları yenile", kind="wood", size_hint_x=None, width=dp(180))
        sync.bind(on_release=lambda *a: self._sync())
        action_row.add_widget(sync)
        self.root_box.add_widget(action_row)
        self.scroll = ScrollView(do_scroll_x=False, bar_width=dp(5))
        self.rows = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(5))
        self.rows.bind(minimum_height=self.rows.setter("height"))
        self.scroll.add_widget(self.rows)
        self.root_box.add_widget(self.scroll)
        close = IconButton("back", "Kapat", kind="red", size_hint_y=None, height=dp(48))
        close.bind(on_release=lambda *a: self.dismiss())
        self.root_box.add_widget(close)
        self.refresh()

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
        row = BoxLayout(size_hint_y=None, height=dp(76), spacing=dp(8), padding=(dp(8), dp(4)))
        labels = BoxLayout(orientation="vertical", spacing=dp(2))
        name = Label(text=title, color=CREAM, bold=True, font_size=sp(15), halign="left", valign="middle",
                     shorten=True)
        description = Label(text=detail, color=MUTED, font_size=sp(11), halign="left", valign="top",
                            shorten=True)
        labels.add_widget(name)
        labels.add_widget(description)
        row.add_widget(labels)
        for text, fn, kind in buttons:
            button = IconButton("", text, kind=kind, size_hint_x=None, width=dp(118))
            button.bind(on_release=lambda _b, f=fn: f())
            row.add_widget(button)
        return row

    def refresh(self):
        self.rows.clear_widgets()
        store = self.app.mod_store
        sources = store.sources()
        if sources:
            self.rows.add_widget(Label(text="Kaynaklar", color=GOLD, font_size=sp(14), bold=True,
                                       size_hint_y=None, height=dp(28), halign="left"))
        for source in sources:
            self.rows.add_widget(self._row(source.get("name", "Mod kaynağı"), source["url"], [
                ("Kaldır", lambda u=source["url"]: self._remove_source(u), "red")]))
        installed = {m["id"]: m for m in store.installed()}
        enabled = store.enabled_ids()
        if installed:
            self.rows.add_widget(Label(text="Yüklü Modlar · yeni dünyalara uygulanır", color=GOLD,
                                       font_size=sp(14), bold=True, size_hint_y=None, height=dp(28), halign="left"))
        for mod_id, manifest in installed.items():
            selected = mod_id in enabled
            state = "Yeni dünyalar için açık" if selected else "Yeni dünyalar için kapalı"
            actions = [("Kapat" if selected else "Aç",
                        lambda mid=mod_id, on=not selected: self._toggle(mid, on),
                        "green" if selected else "wood")]
            actions.append(("Kaldır", lambda mid=mod_id: self._remove(mid), "red"))
            self.rows.add_widget(self._row("%s  v%s" % (manifest["name"], manifest["version"]),
                                           "%s · %d tarif" % (state, len(manifest["recipes"])), actions))
        remote = [m for mid, m in self.catalogs.items() if mid not in installed or
                  installed[mid]["version"] != m["version"]]
        if remote:
            self.rows.add_widget(Label(text="Katalogdaki Modlar", color=GOLD, font_size=sp(14), bold=True,
                                       size_hint_y=None, height=dp(28), halign="left"))
        for manifest in remote:
            self.rows.add_widget(self._row("%s  v%s" % (manifest["name"], manifest["version"]),
                                           "%s · %d eşya · %d tarif" % (manifest["description"],
                                               len(manifest.get("items", ())), len(manifest["recipes"])), [
                ("İndir / Güncelle" if manifest.get("package_url") else "Yükle",
                 lambda m=manifest: self._install(m), "green")]))
        if not installed and not remote:
            self.rows.add_widget(Label(text="Henüz mod yok. HTTPS JSON kataloğu ekleyip yenile.", color=MUTED,
                                       font_size=sp(14), size_hint_y=None, height=dp(54), halign="left"))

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
