"""WildForge Survival — giriş noktası.  Masaüstü: python main.py
Kontroller (masaüstü test için): WASD/oklar hareket, E/Space etkileşim (basılı tut),
F kullan, 1-6 hızlı erişim, I envanter, C üretim, Esc duraklat."""

import os

from kivy.config import Config
Config.set("graphics", "resizable", "1")
Config.set("input", "mouse", "mouse,multitouch_on_demand")

from kivy.app import App
from kivy.clock import Clock
from kivy.core.audio import SoundLoader
from kivy.core.window import Window, Keyboard
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import ScreenManager, Screen, NoTransition
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

from game import config as C
from game.game_state import Game, HOTBAR
from game.items import ITEMS
from game.save import write_save, read_save, save_exists
from ui.hud import Joystick, StatBars, SlotView, round_button, flat_button
from ui.panels import InventoryPanel, CraftPanel, ChestPanel, PauseMenu, DeathPanel, CampfirePanel, HealthPanel
from ui.build import BuildBar
from ui.renderer import WorldView
from ui.sprites import Sprites

KEYNAMES = {v: k for k, v in Keyboard.keycodes.items()}
KEYS_MOVE = {"w": (0, 1), "up": (0, 1), "s": (0, -1), "down": (0, -1),
             "a": (-1, 0), "left": (-1, 0), "d": (1, 0), "right": (1, 0)}


class GameScreen(Screen):
    def __init__(self, app, **kw):
        super().__init__(name="game", **kw)
        self.app = app
        self.game = None
        self.panel = None
        self.keys = set()
        self.autosave_t = 0.0
        self._inv_version = -1
        self._hot_index = -1
        root = FloatLayout()
        self.add_widget(root)
        self.view = WorldView(app.sprites, size_hint=(1, 1))
        root.add_widget(self.view)

        self.bars = StatBars(size_hint=(None, None), size=(dp(230), dp(122)), pos_hint={"x": 0.01, "top": 0.98})
        root.add_widget(self.bars)
        self.cond_btn = Button(text="", markup=True, font_size=sp(12), size_hint=(None, None), size=(dp(230), dp(40)),
                               pos_hint={"x": 0.01, "top": 0.98 - 0.0}, background_normal="",
                               background_color=(0, 0, 0, 0.35), halign="left", valign="middle")
        self.cond_btn.bind(size=lambda l, s: setattr(l, "text_size", (s[0] - dp(10), s[1])))
        self.cond_btn.bind(on_release=lambda *a: self.open_panel(HealthPanel(self)))
        self.bars.bind(y=lambda b, y: setattr(self.cond_btn, "top", y - dp(4)))
        self.cond_btn.pos_hint = {"x": 0.01}
        root.add_widget(self.cond_btn)
        self.clock = Label(text="", font_size=sp(15), bold=True, size_hint=(None, None), size=(dp(260), dp(44)),
                           halign="center", valign="top",
                           pos_hint={"center_x": 0.5, "top": 0.99}, outline_width=2, outline_color=(0, 0, 0, 1))
        self.clock.bind(size=lambda l, s: setattr(l, "text_size", s))
        root.add_widget(self.clock)
        self.msg_lbl = Label(text="", font_size=sp(15), size_hint=(0.6, None), height=dp(80), halign="center",
                             valign="top", pos_hint={"center_x": 0.5, "top": 0.93}, outline_width=2,
                             outline_color=(0, 0, 0, 1))
        self.msg_lbl.bind(size=lambda l, s: setattr(l, "text_size", s))
        root.add_widget(self.msg_lbl)

        pause = flat_button("II", size_hint=(None, None), size=(dp(50), dp(44)), pos_hint={"right": 0.99, "top": 0.98})
        pause.bind(on_release=lambda *a: self.open_panel(PauseMenu(self)))
        root.add_widget(pause)

        self.joy = Joystick(size_hint=(0.42, 0.6), pos_hint={"x": 0, "y": 0})
        root.add_widget(self.joy)

        self.btn_act = round_button("Vur /\nTopla", size_hint=(None, None), size=(dp(92), dp(92)),
                                    pos_hint={"right": 0.97, "y": 0.06})
        self.btn_act.halign = "center"
        root.add_widget(self.btn_act)
        self.btn_use = round_button("Kullan", size_hint=(None, None), size=(dp(70), dp(70)),
                                    pos_hint={"right": 0.84, "y": 0.04})
        self.btn_use.bind(on_release=lambda *a: self.game and self.game.use_selected())
        root.add_widget(self.btn_use)
        b_inv = round_button("Çanta", size_hint=(None, None), size=(dp(62), dp(62)), pos_hint={"right": 0.97, "y": 0.33})
        b_inv.bind(on_release=lambda *a: self.open_panel(InventoryPanel(self)))
        root.add_widget(b_inv)
        b_craft = round_button("Üret", size_hint=(None, None), size=(dp(62), dp(62)), pos_hint={"right": 0.87, "y": 0.28})
        b_craft.bind(on_release=lambda *a: self.open_panel(CraftPanel(self)))
        root.add_widget(b_craft)
        b_build = round_button("İnşa", size_hint=(None, None), size=(dp(62), dp(62)), pos_hint={"right": 0.97, "y": 0.47})
        b_build.bind(on_release=lambda *a: self.toggle_build())
        root.add_widget(b_build)
        self.build_bar = BuildBar(self, size_hint=(0.56, None), height=dp(150), pos_hint={"center_x": 0.5, "y": 0.01})

        bar = BoxLayout(size_hint=(None, None), size=(dp(56) * HOTBAR + dp(5) * (HOTBAR - 1), dp(56)),
                        spacing=dp(5), pos_hint={"center_x": 0.5, "y": 0.015})
        self.hotbar = []
        for i in range(HOTBAR):
            s = SlotView(app.sprites, index=i)
            s.bind(on_release=self._select_hotbar)
            bar.add_widget(s)
            self.hotbar.append(s)
        root.add_widget(bar)
        self.hotbar_box = bar
        self.root = root
        self.hint = Label(text="", font_size=sp(12), size_hint=(None, None), size=(dp(400), dp(20)),
                          pos_hint={"center_x": 0.5}, outline_width=2, outline_color=(0, 0, 0, 1))
        self.hint.y = dp(62)
        bar.bind(top=lambda b, t: setattr(self.hint, "y", t + dp(2)))
        root.add_widget(self.hint)

    # ------------------------------------------------------------ yaşam döngüsü
    def start(self, game):
        if self.game is not None and self.game.build is not None:
            self.toggle_build(False)
        self.game = game
        self.view.set_game(game)
        self._inv_version = -1
        self.autosave_t = 0.0

    def on_enter(self, *a):
        Window.bind(on_key_down=self._kdown, on_key_up=self._kup)
        self._ev = Clock.schedule_interval(self.tick, 1 / 60.0)

    def on_leave(self, *a):
        Window.unbind(on_key_down=self._kdown, on_key_up=self._kup)
        self._ev.cancel()

    def open_panel(self, panel):
        if self.panel is not None or self.game is None:
            return
        self.panel = panel
        self.game.interact_held = False
        panel.bind(on_dismiss=self._panel_closed)
        panel.open()

    def _panel_closed(self, *a):
        self.panel = None
        self._inv_version = -1

    def toggle_build(self, on=None):
        g = self.game
        if g is None or g.dead:
            return
        on = (g.build is None) if on is None else on
        g.build_toggle(on)
        if on and self.build_bar.parent is None:
            self.root.remove_widget(self.hotbar_box)
            self.root.remove_widget(self.hint)
            self.root.add_widget(self.build_bar)
        elif not on and self.build_bar.parent is not None:
            self.root.remove_widget(self.build_bar)
            self.root.add_widget(self.hotbar_box)
            self.root.add_widget(self.hint)

    def _select_hotbar(self, slot):
        self.game.hotbar_index = slot.index
        self._hot_index = -1

    # ------------------------------------------------------------ ana döngü
    def tick(self, dt):
        g = self.game
        if g is None:
            return
        if self.panel is not None:
            g.update_crafting(dt)   # panel açıkken dünya durur ama üretim sürer
        if self.panel is None:      # panel açıkken oyun duraklar
            mx, my = self.joy.vec
            for k in self.keys:
                if k in KEYS_MOVE:
                    mx += KEYS_MOVE[k][0]
                    my += KEYS_MOVE[k][1]
            g.interact_held = self.btn_act.held or "e" in self.keys or "spacebar" in self.keys
            g.update(dt, mx, my)
            if g.dead:
                self.toggle_build(False) if g.build is not None else None
                self.open_panel(DeathPanel(self))
            elif g.open_campfire is not None:
                self.open_panel(CampfirePanel(self, g.open_campfire))
            elif g.open_chest is not None:
                self.open_panel(ChestPanel(self, g.open_chest))
            elif g.open_craft:
                g.open_craft = False
                self.open_panel(CraftPanel(self))
            self.autosave_t += dt
            if self.autosave_t >= C.AUTOSAVE_INTERVAL and not g.dead:
                self.save_game(quiet=True)
        if g.sounds:
            for name in set(g.sounds):
                snd = self.app.sounds.get(name)
                if snd:
                    if snd.state == "play":
                        snd.stop()
                    snd.play()
            g.sounds.clear()
        self.view.render()
        self._update_hud()

    def _update_hud(self):
        g = self.game
        self.bars.update(g.player, g.health)
        from game.health import CONDITIONS, DERIVED
        names = ["[color=ff8877]%s[/color]" % CONDITIONS[c]["name"] for c in g.health.conditions] + \
                ["[color=ffcc66]%s[/color]" % DERIVED[d] for d in g.health.derived()]
        self.cond_btn.text = ("  ".join(names) if names else "[color=88ee88]Sağlıklı[/color]") + "  [color=aaaaaa](dokun)[/color]"
        tags = []
        if g.shelter["sheltered"]:
            tags.append("Barınakta")
        if g.warm:
            tags.append("Isınıyor")
        if g.health.rain > 0:
            tags.append("Yağmur")
        if g.sitting:
            tags.append("Oturuyor")
        self.clock.text = g.clock_text() + (" · Gece" if g.is_night() else "") + ("\n" + " · ".join(tags) if tags else "")
        if g.build is not None:
            self.build_bar.update()
        msgs = [m[0] for m in g.messages[-3:]]
        if g.craft_queue:
            from game.recipes import RECIPE_BY_ID
            rid, left = g.craft_queue[0]
            msgs.append("Üretiliyor: %s (%d sn)%s" % (ITEMS[RECIPE_BY_ID[rid]["out"]]["name"], max(0, left) + 0.99,
                                                      "  +%d" % (len(g.craft_queue) - 1) if len(g.craft_queue) > 1 else ""))
        self.msg_lbl.text = "\n".join(msgs)
        if g.inventory.version != self._inv_version or g.hotbar_index != self._hot_index:
            self._inv_version = g.inventory.version
            self._hot_index = g.hotbar_index
            for s in self.hotbar:
                s.set(g.inventory.slots[s.index], selected=(s.index == g.hotbar_index))
            it = g.selected_item()
            if it:
                cat = ITEMS[it]["cat"]
                tip = {"food": "Kullan = ye", "drink": "Kullan = iç", "other": "Kullan",
                       "placeable": "Kullan = önüne yerleştir",
                       "tool": "Vur/Topla ile kullan", "weapon": "Vur/Topla ile saldır"}.get(cat, "")
                self.hint.text = "%s  ·  %s" % (ITEMS[it]["name"], tip) if tip else ITEMS[it]["name"]
            else:
                self.hint.text = ""

    # ------------------------------------------------------------ klavye
    def _kdown(self, win, key, scancode, codepoint, mods):
        name = KEYNAMES.get(key, codepoint or "")
        if key == 27:  # Esc / Android geri tuşu
            if self.panel:
                self.panel.dismiss()
            else:
                self.open_panel(PauseMenu(self))
            return True
        self.keys.add(name)
        if self.panel is None and self.game:
            if name in "123456" and len(name) == 1:
                self.game.hotbar_index = int(name) - 1
            elif name == "f":
                self.game.use_selected()
            elif name == "i":
                self.open_panel(InventoryPanel(self))
            elif name == "c":
                self.open_panel(CraftPanel(self))
            elif name == "h":
                self.open_panel(HealthPanel(self))
            elif name == "b":
                self.toggle_build()
            elif name == "r" and self.game.build is not None:
                self.game.build_rotate()
            elif name == "enter" and self.game.build is not None:
                self.build_bar._confirm()
        return False

    def _kup(self, win, key, *a):
        self.keys.discard(KEYNAMES.get(key, ""))
        return False

    # ------------------------------------------------------------ kayıt
    def save_game(self, quiet=False):
        try:
            write_save(self.app.save_path, self.game.to_save())
            self.autosave_t = 0.0
            if not quiet:
                self.game.msg("Oyun kaydedildi.")
        except OSError as e:
            self.game.msg("Kayıt başarısız: %s" % e, 4)

    def load_game(self):
        data = read_save(self.app.save_path)
        if data is None:
            self.game.msg("Kayıt bulunamadı.")
            return
        self.start(Game.from_save(data))
        self.game.msg("Kayıt yüklendi.")

    def to_menu(self):
        if self.game and not self.game.dead:
            self.save_game(quiet=True)
        self.app.sm.current = "menu"


class MenuScreen(Screen):
    def __init__(self, app, **kw):
        super().__init__(name="menu", **kw)
        self.app = app
        root = BoxLayout(orientation="vertical", padding=dp(30), spacing=dp(12))
        with root.canvas.before:
            from kivy.graphics import Color, Rectangle
            Color(0.12, 0.22, 0.14, 1)
            self._bg = Rectangle()
        root.bind(pos=lambda w, p: setattr(self._bg, "pos", p), size=lambda w, s: setattr(self._bg, "size", s))
        root.add_widget(Label(text="[b]WildForge Survival[/b]", markup=True, font_size=sp(40)))
        root.add_widget(Label(text="Yeşil Orman  ·  v%s" % C.VERSION, font_size=sp(15), color=(0.8, 0.9, 0.8, 1),
                              size_hint_y=None, height=dp(24)))
        col = BoxLayout(orientation="vertical", spacing=dp(10), size_hint=(0.5, None), height=dp(220),
                        pos_hint={"center_x": 0.5})
        self.btn_cont = flat_button("Devam Et", size_hint_y=None, height=dp(54))
        self.btn_cont.bind(on_release=lambda *a: self.app.continue_game())
        col.add_widget(self.btn_cont)
        row = BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(54))
        self.seed_in = TextInput(hint_text="Seed: sayı ya da kelime (boş = rastgele)", multiline=False,
                                 font_size=sp(16), padding=(dp(10), dp(14)))
        row.add_widget(self.seed_in)
        b_new = flat_button("Yeni Dünya", size_hint_x=0.55)
        b_new.bind(on_release=lambda *a: self.app.new_game(self.seed_in.text))
        row.add_widget(b_new)
        col.add_widget(row)
        self.status = Label(text="", font_size=sp(13), size_hint_y=None, height=dp(40))
        col.add_widget(self.status)
        root.add_widget(col)
        root.add_widget(Widget(size_hint_y=0.3))
        self.add_widget(root)

    def on_pre_enter(self, *a):
        self.btn_cont.disabled = not save_exists(self.app.save_path)
        self.status.text = ""


class WildForgeApp(App):
    title = "WildForge Survival"

    def build(self):
        self.save_path = os.path.join(self.user_data_dir, "wildforge_save.json")
        self.sprites = Sprites()
        self.sounds = {}
        folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "sounds")
        if os.path.isdir(folder):
            for fn in os.listdir(folder):
                if fn.endswith(".wav"):
                    snd = SoundLoader.load(os.path.join(folder, fn))
                    if snd:
                        snd.volume = 0.6
                        self.sounds[fn[:-4]] = snd
        self.sm = ScreenManager(transition=NoTransition())
        self.menu = MenuScreen(self)
        self.game_screen = GameScreen(self)
        self.sm.add_widget(self.menu)
        self.sm.add_widget(self.game_screen)
        return self.sm

    def new_game(self, seed_text):
        if save_exists(self.save_path) and not getattr(self, "_confirm_new", False):
            self._confirm_new = True
            self.menu.status.text = "Mevcut kaydın silinecek. Onaylamak için tekrar 'Yeni Dünya'ya bas."
            return
        self._confirm_new = False
        self.menu.status.text = "Dünya oluşturuluyor..."
        seed = seed_text.strip() or None     # metin seed'ler de desteklenir

        def go(dt):
            g = Game(seed=seed)
            self.game_screen.start(g)
            self.game_screen.save_game(quiet=True)
            g.msg("Yeşil Orman'a hoş geldin! Dünya seed: %d" % g.seed, 6)
            self.sm.current = "game"
        Clock.schedule_once(go, 0.05)

    def continue_game(self):
        data = read_save(self.save_path)
        if data is None:
            self.menu.status.text = "Kayıt okunamadı."
            return
        self.game_screen.start(Game.from_save(data))
        self.sm.current = "game"

    def on_pause(self):
        if self.sm.current == "game" and self.game_screen.game and not self.game_screen.game.dead:
            self.game_screen.save_game(quiet=True)
        return True

    def on_stop(self):
        self.on_pause()


if __name__ == "__main__":
    WildForgeApp().run()
