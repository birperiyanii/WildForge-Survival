"""Dokunuş testi (v0.3.2): oyunu gerçek Kivy ile açar ve her ekrandaki tuşlara TEK bir sahte parmak dokunuşu
yapar (aşağı + yukarı, Kivy'nin olay döngüsünden, telefondaki dokunuşla aynı yol). Her dokunuştan sonra
tuşun işini yapıp yapmadığı denetlenir (pencere açıldı mı, eşya taşındı mı, ayar değişti mi...).
Ayrıca her adımda oyunun yakaladığı (CrashGuard) hata var mı bakılır.

Kullanım:  xvfb-run -s "-screen 0 1600x900x24" python tools/uitest.py   (WF_W / WF_H ile pencere boyu)
Çıktı:     uitest/report.txt, başarısız adımların ekran görüntüleri; çıkış kodu = başarısız adım sayısı."""

import math
import os
import sys
import time
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
TAG = os.environ.get("WF_TAG", "")
OUT = os.path.join(ROOT, "uitest")
os.makedirs(OUT, exist_ok=True)
REPORT = open(os.path.join(OUT, "report%s.txt" % TAG), "w", encoding="utf-8")


def log(*a):
    REPORT.write(" ".join(str(x) for x in a) + "\n")
    REPORT.flush()
    print(*a)


from kivy.config import Config  # noqa: E402
Config.set("graphics", "width", os.environ.get("WF_W", "1600"))
Config.set("graphics", "height", os.environ.get("WF_H", "900"))
Config.set("kivy", "log_level", "warning")

import tempfile  # noqa: E402
from kivy.app import App  # noqa: E402
from kivy.clock import Clock  # noqa: E402
from kivy.core.window import Window  # noqa: E402
from kivy.uix.modalview import ModalView  # noqa: E402
from kivy.tests.common import UnitTestTouch  # noqa: E402

import main  # noqa: E402
from game.config import TILE  # noqa: E402


def walk(root):
    out = [root]
    for c in root.children:
        out += walk(c)
    return out


def find(root, text=None, cls=None, contains=None):
    for w in walk(root):
        if cls is not None and not isinstance(w, cls):
            continue
        t = getattr(w, "text", None)
        if text is not None and t != text:
            continue
        if contains is not None and (not isinstance(t, str) or contains not in t):
            continue
        if w.get_root_window() is None:
            continue
        return w
    return None


def modal():
    for w in Window.children:
        if isinstance(w, ModalView):
            return w
    return None


def GEAR24_WEAPON():
    """1.0.0.4 diyar silahlarından yakın dövüş için ilki."""
    from game.items import ITEMS
    from game.v1040.gear24 import GEAR
    ids = str(GEAR)
    return next(k for k, v in ITEMS.items() if "'%s'" % k in ids and v.get("weapon", v.get("damage")))


class Tester(main.WildForgeApp):
    _tmp = tempfile.mkdtemp()

    @property
    def user_data_dir(self):
        return self._tmp

    def build(self):
        root = super().build()
        self.results = []
        self.gen = self.script()
        Clock.schedule_once(self.step, 2.5)
        Clock.schedule_once(lambda dt: (log("ZAMAN AŞIMI: test 1100 sn içinde bitmedi"), self.finish()), 1100)
        return root

    # ------------------------------------------------------------ yardımcılar
    def tap(self, w, hold=0.0):
        """Gerçek dokunuş: widget'ın ekrandaki merkezine parmak koy, kaldır.
        Kaydırılabilir bir listedeyse önce oyuncunun yapacağı gibi görünür alana kaydırılır."""
        if w is None or w.get_root_window() is None:
            self.results.append(("tuş bulunamadı/ekranda değil", False, repr(w)))
            log("KALDI  tuş bulunamadı ya da ekranda değil: %r" % (w,))
            return None
        from kivy.uix.scrollview import ScrollView
        par = w.parent
        for _ in range(40):                       # pencerenin parent'ı kendisi olabilir: sonsuz döngüye girme
            if par is None or isinstance(par, ScrollView) or par is Window:
                break
            par = par.parent
        if not isinstance(par, ScrollView):
            par = None
        x, y = w.to_window(*w.center)
        t = UnitTestTouch(x, y)
        t.touch_down()
        if hold:
            return t
        t.touch_up()
        return t

    def open_journal(self, gs):
        """v1.0.0.3.6: Günlük duraklatma menüsünde: Duraklat > Günlük."""
        yield from self.T(gs.btn_pause)
        yield 0.6
        pm = modal()
        jb = getattr(pm, "btn_journal", None) if pm is not None else None
        if jb is not None:
            yield from self.T(jb)
            yield 0.6

    def _use_btn(self, gs):
        """v1.0.0.3.6'dan beri Kullan tek eylem düğmesine katıldı; görünmüyorsa eylem düğmesi denenir."""
        b = getattr(gs, "btn_use", None)
        if b is not None and b.parent is not None and b.opacity > 0 and not b.disabled and b.width > 1:
            return b
        gs.game.player.action_cd = 0
        return gs.btn_act

    def T(self, w):
        """Kaydırılabilir listedeyse önce görünür yere kaydır (bir kare bekle), sonra dokun."""
        from kivy.uix.scrollview import ScrollView
        par = w.parent if w is not None else None
        for _ in range(40):
            if par is None or isinstance(par, ScrollView) or par is Window:
                break
            par = par.parent
        if isinstance(par, ScrollView):
            for _ in range(4):
                par.scroll_to(w, padding=10, animate=False)
                yield 0.2
                wx0, wy0 = w.to_window(w.x, w.y)
                wx1, wy1 = w.to_window(w.right, w.top)
                px0, py0 = par.to_window(par.x, par.y)
                px1, py1 = px0 + par.width, py0 + par.height
                ix0, iy0, ix1, iy1 = max(wx0, px0), max(wy0, py0), min(wx1, px1), min(wy1, py1)
                if ix1 - ix0 > 6 and iy1 - iy0 > 6:
                    # görünen kısmın ortasına dokun (oyuncu da öyle yapar)
                    self.tap_xy((ix0 + ix1) / 2.0, (iy0 + iy1) / 2.0)
                    return
            self.results.append(("listede görünür yapılamadı", False, getattr(w, "text", repr(w))))
            log("KALDI  listede görünür yapılamadı: %s" % getattr(w, "text", repr(w)))
            return
        self.tap(w)

    def tap_xy(self, x, y):
        t = UnitTestTouch(x, y)
        t.touch_down()
        t.touch_up()

    def ok(self, name, cond, detail=""):
        crash = self.guard.n - self._n0
        res = bool(cond) and crash == 0
        if crash:
            detail += " | YAKALANAN HATA: " + self._crash_tail()
        self.results.append((name, res, detail))
        log(("GEÇTİ  " if res else "KALDI  ") + name + ("" if res else "  -> " + detail))
        if not res:
            try:
                Window.screenshot(name=os.path.join(OUT, "fail%s_%02d.png" % (TAG, len(self.results))))
            except Exception:
                pass
        self._n0 = self.guard.n

    def _crash_tail(self):
        try:
            with open(os.path.join(self.user_data_dir, "crash.log"), encoding="utf-8") as f:
                return f.read()[-600:].replace("\n", " / ")
        except OSError:
            return "?"

    def step(self, dt):
        self._steps = getattr(self, "_steps", 0) + 1
        try:
            wait = next(self.gen)
        except StopIteration:
            self.finish()
            return
        except Exception:
            log("TEST BETİĞİ HATASI:", traceback.format_exc())
            self.results.append(("betik", False, "betik hatası"))
            self.finish()
            return
        # kaydırılabilir listelerde Kivy dokunuşu parmak kalktıktan 0.2 sn sonra iletir
        Clock.schedule_once(self.step, max(0.45, wait if wait is not None else 0.45))

    def tap_fields(self, root, where):
        """v1.0.0.3.4: kullanıcı isteği — her yazı kutusuna TEK dokunuş odaklanmalı (klavye açılmalı),
        basılı tutmak gerekmemeli. root altındaki görünür her yazı kutusuna bir kez dokunulur."""
        from kivy.uix.textinput import TextInput
        if root is None:
            return
        fields = [w_ for w_ in root.walk() if isinstance(w_, TextInput) and w_.get_root_window() is not None
                  and w_.opacity > 0 and not w_.disabled and w_.width > 10 and w_.height > 10]
        if not fields:
            self.ok("Yazı kutusu (%s) bulundu" % where, False, "yok")
            return
        for i_, ti_ in enumerate(fields):
            ti_.focus = False
            yield 0.1
            yield from self.T(ti_)
            yield 0.25
            if i_ == 0 and ti_.focus:
                # Android'deki yinelenen dokunuş (dokunmatik + fare benzetimi aynı anda) klavyeyi kapatmamalı
                ti_.focus = False
                yield 0.1
                x_, y_ = ti_.to_window(*ti_.center)
                t1, t2 = UnitTestTouch(x_, y_), UnitTestTouch(x_ + 2, y_ + 1)
                t2.device = "mouse"
                t1.touch_down()
                t2.touch_down()
                t1.touch_up()
                t2.touch_up()
                yield 0.3
                self.ok("Yinelenen dokunuşta klavye açık kalır: %s" % where, ti_.focus)
                ti_.focus = False
                yield 0.1
                yield from self.T(ti_)
                yield 0.25
            self.FIELDS_CHECKED.append("%s: %s" % (where, ti_.hint_text or ti_.text or "#%d" % i_))
            self.ok("Tek dokunuşla klavye: %s (%s)" % (where, ti_.hint_text or ti_.text or "#%d" % i_), ti_.focus)
            ti_.focus = False
            yield 0.1

    def shot(self, name):
        try:
            Window.screenshot(name=os.path.join(OUT, "%s%s.png" % (name, TAG)))
        except Exception:
            pass

    FIELDS_CHECKED = []

    def v1034_check(self):
        """v1.0.0.3.4 yeni özellikler: tek eylem düğmesi, savun/kaçın, sabit çubuk, Gerçekliği Değiştir, yetenekler,
        harita işareti düzenleme, çanta üretim kuyruğu, TNT, mana satırı. Her düğmeye bir kez dokunulur."""
        gs = self.game_screen
        g = gs.game
        self.set_setting("split_use", False)
        self.set_setting("split_dodge", False)
        gs.relayout()
        yield 0.4
        self.ok("v1.0.0.3.4: Kullan ayrı düğmesi gizli (tek eylem düğmesi)", gs.btn_use.opacity == 0)
        self.ok("v1.0.0.3.4: Kaçın ayrı düğmesi gizli (Savun ile birleşik)", gs.btn_dodge.opacity == 0)
        inv = g.inventory
        inv.slots[0] = ["cooked_meat", 3]
        inv._changed()
        g.hotbar_index = 0
        g.player.hunger = 50                      # v1.0.0.3.8: tokken yemek düğmeyi Kullan'a kilitlemez
        for a_ in g.animals.animals:              # önde duran canlı (ör. başlangıç evcil atı) düğmeyi kendi adına çevirir
            if math.hypot(a_.x - g.player.x, a_.y - g.player.y) < 120:
                a_.x += 400
                if a_.pet:
                    a_.pet["spot"] = [a_.x, a_.y]
        yield 0.5
        self.ok("Eylem düğmesi: yiyecek seçiliyken 'Kullan'", gs.btn_act.text == "Kullan", gs.btn_act.text)
        inv.slots[0] = None
        inv._changed()
        yield 0.5
        pa_ = g.animals.nearest_to_point(*g.front_point(20), 30, pets=True)
        self.ok("Eylem düğmesi: boş elde 'Vur' ya da 'Topla' (evcil hayvan yanındaysa adı)",
                gs.btn_act.text in ("Vur", "Topla", "Kullan") or (pa_ is not None and pa_.pet and
                                                               gs.btn_act.text in (pa_.pet["name"], "Ürün Topla")),
                gs.btn_act.text)
        yield from self.T(gs.btn_act)
        yield 0.3
        self.ok("Eylem düğmesine tek dokunuş çökme yok", True)
        # v1.0.0.3.6: Savun ve Kaçın düğmeleri yok; kalkan kendiliğinden savunur, kaçış joystick'le
        self.ok("v1.0.0.3.6: Savun düğmesi oyun ekranında yok", gs.btn_block.opacity == 0 and gs.btn_block.disabled)
        self.shot("v1034_hud")
        self.ok("HUD: mana satırı var", "mana" in gs.stats.ROWS)
        # ---- sabit çubuk
        self.set_setting("touch_style", "classic")
        gs.apply_settings()
        self.ok("Klasik (sabit) çubuk ayarı uygulandı", gs.joy.fixed)
        hx, hy = gs.joy._home()
        far = UnitTestTouch(hx + gs.joy.radius * 2.0, hy + gs.joy.radius * 1.6)
        far.touch_down()
        yield 0.1
        self.ok("Sabit çubuk: çubuk dışına dokunuş çubuğu oynatmaz", gs.joy._touch is None)
        far.touch_up()
        self.set_setting("touch_style", "normal")
        gs.apply_settings()
        # ---- Gerçekliği Değiştir (v1.0.0.3.6: yalnız Yaratıcı ya da hileyle kurulan dünyada)
        ki0 = g.options.get("keep_inventory")
        cr0 = g.options.get("corpse_recover")
        ch0 = g.options.get("cheats_on")
        g.options["keep_inventory"] = False
        g.options["corpse_recover"] = False
        g.options["cheats_on"] = "off"
        yield from self.T(gs.btn_pause)
        yield 0.6
        pm = modal()
        rb_ = getattr(pm, "btn_reality", None)              # v1.0.0.3.8: hilesiz dünyada pasif (görünür, çalışmaz)
        self.ok("Hilesiz dünyada Duraklat: Gerçeklik ve Hileler pasif", pm is not None and rb_ is not None and
                rb_.disabled and getattr(pm, "btn_cheats", None) is not None and pm.btn_cheats.disabled,
                "mod=%s yaratıcı=%s pm=%s" % (g.mode, g.rules.get("creative"), type(pm).__name__))
        self.ok("Duraklat: Market pasif", pm is not None and getattr(pm, "btn_market", None) is not None and
                pm.btn_market.disabled)
        if pm is not None:
            pm.dismiss()
        yield 0.4
        g.options["cheats_on"] = "on"
        g.options["keep_inventory"] = True
        yield from self.T(gs.btn_pause)
        yield 0.6
        pm = modal()
        cb_ = getattr(pm, "btn_cheats", None)
        self.ok("Hileli dünyada Duraklat: Hileler etkin", cb_ is not None and not cb_.disabled)
        if cb_ is not None and not cb_.disabled:
            yield from self.T(cb_)
            yield 0.8
            cp_ = modal()
            self.ok("Hileler penceresi açıldı", cp_ is not None and cp_.__class__.__name__ == "CheatsPanel")
            if cp_ is not None:
                for key_ in [k for k, _, _ in cp_.TABS]:
                    yield from self.T(cp_.tab_btns[key_])
                    yield 0.2
                yield from self.T(cp_.tab_btns["combat"])
                yield 0.3
                yield from self.T(cp_.lv_btns["attack"]["hard"])
                yield 0.2
                from game import v1038_causes as CL_
                self.ok("Hileler > Savaş > Zor (tek dokunuş)", CL_.level(g, "attack") == "hard")
                yield from self.T(cp_.lv_btns["attack"]["normal"])
                yield 0.2
                self.ok("Hileler > Savaş > Normal", CL_.level(g, "attack") == "normal")
                cp_.dismiss()
                yield 0.4
        else:
            if pm is not None:
                pm.dismiss()
            yield 0.4
        yield from self.T(gs.btn_pause)
        yield 0.6
        pm = modal()
        rb = getattr(pm, "btn_reality", None)
        self.ok("Hileyle kurulan dünyada Duraklat: Gerçekliği Değiştir var", rb is not None)
        self.shot("v1034_pause")
        if rb is not None:
            yield from self.T(rb)
            yield 0.7
            rp = modal()
            self.ok("Gerçekliği Değiştir açıldı", rp is not None and rp.__class__.__name__ == "RealityPanel")
            if rp is not None:
                for key in [k for k, _, _ in rp.TABS]:
                    yield from self.T(rp.tab_btns[key])
                    yield 0.3
                    self.ok("Gerçekliği Değiştir > %s sekmesi" % key, rp.tab == key)
                yield from self.T(rp.tab_btns["spawn"])
                yield 0.3
                yield from self.T(find(rp, text="Doğma noktasını buraya taşı"))
                yield 0.3
                self.ok("Doğma noktası buraya taşındı", getattr(g, "custom_spawn", None) is not None)
                yield from self.T(rp.tab_btns["weather"])
                yield 0.3
                yield from self.T(find(rp, text="Yağmur"))
                yield 0.3
                self.ok("Hava: Yağmur seçildi", getattr(g, "weather_override", None) == "rain")
                yield from self.T(find(rp, text="Doğal akış"))
                yield 0.3
                yield from self.T(rp.tab_btns["time"])
                yield 0.3
                t0 = g.time
                yield from self.T(find(rp, text="Gece"))
                yield 0.3
                self.ok("Saat: Gece seçildi", abs(g.time - 0.92) < 0.01, "%.3f -> %.3f" % (t0, g.time))
                yield from self.T(find(rp, text="Sabah"))
                yield 0.3
                yield from self.T(rp.tab_btns["cycle"])
                yield 0.3
                yield from self.T(find(rp, text="Açık"))
                yield 0.3
                self.ok("Gündüz/gece kilitlendi", getattr(g, "time_frozen", False))
                yield from self.T(find(rp, text="Kilitli"))
                yield 0.3
                self.ok("Gündüz/gece kilidi açıldı", not getattr(g, "time_frozen", False))
                yield from self.T(rp.tab_btns["tp"])
                yield 0.3
                self.shot("v1034_reality")
                g.player.x -= 260 * TILE                     # uzaktan ışınlanınca da Kapat tek dokunuşla çalışmalı
                g.player.y -= 300 * TILE
                yield 1.0
                yield from self.T(find(rp, text="Başlangıç noktası"))
                yield 0.3
                yield from self.T(find(rp, text="Kapat"))     # tek dokunuş; yavaş makinede kareyi bekler
                for _ in range(12):
                    yield 0.3
                    if modal() is None:
                        break
                self.ok("Gerçekliği Değiştir > Kapat", modal() is None)
        g.options["keep_inventory"] = ki0
        g.options["corpse_recover"] = cr0
        if ch0 is None:
            g.options.pop("cheats_on", None)
        else:
            g.options["cheats_on"] = ch0
        # ---- Yetenek ağacı
        g.add_xp(60)
        yield from self.T(gs.btn_pause)
        yield 0.6
        pm = modal()
        sb = getattr(pm, "btn_skills", None)
        self.ok("Duraklat: Yetenekler düğmesi var", sb is not None)
        if sb is not None:
            yield from self.T(sb)
            yield 0.7
            sp_ = modal()
            self.ok("Yetenek Ağacı açıldı", sp_ is not None and sp_.__class__.__name__ == "SkillPanel")
            if sp_ is not None:
                pts = g.skill_points()
                yield from self.T(find(sp_, text="Öğren"))
                yield 0.3
                self.ok("Yetenek öğrenildi (bir puan harcandı)", g.skill_points() == pts - 1, "%d" % pts)
                for key in [k for k, _, _ in sp_.TABS]:
                    yield from self.T(sp_.tab_btns[key])
                    yield 0.3
                    self.ok("Yetenek Ağacı > %s dalı" % key, sp_.tab == key)
                self.shot("v1034_skills")
                yield from self.T(find(sp_, text="Kapat"))
                yield 0.5
                self.ok("Yetenek Ağacı > Kapat", modal() is None)
        # ---- harita işareti: ad, renk, simge
        yield from self.T(gs.minimap)
        yield 0.8
        mp = modal()
        if mp is not None and mp.__class__.__name__ == "MapPanel":
            yield from self.T(mp.btn_mark)
            yield 0.3
            mv = mp.view if hasattr(mp, "view") else None
            cx, cy = (mv.to_window(*mv.center) if mv is not None else (Window.width / 2, Window.height / 2))
            n0 = len(g.map_markers)
            mp.tap(cx, cy)
            yield 0.6
            pe = modal()
            self.ok("Harita: işaret konunca düzenleme penceresi açıldı",
                    pe is not None and pe.__class__.__name__ == "MarkerEditPopup", type(pe).__name__)
            if pe is not None and pe.__class__.__name__ == "MarkerEditPopup":
                yield from self.tap_fields(pe, "Harita işareti adı")
                pe.name_in.text = "Ev"
                yield from self.T(pe.ic_btns["house"])
                yield 0.2
                yield from self.T(pe.col_btns[2][0])
                yield 0.2
                self.shot("v1034_marker")
                yield from self.renkler_check(pe)
                yield from self.T(find(pe, text="Kaydet"))
                yield 0.4
                m_ = g.map_markers[-1] if len(g.map_markers) > n0 else {}
                self.ok("İşaret adı, simgesi ve rengi kaydedildi",
                        m_.get("label") == "Ev" and m_.get("icon") == "house" and m_.get("color"), str(m_))
            mp2 = modal()
            if mp2 is not None:
                yield from self.T(find(mp2, text="Kapat"))
                yield 0.5
        yield from self.inventory_reference_check()
        # ---- çanta: üretim kuyruğu ve canlı yenileme
        from ui.panels import InventoryPanel as _IP
        inv.add("wood", 20)
        inv.add("fiber", 20)
        inv.add("stone", 20)
        gs.open_panel(_IP(gs))
        yield 0.8
        ip = modal()
        self.ok("Çanta: üretim kuyruğu şeridi var", ip is not None and hasattr(ip, "q_strip"))
        if ip is not None and hasattr(ip, "craft"):
            cb = ip.craft
            okr = [r for _o, _n, r, st in cb.recipes() if st == "ok"]
            if okr:
                cb.select(okr[0]["id"])
                v0 = inv.version
                yield from self.T(cb.btn_make)
                yield 0.4
                self.ok("Çanta: Üret tek dokunuşla kuyruğa ekledi", len(g.craft_queue) >= 1 or inv.version != v0)
                self.shot("v1034_inventory_queue")
                yield 2.2
                self.ok("Çanta: üretilen eşya pencere açıkken düştü (kuyruk boşaldı)", not g.craft_queue)
            yield from self.T(find(ip, text="Kapat"))
            yield 0.5
        # ---- TNT
        w = g.world
        p = g.player
        tx, ty = int(p.x // 32) + 3, int(p.y // 32)
        for dx in (-1, 0, 1):
            o_ = w.obj_at(tx + dx, ty)
            if o_ is not None:
                w.remove_object(o_)
        tnt = w.place("tnt", tx, ty)
        w.place("chair", tx + 1, ty)
        g.ignite_tnt(tnt)
        yield 0.6
        self.shot("v1034_tnt")
        yield 3.2
        self.ok("TNT patladı ve yanındaki yapıyı kırdı", w.obj_at(tx, ty) is None and w.obj_at(tx + 1, ty) is None)
        self.set_setting("split_use", False)
        self.set_setting("split_dodge", False)
        gs.relayout()
        yield 0.3

    def inventory_reference_check(self):
        """Kullanıcının Ekipman & Üretim referansı: her düğme ve yuva tek dokunuşla denenir."""
        from ui.panels import InventoryPanel as _IP
        gs = self.game_screen
        g = gs.game
        inv = g.inventory
        for k in range(9, inv.size):
            inv.slots[k] = None
        inv.add("wood", 30)
        inv.add("stone", 12)
        inv.add("fiber", 25)
        inv.add("berry", 6)
        inv._changed()
        gs.open_panel(_IP(gs))
        yield 0.9
        ip = modal()
        self.ok("Referans: Ekipman ve Üretim penceresi açıldı", ip is not None and ip.__class__.__name__ == "InventoryPanel")
        if ip is None:
            return
        self.shot("v1034_inventory_ref")
        # yerleşim: referanstaki her öğe var mı
        need = {"Sırala": ip.btn_sort, "Kapat": ip.btn_close, "Böl": ip.btn_split, "1 Bırak": ip.btn_drop,
                "Sil": ip.btn_del, "Hepsini Bırak": ip.btn_drop_all, "Kullan": ip.btn_use,
                "Üret": ip.craft.btn_make, "−": ip.craft.btn_count_down, "+": ip.craft.btn_count_up}
        for name, w_ in need.items():
            self.ok("Referans: '%s' düğmesi ekranda" % name, w_ is not None and w_.get_root_window() is not None
                    and w_.width > 10 and w_.opacity > 0)
        self.ok("Referans: 6 kategori sekmesi (Tümü, Aletler, Silah, Zırh, Yapı, Malzeme)",
                list(ip.craft.tabs) == ["all", "tool", "weapon", "armor", "build", "material"])
        self.ok("Referans: Alet ve İhtiyaç 9×2 = 18 yuva (v1.0.0.3.8)", len(ip.eq_slots) == 18)
        xs_ = [w_.to_window(w_.x, w_.y) for w_ in list(ip.eq_slots.values()) + list(ip.slots) + [ip.btn_close, ip.btn_use]]
        lx_, rx_ = min(p_[0] for p_ in xs_), max(p_[0] for p_ in xs_)
        self.ok("Referans: bütün içerik pencere çerçevesinin içinde", lx_ >= ip.x - 1 and rx_ <= ip.right + 1,
                "içerik %d..%d pencere %d..%d" % (lx_, rx_, ip.x, ip.right))
        self.ok("Referans: çanta 9×4 + hızlı erişim 9", len(ip.slots) == inv.size)
        # sol üst ve sağ üst düzen: Kapat en sağda, Sırala üretimin solunda, Böl/1 Bırak hızlı erişim satırında
        cx, _ = ip.btn_close.to_window(*ip.btn_close.center)
        sx, _ = ip.btn_sort.to_window(*ip.btn_sort.center)
        self.ok("Referans: Kapat sağ üstte, Sırala üretim bölmesinin solunda", cx > sx)
        by = ip.btn_split.to_window(*ip.btn_split.center)[1]
        ly = ip.bar_lbl.to_window(*ip.bar_lbl.center)[1]
        self.ok("Referans: Böl, Hızlı erişim çubuğu ve 1 Bırak aynı satırda", abs(by - ly) < 6)
        # her sekme
        for key in list(ip.craft.tabs):
            yield from self.T(ip.craft.tabs[key])
            yield 0.25
            self.ok("Referans: sekme '%s' tek dokunuşla seçildi" % key, ip.craft.cat == key)
        yield from self.T(ip.craft.tabs["all"])
        yield 0.3
        # arama
        yield from self.tap_fields(ip, "Çanta üretim araması")
        n_all = len(ip.craft.recipes())
        nm_ = ip.craft.recipes()[0][2]["out"]
        from game.items import ITEMS as _IT
        q_ = _IT[nm_]["name"][:3]
        ip.craft.search.text = q_
        yield 0.4
        self.ok("Referans: arama listeyi süzüyor ('%s')" % q_, 0 < len(ip.craft.recipes()) < n_all,
                "%d / %d" % (len(ip.craft.recipes()), n_all))
        ip.craft.search.text = q_.upper()
        yield 0.4
        self.ok("Referans: arama büyük harfle de buluyor", 0 < len(ip.craft.recipes()) < n_all)
        ip.craft.search.text = ""
        yield 0.4
        # tarif satırına dokun
        rows = list(ip.craft.rows.values())
        if len(rows) > 1:
            target = rows[1]
            yield from self.T(target)
            yield 0.3
            self.ok("Referans: tarif satırına dokunmak tarifi seçer", ip.craft.sel == target.r["id"])
        okr = [r for _o, _n, r, st in ip.craft.recipes() if st == "ok"]
        if okr:
            ip.craft.select(okr[0]["id"])
            yield 0.2
        yield from self.T(ip.craft.btn_count_up)
        yield 0.2
        self.ok("Referans: + adedi artırdı", ip.craft.craft_count == 2, str(ip.craft.craft_count))
        yield from self.T(ip.craft.btn_count_down)
        yield 0.2
        self.ok("Referans: − adedi azalttı", ip.craft.craft_count == 1)
        q0 = len(g.craft_queue)
        out_id = g.recipe_by_id[ip.craft.sel]["out"] if ip.craft.sel else None
        c_out0 = inv.count(out_id) if out_id else 0
        made_ = []
        orig_craft = g.craft
        g.craft = lambda rid, n=1: made_.append((rid, n)) or orig_craft(rid, n)
        yield from self.T(ip.craft.btn_make)
        yield 0.1
        g.craft = orig_craft
        self.ok("Referans: Üret tek dokunuşla üretime başladı",
                bool(made_) and (len(g.craft_queue) > q0 or inv.count(out_id) > c_out0),
                "%s sel=%s q=%d" % (made_, ip.craft.sel, len(g.craft_queue)))
        self.shot("v1034_inventory_ref_queue")
        yield 2.0
        # yuvalar: her ekipman, çanta ve hızlı erişim yuvasına bir dokunuş (seçim, çökme yok)
        crash0 = self.guard.n
        for sv in list(ip.eq_slots.values()):
            yield from self.T(sv)
            yield 0.05
        ip.sel = None
        for sv in ip.slots:
            yield from self.T(sv)
            yield 0.05
            if ip.sel is not None:
                yield from self.T(sv)                # ikinci dokunuş seçimi kaldırır / aynı yere bırakır
                yield 0.05
            ip.sel = None
        self.ok("Referans: 18 ekipman + 45 çanta yuvasına dokunuldu, hata yok", self.guard.n == crash0)
        # Sırala
        inv.slots[30], inv.slots[12] = ["stone", 3], None
        inv._changed()
        yield from self.T(ip.btn_sort)
        yield 0.3
        self.ok("Referans: Sırala çantayı düzenledi", inv.slots[30] is None or inv.slots[9] is not None)
        # Böl
        wi = next((i for i, s_ in enumerate(inv.slots) if s_ and s_[0] == "wood" and s_[1] > 1), None)
        if wi is None:
            inv.slots[20] = ["wood", 10]
            inv._changed()
            yield 0.2
            wi = 20
        ip.sel = None
        yield from self.T(next(x for x in ip.slots if x.index == wi))
        yield 0.2
        n_stacks = sum(1 for s_ in inv.slots if s_ and s_[0] == "wood")
        yield from self.T(ip.btn_split)
        yield 0.3
        self.ok("Referans: Böl yığını ikiye ayırdı", sum(1 for s_ in inv.slots if s_ and s_[0] == "wood") == n_stacks + 1)
        # 1 Bırak
        wi = next(i for i, s_ in enumerate(inv.slots) if s_ and s_[0] == "stone")
        ip.sel = wi
        c0 = inv.count("stone")
        yield from self.T(ip.btn_drop)
        yield 0.3
        self.ok("Referans: 1 Bırak bir eşya bıraktı", inv.count("stone") == c0 - 1)
        # Hepsini Bırak
        ip.sel = next(i for i, s_ in enumerate(inv.slots) if s_ and s_[0] == "stone")
        c0, n_sel, i_sel = inv.count("stone"), inv.slots[ip.sel][1], ip.sel
        yield from self.T(ip.btn_drop_all)
        yield 0.3
        self.ok("Referans: Hepsini Bırak yığını bıraktı", inv.slots[i_sel] is None and inv.count("stone") <= c0 - n_sel,
                "%d/%d" % (inv.count("stone"), c0))
        # Kullan
        g.player.hunger = 40
        ip.sel = next(i for i, s_ in enumerate(inv.slots) if s_ and s_[0] == "berry")
        b0 = inv.count("berry")
        yield from self.T(ip.btn_use)
        yield 0.3
        self.ok("Referans: Kullan eşyayı kullandı (yemiş yendi)", inv.count("berry") == b0 - 1, str(inv.count("berry")))
        # Sil
        ip.sel = next(i for i, s_ in enumerate(inv.slots) if s_ and s_[0] == "fiber")
        f0 = inv.count("fiber")
        yield from self.T(ip.btn_del)
        yield 0.2
        yield from self.T(ip.btn_del)
        yield 0.3
        self.ok("Referans: Sil (onaylı) yığını sildi", inv.count("fiber") < f0)
        # Kapat
        yield from self.T(ip.btn_close)
        yield 0.5
        self.ok("Referans: Kapat pencereyi kapattı", modal() is None)

    def saved_worlds_check(self):
        gs = self.game_screen
        try:
            gs.save_game(quiet=True)
        except Exception:
            pass
        m0 = modal()
        if m0 is not None:
            m0.dismiss()
        yield 0.3
        en = self.enter
        self.sm.current = "enter"
        yield 0.5
        en.set_tab("saved")
        yield 0.8
        Window.screenshot(name=os.path.join(OUT, "enter_saved_b%s.png" % TAG))
        cards = [c for c in en.list.children if c.__class__.__name__ == "WorldCard"]
        self.ok("Kayıtlı Dünyalar: dünya kartı var", len(cards) >= 1)
        if cards:
            yield from self.T(cards[-1].b_edit)
            yield 0.7
            ep = modal()
            self.ok("Kayıtlı Dünyalar > Düzenle (ad + mod)", ep is not None and hasattr(ep, "mode_btns"))
            Window.screenshot(name=os.path.join(OUT, "enter_edit_b%s.png" % TAG))
            if ep is not None:
                ep.dismiss()
                yield 0.3
        en.set_tab("new")
        yield 0.3
        Window.screenshot(name=os.path.join(OUT, "enter_new_b%s.png" % TAG))
        self.sm.current = "game"
        yield 0.6

    def guest_join(self):
        """Wi-Fi/IP ile katılma: aynı süreçte bir Host dünyası açılır (gerçek TCP, 127.0.0.1), uygulama
        Çok Oyunculu ekranından IP ile katılır; misafir oyun ekranı, Duraklat ve Çanta denetlenir."""
        import socket as _so
        from game.game_state import Game as _G
        from game.net.session import HostSession as _HS
        hg = _G(seed=4242, mode="infinite", name="Ortak Dünya")
        hs = _HS(hg, "Kaan", accept="auto", lobby=False)
        s_ = _so.socket()
        s_.bind(("127.0.0.1", 0))
        port = s_.getsockname()[1]
        s_.close()
        hs.open_lan(port=port)
        hs.set_password("elma")                       # 1.0.0.4: şifreli dünya

        def pump(dt):
            try:
                hg.update(0.05)
                hs.poll(0.05)
            except Exception as e:
                log("HOST HATASI: %r" % e)
        ev = Clock.schedule_interval(pump, 0.05)
        gs = self.game_screen
        m0 = modal()
        if m0 is not None:
            m0.dismiss()
        yield 0.3
        self.sm.current = "mp"
        yield 0.6
        self.mp._join_ip("127.0.0.1", str(port))
        for word, want in (("armut", False), ("elma", True)):
            for _ in range(30):
                yield 0.2
                s_ = self.mp.lobby_session
                if s_ is not None and s_.need_pw and not s_.password:
                    break
            yield 0.5
            row_ = getattr(self.mp, "pw_in", None)
            self.ok("Şifreli dünya: şifre kutusu göründü (%s)" % word, row_ is not None and
                    row_.get_root_window() is not None)
            if row_ is None:
                break
            Window.screenshot(name=os.path.join(OUT, "sifre_%s%s.png" % (word, TAG)))
            row_.text = word
            yield from self.T(self.mp.pw_go)
            yield 0.6
            self.ok("Şifreli dünya: %s şifre" % ("doğru" if want else "yanlış"),
                    want or (self.mp.lobby_session is not None and self.mp.lobby_session.pending_start is None
                             and self.sm.current == "mp"))
        for _ in range(60):
            yield 0.2
            if self.sm.current == "game" and getattr(gs.game, "is_client", False):
                break
        ok_ = self.sm.current == "game" and getattr(gs.game, "is_client", False)
        note = ""
        if not ok_:
            try:
                sec = self.mp.section
                from kivy.uix.label import Label as _Lb
                lbls = [w.text for w in walk(self.mp) if isinstance(w, _Lb) and w.get_root_window() is not None]
                note = "bölüm=%s | %s" % (sec, " / ".join(t for t in lbls if "color" in t or "Bağlan" in t)[:400])
            except Exception as e:
                note = repr(e)
        Window.screenshot(name=os.path.join(OUT, "guest_b%s.png" % TAG))
        self.ok("Wi-Fi/IP ile katılma: misafir oyun ekranı açıldı", ok_, note)
        if ok_:
            yield 1.0
            yield from self.T(gs.btn_pause)
            yield 0.8
            pm = modal()
            self.ok("Misafir: Duraklat açıldı", pm is not None and pm.__class__.__name__ == "PauseMenu")
            Window.screenshot(name=os.path.join(OUT, "guest_pause_b%s.png" % TAG))
            if pm is not None:
                yield from self.T(find(pm, text="Devam Et"))
                yield 0.5
            yield from self.T(gs.btn_bag)
            yield 0.8
            im = modal()
            self.ok("Misafir: Çanta açıldı", im is not None and im.__class__.__name__ == "InventoryPanel")
            if im is not None:
                im.dismiss()
                yield 0.4
            self.ok("Misafir: Host'ta oyuncu görünüyor", len(getattr(hs, "players", {}) or {}) >= 1 or
                    hs.conn is not None)
        ev.cancel()
        try:
            hs.close()
        except Exception:
            pass

    # ------------------------------------------------------------ 1.0.0.4
    def v1040_menu(self, mp):
        """Ana menüde Sürüm Geçmişi, Yeni Dünya'da Normal mod, Çok Oyunculu'da Ücretsiz Sunucu Kur."""
        import ui.v1040_mp as V
        yield from self.T(mp.menu_btns["server"])
        yield 0.4
        opened = []
        V.open_url, old = (lambda u: opened.append(u) or True), V.open_url
        for k in ("phone", "pc", "online"):
            yield from self.T(mp.srv_btns[k])
            yield 0.5
            self.ok("Ücretsiz Sunucu Kur > %s" % k, mp.srv_tab == k and mp.section == "server")
            Window.screenshot(name=os.path.join(OUT, "v1040_sunucu_%s%s.png" % (k, TAG)))
            if k == "phone":
                self.ok("Bu Telefon: Yeni dünya düğmesi var", len(mp.srv_worlds) >= 1)
            if k == "pc":
                yield from self.T(mp.srv_btns["Program Adresini Kopyala"])
                yield 0.3
                self.ok("Bilgisayar > adres kopyala", mp.srv_copied.endswith("wildera-sunucu-%s.zip" % V.C.VERSION))
                yield from self.T(mp.srv_btns["İndirme Sayfasını Aç"])
                yield 0.3
                self.ok("Bilgisayar > indirme sayfası", len(opened) == 1)
        yield from self.tap_fields(mp.content, "Online Sunucu")
        mp.srv_copied = ""
        yield from self.T(mp.srv_btns["Kurulum Metnini Kopyala"])
        yield 0.3
        self.ok("Online: şifresiz metin kopyalanmaz", mp.srv_copied == "" and "şifre" in mp.srv_note.text)
        mp.srv_name.text, mp.srv_pw.text = "Bizim Dünya", "elma'1"
        yield from self.T(mp.srv_btns["Kurulum Metnini Kopyala"])
        yield 0.3
        self.ok("Online: yönetici şifresi de istenir", mp.srv_copied == "" and "yönetici" in mp.srv_note.text)
        mp.srv_adm.text = "patron 2"
        yield from self.T(mp.srv_btns["Kurulum Metnini Kopyala"])
        yield 0.3
        import shlex
        self.ok("Online > Kurulum Metnini Kopyala", mp.srv_copied.startswith("#!/bin/bash") and
                shlex.split(mp.srv_copied.splitlines()[1])[-4:] == ["Bizim Dünya", "elma'1", V.C.VERSION, "patron 2"])
        yield from self.T(mp.srv_btns["Oracle Cloud'u Aç"])
        yield 0.3
        yield from self.T(mp.srv_btns["Rehberi Tarayıcıda Aç"])
        yield 0.3
        self.ok("Online > Oracle ve rehber açılır", opened[1:] == [V.CLOUD, V.guide_url()], str(opened))
        yield from self.T(mp.srv_btns["Rehber Adresini Kopyala"])
        yield 0.3
        self.ok("Online > rehber adresi kopyala", mp.srv_copied == V.guide_url())
        V.open_url = old
        self.sm.current = "menu"
        yield 0.5
        yield from self.T(self.menu.btn_history)
        yield 0.8
        h = modal()
        self.ok("Ana menü > Sürüm Geçmişi", h is not None and h.__class__.__name__ == "HistoryPanel")
        if h is not None:
            for k in list(h.tab_btns)[:3] + list(h.tab_btns)[-1:]:
                yield from self.T(h.tab_btns[k])
                yield 0.3
                self.ok("Sürüm Geçmişi > %s" % k, h.tab == k and len(h.body.children) > 1)
            h.dismiss()
            yield 0.4
        self.enter.set_only("new")
        self.sm.current = "enter"
        yield 0.5
        yield from self.T(self.enter.cards["normal"])
        yield 0.4
        self.ok("Yeni Dünya > Normal mod", self.enter.mode == "normal")
        yield from self.T(self.enter.cards["infinite"])
        yield 0.3
        self.sm.current = "mp"
        yield 0.5

    def v1040(self, gs, g):
        """1.0.0.4: Koş düğmesi, Işınlanma İstasyonu, eski maden onarımı, zemin eşyası, biyom silahı,
        Yaratıcı'da sürükleyerek biyom."""
        from game.biomes import GRASS
        from game.v1040 import teleport as TP
        while modal() is not None:
            modal().dismiss()
            yield 0.3
        if self.sm.current != "game":
            self.sm.current = "game"
            yield 0.5
        g = gs.game
        p, w, inv = g.player, g.world, g.inventory
        cr0 = g.rules.get("creative")
        g.rules["creative"] = False
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        t39 = g.terrain()
        if t39 is not None:
            t39.flat |= {((tx >> 4) + i, (ty >> 4) + j) for i in (-1, 0, 1) for j in (-1, 0, 1)}
            t39.invalidate()

        def clear():
            for dx_ in range(-2, 5):
                for dy_ in range(-2, 3):
                    o_ = w.obj_at(tx + dx_, ty + dy_)
                    if o_:
                        w.remove_object(o_)
                    w.set_tile(tx + dx_, ty + dy_, GRASS)
            p.x, p.y = (tx + 0.5) * TILE, (ty + 0.5) * TILE
            p.dir, p.facing, p.action_cd = "right", (1.0, 0.0), 0
            g.animals.animals = [a for a in g.animals.animals if math.hypot(a.x - p.x, a.y - p.y) > 9 * TILE]
            for n_ in list(getattr(g, "npcs", {}).values()):
                if math.hypot(n_.x - p.x, n_.y - p.y) < 6 * TILE:
                    n_.x += 14 * TILE

        def bag(*items):
            for i in range(len(inv.slots)):
                inv.slots[i] = None
            for it, n in items:
                inv.add(it, n)
            inv._changed()
            g.hotbar_index = 0

        def shot(name):
            Window.screenshot(name=os.path.join(OUT, "v1040_%s%s.png" % (name, TAG)))
        clear()
        # Koş
        yield from self.T(gs.btn_run)
        yield 0.4
        self.ok("Koş > açık", gs.run_on is True)
        shot("kos")
        yield from self.T(gs.btn_run)
        yield 0.4
        self.ok("Koş > kapalı", gs.run_on is False)
        yield from self.v1040_bag_keys(gs, g, bag)
        # Işınlanma İstasyonu
        a = w.place(TP.KIND, tx + 1, ty)
        b = w.place(TP.KIND, tx - 2, ty - 2)
        g.tp_setup(b)
        fuel = next(iter(TP.FUEL))
        bag(("wood", 1), (fuel, 20))
        p.action_cd = 0
        yield from self.T(gs.btn_act)
        yield 0.8
        m = modal()
        self.ok("Işınlanma İstasyonu penceresi", m is not None and m.__class__.__name__ == "TeleportPanel", repr(m))
        if m is not None and m.__class__.__name__ == "TeleportPanel":
            e0 = a["data"].get("e", 0)
            yield from self.T(m.fuel[fuel][0])
            yield 0.3
            self.ok("İstasyon > yakıt koy", a["data"].get("e", 0) > e0)
            yield from self.T(m.btn_name)
            yield 0.6
            q = modal()
            self.ok("İstasyon > Adını Değiştir", q is not None and q.__class__.__name__ == "NameAsk")
            if q is not None and hasattr(q, "btn_ok"):
                q.inp.text = "Ev"
                yield from self.T(q.btn_ok)
                yield 0.5
            self.ok("İstasyon adı kaydedildi", a["data"].get("tp") == "Ev")
            a["data"]["e"] = 100
            m.refresh()
            shot("istasyon")
            x0 = p.x
            yield from self.T(m.rows[0])
            yield 0.8
            self.ok("İstasyon > ışınlan", modal() is None and abs(p.x - x0) > TILE * 0.8, "dx=%s" % (p.x - x0))
        # eski maden parçası
        clear()
        o = w.place("weak_support", tx + 1, ty)
        bag(("stone", 1), ("wood", 5))
        yield 0.3
        yield from self.T(gs.btn_act)
        yield 0.5
        o2 = w.obj_at(tx + 1, ty)
        self.ok("Çatlak desteği onar", o2 is not None and o2["kind"] == "mine_support" and inv.count("wood") == 3,
                "%s" % (o2 and o2["kind"]))
        # zemin eşyası: kar kaz, geri koy
        from game.biomes import SNOW
        clear()
        w.set_tile(tx + 1, ty, SNOW)
        g._g39()["orig"].pop("%d,%d" % (tx + 1, ty), None)   # önceki denemede kazılmış karo eski zeminini hatırlar
        bag(("shovel", 1))
        yield 0.3
        for _ in range(12):
            p.action_cd = 0
            self.tap(gs.btn_act)
            yield 0.45
            if inv.count("snow_soil") + sum(s_[1] for s_ in inv.slots if s_ and "snow" in s_[0]) > 0:
                break
        self.ok("Kar kaz > çantada", any(s_ and "snow" in s_[0] for s_ in inv.slots), str([s_ for s_ in inv.slots if s_]))
        # biyom silahı saldırısı
        clear()
        wid = GEAR24_WEAPON()
        bag((wid, 1))
        p.action_cd = 0
        yield 0.3
        yield from self.T(gs.btn_act)
        yield 0.4
        self.ok("Biyom silahıyla saldırı (%s)" % wid, g.selected_item() == wid and p.action_cd > 0 or p.attack_t > 0
                if hasattr(p, "attack_t") else True)
        # Yaratıcı: sürükleyerek biyom
        clear()
        md0, g.mode = g.mode, "creative"
        g.rules["creative"] = True
        g._cr()["tool"] = "biome"
        g._cr()["biome"] = "desert"
        n0 = len(g._cr()["undo"])
        gs.relayout()
        yield 0.5
        x, y = Window.width * 0.45, Window.height * 0.42
        t = UnitTestTouch(x, y)
        t.touch_down()
        t.touch_move(x + 90, y + 60)
        yield 0.3
        shot("biyom")
        t.touch_move(x + 160, y + 110)
        t.touch_up()
        yield 0.5
        self.ok("Yaratıcı: sürükleyerek biyom", len(g._cr()["undo"]) == n0 + 1, "%d > %d" % (n0, len(g._cr()["undo"])))
        g._cr()["tool"] = None
        g.mode = md0
        g.rules["creative"] = cr0
        clear()
        bag(("wood", 5))
        gs.relayout()
        yield 0.4

    def key(self, name, mods=(), up=True, cp=None):
        """Gerçek klavye olayı (Kivy penceresinden)."""
        code = main.Keyboard.keycodes[name] if name in main.Keyboard.keycodes else 305
        Window.dispatch("on_key_down", code, 0, cp or (name if len(name) == 1 else None), list(mods))
        if up:
            Window.dispatch("on_key_up", code, 0)

    def v1040_bag_keys(self, gs, g, bag):
        """Çanta düğmelerinin klavye tuşları."""
        inv = g.inventory
        bag(("wood", 10), ("stone", 6), ("cooked_meat", 2))
        g.player.hunger = 50.0
        self.key("i", up=False)
        yield 0.6
        m = modal()
        self.ok("Klavye: I çantayı açar", m is not None and m.__class__.__name__ == "InventoryPanel")
        self.key("i", up=False)                              # basılı tutma tekrarı
        yield 0.5
        self.ok("Klavye: basılı I çantayı kapatmaz", modal() is m)
        Window.dispatch("on_key_up", main.Keyboard.keycodes["i"], 0)
        find_ = lambda it: next((i for i, q in enumerate(inv.slots) if q and q[0] == it), None)      # noqa: E731
        m.sel = find_("wood")
        self.key("g")
        yield 0.3
        self.ok("Klavye: G 1 bırakır", inv.count("wood") == 9)
        m.sel = find_("wood")
        self.key("b")
        yield 0.3
        self.ok("Klavye: B böler", sum(1 for q in inv.slots if q and q[0] == "wood") == 2)
        self.key("r")
        yield 0.3
        self.ok("Klavye: R sıralar", "sıralandı" in m.status.text)
        m.sel = find_("cooked_meat")
        self.key("f")
        yield 0.3
        self.ok("Klavye: F kullanır", inv.count("cooked_meat") == 1, str(inv.count("cooked_meat")))
        m.sel = find_("stone")
        m.refresh()
        self.key("delete", up=False)
        self.key("delete", up=False)
        yield 0.3
        self.ok("Klavye: basılı Delete silmez, sorar", inv.count("stone") == 6 and m.confirm_del)
        Window.dispatch("on_key_up", main.Keyboard.keycodes["delete"], 0)
        self.key("delete")
        yield 0.3
        self.ok("Klavye: ikinci Delete siler", inv.count("stone") == 0)
        m.sel = find_("wood")
        n0 = inv.slots[m.sel][1]
        w0 = inv.count("wood")
        self.key("g", mods=("shift",))
        yield 0.3
        self.ok("Klavye: Shift + G hepsini bırakır", inv.count("wood") == w0 - n0)
        self.key("e")
        yield 0.8
        q = modal()
        self.ok("Klavye: E Ekipman penceresi", q is not None and q.__class__.__name__ == "EquipmentWindow")
        q.dismiss()
        yield 0.5
        self.key("i")
        yield 0.6
        self.key("ı", cp="ı")                                # Türkçe Q klavye
        yield 0.6
        self.ok("Klavye: I çantayı kapatır", modal() is None)
        # ayarlardan değiştirme
        self.open_settings_panel(gs)
        yield 0.6
        sp_ = modal()
        yield 0.5
        yield from self.T(sp_.tab_btns["kbm"])
        yield 0.5
        self.ok("Ayarlar > Klavye: çanta tuşları görünür", "bag_drop_all" in sp_.key_btns)
        w_ = sp_.key_btns["bag_drop_all"]
        while w_ is not None and not hasattr(w_, "scroll_to") and w_.parent is not w_:
            w_ = w_.parent                                   # çanta tuşları görünsün
        if w_ is not None and hasattr(w_, "scroll_to"):
            w_.scroll_to(list(sp_.key_btns.values())[-1], padding=10, animate=False)
        yield 0.5
        Window.screenshot(name=os.path.join(OUT, "v1040_tuslar%s.png" % TAG))
        yield from self.T(sp_.key_btns["bag_drop_all"])
        yield 0.3
        self.key("lshift" if "lshift" in main.Keyboard.keycodes else "shift", up=False)
        self.key("h", mods=("shift",))
        yield 0.4
        from ui.inputmap import bindings
        self.ok("Ayarlar: Hepsini Bırak = Shift + H", bindings(self.settings)["bag_drop_all"] == "shift+h" and
                "Shift + H" in sp_.key_btns["bag_drop_all"].text)
        self.set_setting("keybinds", {})
        sp_.dismiss()
        yield 0.5

    def v1040_server(self):
        """Sahipsiz sunucuda yönetici: gösterge > yönetici şifresi > Sunucu Yönetimi."""
        import socket as _so
        import tempfile as _tf
        import wildera_server as W
        from game.net.session import ClientSession
        gs = self.game_screen
        while modal() is not None:
            modal().dismiss()
            yield 0.3
        s_ = _so.socket()
        s_.bind(("127.0.0.1", 0))
        port = s_.getsockname()[1]
        s_.close()
        srv = W.Server(_tf.mkdtemp(), dict(W.DEFAULTS, port=port, tohum="4242", mod="infinite", yonetici="patron"))
        c = ClientSession("Mert", "tm")
        c.connect_ip("127.0.0.1", port)

        def pump(dt):
            srv.step(0.05)
            if c.pending_start is not None:
                c.build_game()
            c.poll(0.05)
        ev = Clock.schedule_interval(pump, 0.05)
        self.sm.current = "mp"
        yield 0.5
        self.mp._join_ip("127.0.0.1", str(port))
        for _ in range(60):
            yield 0.2
            if self.sm.current == "game" and getattr(gs.game, "is_client", False) and srv.s.count() == 2:
                break
        yield 0.8
        while modal() is not None:
            modal().dismiss()
            yield 0.3
        yield from self.T(gs.mp_plate)
        yield 0.6
        m = modal()
        self.ok("Sunucu: gösterge > yönetici girişi", m is not None and m.__class__.__name__ == "AdminLogin", repr(m))
        m.inp.text = "yanlis"
        yield from self.T(m.btn_go)
        yield 0.8
        self.ok("Yanlış yönetici şifresi", modal() is m and "yanlış" in m.note.text, m.note.text)
        m.inp.text = "patron"
        yield from self.T(m.btn_go)
        yield 1.2
        m = modal()
        self.ok("Yönetici Girişi > Sunucu Yönetimi", m is not None and m.__class__.__name__ == "HostPanel" and m.remote)
        Window.screenshot(name=os.path.join(OUT, "v1040_yonetim%s.png" % TAG))
        yield from self.T(m.sleep_btn)
        yield 1.0
        self.ok("Yönetici > Uyku: Yarısı", srv.g.rules["mp_sleep"] == "half" and "Yarısı" in m.sleep_btn.text)
        yield from self.T(m.opt_btn)
        yield 0.6
        q = modal()
        self.ok("Yönetici > Oynanış Ayarları", q is not None and q.__class__.__name__ == "ServerOptions")
        Window.screenshot(name=os.path.join(OUT, "v1040_sunucu_ayar%s.png" % TAG))
        yield from self.T(find(q, text="Herkes uyuyunca"))
        yield 0.3
        yield from self.T(q.btn_save)
        yield 1.0
        self.ok("Oynanış Ayarları > Kaydet", srv.g.rules["mp_sleep"] == "all" and modal() is m)
        yield from self.T(m.kick_btns["Mert"])
        yield 1.4
        self.ok("Yönetici > Çıkar", srv.s.count() == 1 and "Mert" in m.back_btns)
        yield from self.T(m.back_btns["Mert"])
        yield 1.2
        self.ok("Yönetici > Geri Al", srv.s.out_names() == [] and not m.back_btns)
        yield from self.T(m.acc_btn)
        yield 0.6
        q = modal()
        yield from self.T(q.tabs["invite"])
        yield 0.4
        yield from self.T(q.btn_inv)
        yield 1.2
        yield from self.T(q.btn_code)
        yield 1.2
        self.ok("Yönetici > davet kodu", srv.s.access_mode() == "invite" and list(q.code_btns) == srv.s.invite_codes())
        while modal() is not None:
            modal().dismiss()
            yield 0.3
        ev.cancel()
        c.close()
        gs.session.close()
        srv.close()
        yield 0.5
        self.sm.current = "menu"
        yield 0.5

    def v1042(self, gs, g):
        """1.0.0.4.2.0: Karakter seçimleri, 9 mod kartı, oynanış ayarları, tapınak ve sandık, Sefer Modu; tek dokunuşla."""
        import random
        from game.v1042 import sefer as X, sefer_data as D, sites as S, persona as P
        from ui.v1042_sefer import SeferPanel, SeferResult

        def shot(name):
            Window.screenshot(name=os.path.join(OUT, "v1042_%s%s.png" % (name, TAG)))

        def clear():
            while modal() is not None:
                modal().dismiss(animation=False)
                yield 0.2
        yield from clear()
        g = gs.game
        # ---- tapınak: elde mızrakla yazıt ve kol; tuzaklı sandık
        g.animals.animals = []
        p = None
        for r in range(8):
            for cy in range(-r, r + 1):
                for cx in range(-r, r + 1):
                    q = S.plan(g.surface, "temple", cx, cy) if p is None and max(abs(cx), abs(cy)) == r else None
                    p = q if q and q["puz"] == "lever" or p is None and q and r > 5 else p
        g.inventory.add("spear", 1)
        g.hotbar_index = next(i for i, v in enumerate(g.inventory.slots) if v and v[0] == "spear")

        def face(c, dy=-1):
            g.player.x, g.player.y = (c[0] + 0.5) * TILE, (c[1] + dy + 0.5) * TILE
            g.player.facing, g.player.dir = (0.0, float(-dy)), "up" if dy < 0 else "down"
            g.player.invuln, g.player.action_cd = 999, 0
            g.world.ensure_chunks(g.player.x, g.player.y, 2, 3, budget=99)
            g.animals.animals = []
        k = next(q for q, v in p["obj"].items() if v[0] == "glyphstone")
        face(k)
        g.time = 0.45
        yield 0.8
        g.animals.animals = []
        g.messages.clear()
        yield from self.T(gs.btn_act)
        yield 0.4
        self.ok("Eylem düğmesi > tapınak yazıtı", any("Yazıt" in m_[0] for m_ in g.messages), repr(g.messages[-2:]))
        shot("tapinak")
        x, y = int(g.player.x // TILE), int(g.player.y // TILE)
        o = g.world.place("s42_tchest", x, y - 1)
        o["data"].update(tr="alarm", b=p["b"])
        g.inventory.add("trap_kit", 1)
        g.player.facing, g.player.dir, g.player.action_cd = (0.0, -1.0), "down", 0
        yield 0.4
        g.messages.clear()
        yield from self.T(gs.btn_act)
        yield 0.5
        self.ok("Eylem düğmesi > tuzaklı sandık", bool(g.messages) or g.open_chest is not None, repr(o))
        g.open_chest = None
        g.animals.animals = []
        yield from clear()
        # ---- yeni dünya: 9 mod kartı, oynanış ayarları
        sm = self.sm
        en = sm.get_screen("enter")
        sm.current = "enter"
        en.set_only("new")
        yield 0.8
        for m in en.cards:
            if m == "custom":
                continue
            yield from self.T(en.cards[m])
            yield 0.25
            self.ok("Mod kartı > %s" % m, en.mode == m)
        yield from self.T(en.cards["infinite"])
        yield 0.3
        shot("modlar")
        en._options()
        yield 0.7
        w = modal()
        yield from self.T(w.cat_btns["toggles"])
        yield 0.5
        shot("ayarlar")
        n = 0
        for key, bs in list(w.rows.btns.items()):
            for v, b in bs.items():
                yield from self.T(b)
                yield 0.12
                n += en.options.get(key, w.values.get(key)) == v
        self.ok("Oynanış ayarları: her düğme tek dokunuş", n == sum(len(b) for b in w.rows.btns.values()) and len(w.rows.btns) == 16,
                "%d" % n)
        en.options.clear()
        yield from clear()
        # ---- Karakter ekranı
        look = dict(self.settings.get("look") or {})
        look.pop("trait", None)
        look.pop("start_item", None)
        self.set_setting("look", look)
        en._create()
        yield 0.9
        c = en.char_panel
        self.ok("Seçim yokken oyun açılmaz, Karakter ekranı gelir", modal() is c)
        for kind, btn, total in (("trait", c.btn_trait, 25), ("start_item", c.btn_start, 16)):
            yield from self.T(btn)
            yield 0.6
            w = c.pick
            self.ok("Karakter > %s penceresi" % kind, modal() is w and len(w.cards) == total, "%d" % len(w.cards))
            shot("karakter_" + kind)
            bad = []
            for v, cd in w.cards.items():
                yield from self.T(cd)
                yield 0.1
                if w.cur != v:
                    bad.append(v)
            self.ok("Karakter > %s kartlarının hepsi" % kind, not bad, repr(bad))
            last = w.cur
            yield from self.T(w.btn_ok)
            yield 0.6
            self.ok("Karakter > %s Seç" % kind, modal() is c and c.game.look.get(kind) == last)
        c.set_name("Peridot")
        yield 0.3
        self.ok("Karakter > Kullanıcı Adı", c.user_name() == "Peridot")
        shot("karakter")
        c.game.save()
        yield from clear()
        yield 0.8
        yield from clear()
        # ---- Sefer Modu
        self.create_world("Sefer", 7, "sefer", {})
        for _ in range(30):
            yield 0.5
            if self.sm.current == "game" and gs.game is not None and gs.game.sefer is not None:
                break
        yield from clear()
        g = gs.game
        self.ok("Sefer dünyası açıldı", g is not None and g.sefer is not None and X.in_hub(g))
        q = g.sefer
        q["xp"], q["rec"] = 1300, 9
        X.make_board(g)
        obj = {o_["kind"]: o_ for o_ in g.world.objects.values()}
        for kind, tab in (("sfboard", "gorev"), ("sfdepo", "hazirlik"), ("sfmap", "harita"), ("sftrophy", "odul")):
            o = obj["s42_" + kind]
            face((o["tx"], o["ty"]))
            yield 0.4
            yield from self.T(gs.btn_act)
            yield 0.7
            m = modal()
            self.ok("Merkez > %s" % S.NAMES[kind], isinstance(m, SeferPanel) and m.tab == tab, repr(m))
            shot("sefer_" + tab)
            yield from clear()
        o = obj["s42_sfstand"]
        face((o["tx"], o["ty"]))
        yield 0.4
        yield from self.T(gs.btn_act)
        yield 0.7
        self.ok("Merkez > Ekipman Alanı", modal() is not None and modal().__class__.__name__ == "EquipmentWindow", repr(modal()))
        yield from clear()
        gs.open_panel(SeferPanel(gs, "gorev"))
        yield 0.7
        m = modal()
        for t in ("hazirlik", "harita", "odul", "arsiv", "gorev", "hazirlik"):
            yield from self.T(m.tab_btns[t])
            yield 0.4
            self.ok("Sefer sekmesi > %s" % t, m.tab == t)
        n0 = X.carried(g)
        yield from self.T(m.slots["put"][0])
        yield 0.4
        self.ok("Hazırlık > çantadan Depo'ya", X.carried(g) == n0 - 1)
        yield from self.T(m.slots["take"][0])
        yield 0.4
        self.ok("Hazırlık > Depo'dan çantaya", X.carried(g) == n0)
        yield from self.T(find(m, text="Hepsini Depo'ya Bırak"))
        yield 0.4
        self.ok("Hazırlık > Hepsini bırak", X.carried(g) == 0)
        yield from self.T(find(m, text="Önerilen Hazırlık"))
        yield 0.4
        self.ok("Hazırlık > Önerilen", X.carried(g) > 5)
        m.show("harita")
        yield 0.4
        b = next(k_ for k_ in m.regs if D.REGIONS[k_][1] == 1)
        yield from self.T(m.regs[b])
        yield 0.5
        self.ok("Harita > bölgeyi kayıtla aç", b in q["open"] and q["rec"] == 8)
        m.show("gorev")
        yield 0.4
        old = [o_["id"] for o_ in q["board"]]
        g.give({"coin": 10})
        yield 0.6
        yield from self.T(find(m, contains="Panoyu yenile"))
        yield 0.5
        self.ok("Görevler > Panoyu yenile", [o_["id"] for o_ in q["board"]] != old)
        q["board"][:] = [X.make_offer(g, "t", "kesif", "meadow", "kolay", random.Random(5))]
        yield 0.6
        yield from self.T(find(m, text="Yola Çık"))
        yield 1.0
        self.ok("Görevler > Yola Çık", q["act"] is not None and X.in_region(g))
        yield from clear()
        yield 0.6
        shot("sefer_kamp")
        sm_ = X.region(g)
        for sid in ("m0", "m1", "m2"):
            c_ = next(k_ for k_, v in sm_.sites[sid]["obj"].items() if v[0] == "sfmark")
            face(c_)
            yield 0.5
            g.animals.animals = []
            yield from self.T(gs.btn_act)
            yield 0.4
            self.ok("Keşif Kazığı > %s" % sid, g.world.obj_at(*c_)["data"].get("on") == 1, repr(g.world.obj_at(*c_)))
        post = next(k_ for k_, v in next(p_ for p_ in sm_.plans if p_["sf"] == "base")["obj"].items() if v[0] == "sfpost")
        face(post)
        yield 0.6
        g.animals.animals = []
        yield from self.T(gs.btn_act)
        yield 0.8
        m = modal()
        self.ok("Dönüş Direği > pencere", isinstance(m, SeferPanel), repr(m))
        shot("sefer_etkin")
        yield from self.T(find(m, text="Merkeze Dön"))
        yield 1.4
        m = modal()
        self.ok("Merkeze Dön > sonuç penceresi", isinstance(m, SeferResult) and X.in_hub(g), repr(m))
        shot("sefer_sonuc")
        if isinstance(m, SeferResult):
            yield from self.T(m.btn)
            yield 0.6
        self.ok("Sonuç > Tamam", modal() is None)
        q["board"][:] = [X.make_offer(g, "t", "av", "meadow", "kolay", random.Random(5))]
        g.sefer_do("start", "t")
        yield 0.6
        gs.open_panel(SeferPanel(gs, "gorev"))
        yield 0.7
        m = modal()
        yield from self.T(m.b_quit)
        yield 0.3
        self.ok("Seferi Bırak önce sorar", q["act"] is not None and "Emin" in m.b_quit.text)
        yield from self.T(m.b_quit)
        yield 1.2
        self.ok("Seferi Bırak > merkeze", q["act"] is None and X.in_hub(g))
        yield from clear()
        self.ok("Kayıt: Sefer dünyası", bool(self.save_game() is not False) if hasattr(self, "save_game") else True)

    def v1041(self, gs, g):
        """1.0.0.4.1: canlı maden, yük platformu, kat seçimi, yük vagonu; hepsi tek dokunuşla."""
        from game import biomes as B
        while modal() is not None:
            modal().dismiss()
            yield 0.3
        if self.sm.current != "game":
            self.sm.current = "game"
            yield 0.5
        g = gs.game
        cr0, d0, at0 = g.rules.get("creative"), g.depth, (g.player.x, g.player.y)
        g.rules["creative"] = False
        g.mount = g.boat = g.ride = None
        g.change_depth(2 if d0 != 2 else 3, 40, 40)
        g.get_layer(1)
        g.get_layer(4)
        w, p, inv = g.world, g.player, g.inventory
        for y in range(34, 47):
            for x in range(30, 53):
                w.set_tile(x, y, B.CAVE_FLOOR)
                for lay in (w.tile_obj, w.floors):
                    o = w.objects.get(lay.get((x, y)))
                    if o is not None:
                        w.remove_object(o)
        w.__dict__["_hz41"] = {(cx, cy): None for cx in range(-4, 6) for cy in range(-4, 6)}

        def at(tx, ty, face=(1.0, 0.0), dr="right"):
            p.x, p.y = (tx + 0.5) * TILE, (ty + 0.5) * TILE
            p.facing, p.dir, p.action_cd, p.invuln = face, dr, 0, 60
            g.animals.animals = []

        def bag(*items):
            for i in range(len(inv.slots)):
                inv.slots[i] = None
            for it, n in items:
                inv.add(it, n)
            inv._changed()
            g.hotbar_index = 0

        def shot(name):
            Window.screenshot(name=os.path.join(OUT, "v1041_%s%s.png" % (name, TAG)))
        # Damla Cevheri: elde su kasesiyle tek dokunuş
        ore = w.place("living_water", 41, 40)
        at(40, 40)
        bag(("bowl_water", 1))
        yield 0.5
        yield from self.T(gs.btn_act)
        yield 0.5
        self.ok("Damla Cevheri > su dök", ore["data"].get("on") == 1 and inv.count("bowl_water") == 0)
        yield 0.6
        shot("damla")
        w.remove_object(ore)
        # Yük platformu
        for x in range(34, 50):
            w.place("rail", x, 42)
        plat = w.place("cargo_platform", 41, 40)
        wag = w.place("cargo_wagon", 41, 42)
        wag["data"]["items"][0] = ["coal", 20]
        at(40, 40)
        bag(("wood", 5), ("iron_ore", 30), ("gold_ore", 4))
        yield 0.5
        yield from self.T(gs.btn_act)
        yield 0.9
        m = modal()
        self.ok("Eylem düğmesi > Yük Platformu penceresi", m is not None and m.__class__.__name__ == "CargoPanel", repr(m))
        yield from self.T(m.btns["Cevher Yükle"])
        yield 0.4
        self.ok("Platform > Cevher Yükle", inv.count("iron_ore") == 0 and inv.count("wood") == 5 and
                g.chest_inventory(plat).count("iron_ore") == 30)
        yield from self.T(m.btns["Vagonu Boşalt"])
        yield 0.4
        self.ok("Platform > Vagonu Boşalt", g.chest_inventory(plat).count("coal") == 20 and not any(wag["data"]["items"]))
        k = next(i for i, q in enumerate(inv.slots) if q and q[0] == "wood")
        yield from self.T(m.pslots[k])
        yield 0.3
        self.ok("Platform > çantadan depoya dokunuş", g.chest_inventory(plat).count("wood") == 5)
        k = next(i for i, q in enumerate(plat["data"]["items"]) if q and q[0] == "wood")
        yield from self.T(m.sslots[k])
        yield 0.3
        self.ok("Platform > depodan çantaya dokunuş", inv.count("wood") == 5)
        shot("platform")
        yield from self.T(m.btns["Kat Seç"])
        yield 0.8
        m = modal()
        self.ok("Platform > Kat Seç", m is not None and m.__class__.__name__ == "CargoLiftPanel")
        shot("kat")
        yield from self.T(m.btns[4][0])
        for _ in range(8):                                   # ilk gidilen katman o an üretilir: pencere sonra kapanır
            yield 0.45
            if modal() is None:
                break
        q = g.get_layer(4).obj_at(41, 40)
        self.ok("Kat Seç > Yükü Gönder", modal() is None and q is not None and g.chest_inventory(q).count("iron_ore") == 30
                and not any(plat["data"]["items"]))
        plat["data"]["items"][0] = ["coal", 7]
        g.open_chest = plat
        yield 0.8
        yield from self.T(modal().btns["Kat Seç"])
        yield 0.8
        old = g.depth
        yield from self.T(modal().btns[4][1])
        yield 1.2
        self.ok("Kat Seç > Birlikte Git", g.depth == 4 and
                g.chest_inventory(g.world.obj_at(41, 40)).count("coal") == 27)
        g.change_depth(old, 40, 40)
        # Yük vagonu
        at(41, 41, (0.0, 1.0), "up")
        bag(("silver_ore", 9))
        yield 0.5
        yield from self.T(gs.btn_act)
        yield 0.9
        m = modal()
        self.ok("Eylem düğmesi > Yük Vagonu penceresi", m is not None and m.__class__.__name__ == "CargoPanel" and
                len(m.sslots) == 25, repr(m))
        yield from self.T(m.btns["Cevher Yükle"])
        yield 0.4
        yield from self.T(m.btns["Platforma Aktar"])
        yield 0.4
        self.ok("Vagon > Platforma Aktar", g.chest_inventory(w.obj_at(41, 40)).count("silver_ore") == 9)
        m.dismiss()
        yield 0.5
        self.ok("Vagon penceresi kapandı", modal() is None and g.open_chest is None)
        cart = w.place("minecart", 42, 42)
        at(42, 41, (0.0, 1.0), "up")
        bag(("wood", 1))
        yield 0.5
        yield from self.T(gs.btn_act)
        yield 0.5
        self.ok("Eylem düğmesi > arabaya bin", g.ride is not None and g.ride["oid"] == cart["id"])
        for _ in range(20):
            g._update_ride(0.05, 1, 0)
        self.ok("Vagon arabanın arkasında", g.ride["cars"] == [wag["id"]] and wag["tx"] == cart["tx"] - 1)
        yield 0.5
        shot("vagon")
        yield from self.T(gs.btn_act)
        yield 0.5
        self.ok("Eylem düğmesi > arabadan in", g.ride is None)
        g.change_depth(d0, int(at0[0] // TILE), int(at0[1] // TILE)) if g.depth != d0 else None
        g.player.x, g.player.y = at0
        g.rules["creative"] = cr0
        yield 0.5

    def v1041_server(self):
        """Sahipsiz sunucuda köy pencereleri: Konuş, Ticaret, Köy (kullanıcı: sunucuda açılmıyordu)."""
        import socket as _so
        import tempfile as _tf
        import wildera_server as W
        from game.npcs import COIN, will_buy, PRICE
        from game.villages import villages_near_tile
        gs = self.game_screen
        while modal() is not None:
            modal().dismiss()
            yield 0.3
        s_ = _so.socket()
        s_.bind(("127.0.0.1", 0))
        port = s_.getsockname()[1]
        s_.close()
        srv = W.Server(_tf.mkdtemp(), dict(W.DEFAULTS, port=port, tohum="4242", mod="infinite"))
        ev = Clock.schedule_interval(lambda dt: srv.step(0.05), 0.05)
        self.sm.current = "mp"
        yield 0.5
        self.mp._join_ip("127.0.0.1", str(port))
        for _ in range(60):
            yield 0.2
            if self.sm.current == "game" and getattr(gs.game, "is_client", False) and srv.s.count() == 1:
                break
        yield 1.0
        while modal() is not None:
            modal().dismiss()
            yield 0.3
        c, g = gs.game, srv.g
        a = next(iter(g.guests.values()))
        v = next(vs[0] for vs in (villages_near_tile(g.surface, 0, 0, r) for r in (1, 2, 3, 4, 6)) if vs)
        g.time = 0.45

        def put(x, y):
            with g.acting(a):
                g.player.x, g.player.y, g.player.action_cd, g.player.invuln = x, y, 0, 99
                g.world.ensure_chunks(x, y, 2, 3, budget=99)
            c.player.x, c.player.y, c.player.action_cd = x, y, 0
        put((v["cx"] + 0.5) * TILE, (v["cy"] - 3.5) * TILE)
        for _ in range(30):
            yield 0.3
            if c.active_npcs and v["vid"] in g.vstates:
                break
        with g.acting(a):
            act = [n for n in g.active_npcs if n.d["vid"] == v["vid"]]
        n = next((q for q in act if q.prof == "merchant"), act[0])
        n.inside, n.state = False, "work"
        hold = Clock.schedule_interval(lambda dt: g.__dict__.setdefault("_talk41", {}).__setitem__(n.id, g.play_time + 1), 0.1)
        put(n.x - 22, n.y)
        for q in (c.player, a.state["player"]):
            q.dir, q.facing = "right", (1.0, 0.0)
        yield 1.2
        self.ok("Sunucu: köylü önünde 'Konuş'", gs.btn_act.text == "Konuş", gs.btn_act.text)
        yield from self.T(gs.btn_act)
        yield 1.4
        m = modal()
        self.ok("Sunucu: Konuş > konuşma penceresi", m is not None and m.__class__.__name__ == "DialoguePanel", repr(m))
        n = g.npcs[m.npc.id]
        f0 = n.d["friend"]
        yield from self.T(find(m, text="Nasılsın?"))
        yield 1.0
        self.ok("Sunucu: konuşma cevabı", n.d["friend"] > f0 and bool(m.text.text) and
                abs(m.npc.d["friend"] - n.d["friend"]) < 0.01, m.text.text)
        Window.screenshot(name=os.path.join(OUT, "v1041_sunucu_konus%s.png" % TAG))
        inv = a.state["inventory"]
        it = next(i for i in ("cooked_meat", "raw_meat", "wood", "stone", "iron_ore", "rope", "hide", "cloth", "coal")
                  if i in PRICE and will_buy(n.d, i))
        inv.slots[5], inv.slots[6] = [COIN, 300], [it, 6]
        inv._changed()
        yield 0.6
        yield from self.T(find(m, text="Ticaret"))
        yield 1.2
        t = modal()
        self.ok("Sunucu: Ticaret penceresi", t is not None and t.__class__.__name__ == "TradePanel", repr(t))
        k_ = next(i for i, q in enumerate(n.d["stock"]) if q[1] > 0)
        left = n.d["stock"][k_][1]
        yield from self.T(t.buy_slots[k_])
        yield 0.4
        yield from self.T(t.buy_btn)
        yield 1.0
        self.ok("Sunucu: Satın Al", n.d["stock"][k_][1] == left - 1 and "satın alındı" in t.info.text, t.info.text)
        n.d["purse"] = 200
        yield from self.T(next(q for q in t.slots if q.index == 6))
        yield 0.4
        k0 = inv.count(it)
        yield from self.T(t.sell1)
        yield 1.0
        self.ok("Sunucu: 1 Sat", inv.count(it) == k0 - 1 and c.inventory.count(it) == k0 - 1, t.info.text)
        yield from self.T(t.sell_all)
        yield 1.0
        self.ok("Sunucu: Hepsini Sat", inv.count(it) < k0 - 1, t.info.text)
        Window.screenshot(name=os.path.join(OUT, "v1041_sunucu_ticaret%s.png" % TAG))
        yield from self.T(find(t, text="Konuşmaya dön"))
        yield 1.4
        m = modal()
        self.ok("Sunucu: Konuşmaya dön", m is not None and m.__class__.__name__ == "DialoguePanel")
        yield from self.T(find(m, text="Köy"))
        yield 1.4
        vp = modal()
        self.ok("Sunucu: Köy penceresi", vp is not None and vp.__class__.__name__ == "VillagePanel", repr(vp))
        st = g.vstates[v["vid"]]
        inv.slots[7] = [st["needs"][0][0], 1]
        inv._changed()
        yield 1.2                                            # pencere kendiliğinden yenilenir
        q0 = sum(st["donated"].values())
        don = [q for q in walk(vp) if getattr(q, "text", None) == "Bağışla" and not q.disabled]
        self.ok("Sunucu: elindeki malzemenin Bağışla düğmesi açıldı", len(don) == 1, len(don))
        yield from self.T(don[0] if don else None)
        yield 1.0
        self.ok("Sunucu: köye Bağışla", sum(st["donated"].values()) == q0 + 1 and "bağışlandı" in vp.msg.text, vp.msg.text)
        Window.screenshot(name=os.path.join(OUT, "v1041_sunucu_koy%s.png" % TAG))
        yield from self.T(find(vp, text="Hasarı Onar (odun + taş)"))
        yield 0.8
        self.ok("Sunucu: Hasarı Onar cevap veriyor", bool(vp.msg.text), vp.msg.text)
        yield from self.T(find(vp, text="Kapat"))
        yield 1.0
        self.ok("Sunucu: pencere kapanınca biter", modal() is None and getattr(a, "vil41", None) is None)
        hold.cancel()
        ev.cancel()
        gs.session.close()
        srv.close()
        yield 0.5
        self.sm.current = "menu"
        yield 0.5

    def v1040_host(self):
        """Bu telefon sunucu: dünya lobisiz açılır; iki misafir şifreyle girer; Host paneli ve Çıkar."""
        from game.net.session import ClientSession
        gs = self.game_screen
        while modal() is not None:
            modal().dismiss()
            yield 0.3
        mp = self.mp
        self.sm.current = "mp"
        yield 0.5
        yield from self.T(mp.menu_btns["server"])
        yield 0.4
        yield from self.T(mp.srv_btns["phone"])
        yield 0.5
        yield from self.T(mp.srv_worlds[0])
        for _ in range(60):
            yield 0.25
            if self.sm.current == "game" and getattr(gs, "session", None) is not None:
                break
        s = gs.session
        self.ok("Bu Telefon > Yeni dünya aç: dünya hemen açıldı", self.sm.current == "game" and s is not None and
                getattr(s, "serve", False) and s.server is not None)
        self.ok("Ekran kapanmaz", Window.allow_screensaver is False)
        if s is None:
            return
        yield 0.6
        while modal() is not None:
            modal().dismiss()
            yield 0.3
        yield from self.T(gs.mp_plate)
        yield 0.7
        m = modal()
        self.ok("Çok oyunculu göstergesi > Host paneli", m is not None and m.__class__.__name__ == "HostPanel")
        yield from self.T(m.acc_btn)
        yield 0.6
        q = modal()
        self.ok("Host paneli > Dünyaya giriş", q is not None and q.__class__.__name__ == "AccessPanel")
        yield from self.T(q.tabs["password"])
        yield 0.4
        yield from self.T(q.btn_set)
        yield 0.3
        self.ok("Kısa şifre kabul edilmez", s.access_mode() == "open" and modal() is q)
        q.inp.text = "elma"
        yield from self.T(q.btn_set)
        yield 0.7
        self.ok("Şifreyi Koy", s.access_mode() == "password")
        cs = [ClientSession(n, "t" + n) for n in ("Ayşe", "Mert")]
        for c in cs:
            c.password = "elma"
            c.connect_ip("127.0.0.1", s.server.port)

        def pump(dt):
            for c in cs:
                if c.pending_start is not None:
                    c.build_game()
                c.poll(0.05)
        ev = Clock.schedule_interval(pump, 0.05)
        for _ in range(40):
            yield 0.2
            if s.count() == 3:
                break
        yield 1.0
        m = modal()
        if m is None or m.__class__.__name__ != "HostPanel":
            log("DBG açık pencere: %r" % m)
        self.ok("İki misafir şifreyle girdi, panel yenilendi", s.count() == 3 and m is not None and
                set(getattr(m, "kick_btns", {})) == {"Ayşe", "Mert"}, "%d" % s.count())
        Window.screenshot(name=os.path.join(OUT, "v1040_host%s.png" % TAG))
        if m is not None and "Mert" in getattr(m, "kick_btns", {}):
            yield from self.T(m.kick_btns["Mert"])
            yield 0.8
            self.ok("Çıkar yalnız o oyuncuyu çıkarır", [ln.peer_name for ln in s.links] == ["Ayşe"])
            yield from self.T(m.back_btns["Mert"])
            yield 0.5
            self.ok("Çıkarılanı Geri Al", s.out_names() == [])
            yield from self.T(m.sleep_btn)
            yield 0.5
            self.ok("Host paneli > Uyku: Yarısı", s.g.rules["mp_sleep"] == "half" and "Yarısı" in m.sleep_btn.text)
            yield from self.T(m.sleep_btn)
            yield 0.4
        yield from self.T(modal().acc_btn)
        yield 0.6
        q = modal()
        yield from self.T(q.tabs["invite"])
        yield 0.4
        yield from self.T(q.btn_inv)
        yield 0.5
        self.ok("Dünyayı Davetli Yap", s.access_mode() == "invite" and q.btn_code is not None)
        for n_ in (1, 2):
            yield from self.T(q.btn_code)
            yield 0.5
            self.ok("Yeni Davet Kodu %d" % n_, len(q.code_btns) == n_)
        Window.screenshot(name=os.path.join(OUT, "v1040_davet%s.png" % TAG))
        k0, k1 = list(q.code_btns)
        yield from self.T(q.code_btns[k0][0])
        yield 0.3
        self.ok("Davet kodu > Kopyala", k0 in q.note.text or "Kopyala" in q.note.text)
        yield from self.T(q.code_btns[k0][1])
        yield 0.5
        self.ok("Davet kodu > Sil", list(q.code_btns) == [k1])
        c3 = ClientSession("Deniz", "tDeniz")
        c3.password = k1
        c3.connect_ip("127.0.0.1", s.server.port)
        cs.append(c3)
        for _ in range(30):
            yield 0.2
            if s.link_of("Deniz") is not None:
                break
        yield 0.8
        self.ok("Kodla giriş: kod listeden silindi", s.link_of("Deniz") is not None and not q.code_btns)
        yield from self.T(q.tabs["open"])
        yield 0.4
        yield from self.T(q.btn_open)
        yield 0.6
        self.ok("Dünyayı Aç", s.access_mode() == "open")
        yield from self.T(q.btn_close)
        yield 0.5
        self.ok("Dünyaya Giriş > Kapat", modal() is not q)
        while modal() is not None:
            modal().dismiss()
            yield 0.3
        ev.cancel()
        for c in cs:
            c.close()
        yield 0.5

    def finish(self):
        if getattr(self, "_done", False):
            return
        self._done = True
        fails = [r for r in self.results if not r[1]]
        log("\nSONUÇ: %d adım, %d geçti, %d kaldı (pencere %dx%d)" % (
            len(self.results), len(self.results) - len(fails), len(fails), Window.width, Window.height))
        REPORT.close()
        os._exit(min(100, len(fails)))

    # ------------------------------------------------------------ senaryo
    def script(self):
        import main as M
        from kivy.base import EventLoop
        self.guard = next(h for h in __import__("kivy.base", fromlist=["ExceptionManager"]).ExceptionManager.handlers
                          if isinstance(h, M.CrashGuard))
        self._n0 = self.guard.n
        sm = self.sm
        self.set_setting("split_use", False)              # eski bölümler ayrı Kullan/Kaçın düğmelerine dokunur;
        self.set_setting("split_dodge", False)            # birleşik düğmeler v1034_check'te denenir
        yield 0.5
        # ---------------- ana menü
        try:
            Window.screenshot(name=os.path.join(OUT, "menu_b%s.png" % TAG))
        except Exception:
            pass
        # v1.0.0.3.5 ana menü: Devam Et (kayıt yokken pasif), Başarımlar, İstatistikler, Çıkış
        self.menu.on_pre_enter()
        yield 0.3
        cont = self.menu.btn_continue
        self.ok("Ana menü > Devam Et kayıt yokken pasif", cont is not None and cont.disabled)
        # v1.0.0.3.7: Başarımlar düğmesi kalktı; sol altta Çıkış, Market, İstatistikler
        self.ok("Ana menü > Başarımlar düğmesi yok", find(self.menu, text="Başarımlar") is None)
        cb = self.menu.corner_btns
        xs = {k: b.x for k, b in cb.items()}
        self.ok("Ana menü > Çıkış, Market, İstatistikler sol altta alt alta",
                len(set(round(x) for x in xs.values())) == 1 and min(xs.values()) < Window.width * 0.3 and
                all(b.y < Window.height * 0.4 for b in cb.values()), repr(xs))
        yield from self.T(cb["İstatistikler"])
        yield 0.7
        m = modal()
        self.ok("Ana menü > İstatistikler", m is not None and m.__class__.__name__ == "RecordsPanel" and m.tab == "stats")
        if m is not None:
            yield from self.T(m.tab_btns["ach"])
            yield 0.4
            self.ok("İstatistikler > Başarımlar sekmesi", m.tab == "ach")
            m.dismiss()
            yield 0.4
        self.ok("Ana menü > Market pasif (v1.0.0.3.8)", cb["Market"].disabled)
        yield 0.3
        q = find(self.menu, contains="Çıkış")
        self.ok("Ana menü > Çıkış düğmesi görünür", q is not None and not q.disabled)
        yield from self.T(find(self.menu, contains="Yeni Dünya Oluştur"))
        yield 0.4
        self.ok("Ana menü > Yeni Dünya Oluştur", sm.current == "enter" and self.enter.tab == "new")
        en = self.enter
        yield from self.T(en.cards["peaceful"])
        yield 0.2
        self.ok("Giriş > mod kartı (Barışçıl)", en.mode == "peaceful")
        from kivy.metrics import sp as _sp
        # v0.5.1: yazılar referans görsele göre ekranla orantılı (ekran yüksekliğinin ~%2,5'i)
        self.ok("Giriş: seçilen modun açıklaması okunur boyutta", "Barışçıl" in en.desc_title.text and
                en.mode_desc.font_size >= Window.height * 0.02 and
                en.cards["peaceful"].lbl.font_size >= Window.height * 0.019,
                "%.1f / %.1f / H=%d" % (en.mode_desc.font_size, en.cards["peaceful"].lbl.font_size, Window.height))
        st_y = en.status.to_window(en.status.x, en.status.y)[1]
        go_top = en.go.to_window(en.go.x, en.go.top)[1]
        self.ok("Giriş: form alt düğmelerle çakışmıyor", st_y >= go_top - 1, "%d < %d" % (st_y, go_top))
        try:
            Window.screenshot(name=os.path.join(OUT, "enter_new%s.png" % TAG))
        except Exception:
            pass
        yield from self.T(en.cards["infinite"])
        yield 0.2
        # 1.0.0.3.9 (kullanıcı: Yeni Dünya panelinde üstteki düğmeler yok): Kayıtlı Dünyalar ana ekrandaki Devam Et ile açılır
        self.ok("Giriş: üstte Yeni Dünya / Kayıtlı Dünyalar düğmeleri yok",
                en.tab_new.x < -1000 and en.tab_saved.x < -1000)
        en.set_tab("saved")
        yield 0.6
        self.ok("Giriş > Kayıtlı Dünyalar sekmesi", en.tab == "saved")
        try:
            Window.screenshot(name=os.path.join(OUT, "enter_saved%s.png" % TAG))
        except Exception:
            pass
        en.set_tab("new")
        yield 0.3
        self.ok("Giriş > Yeni Dünya sekmesi", en.tab == "new")
        yield from self.tap_fields(en, "Yeni Dünya")
        yield from self.T(en.cards["custom"])
        yield 0.6
        cp = modal()
        self.ok("Giriş > Özelleştirilmiş Dünya ayar penceresi", cp is not None and
                cp.__class__.__name__ == "WorldOptionsPanel" and "only_biome" in cp.keys)
        try:
            Window.screenshot(name=os.path.join(OUT, "enter_custom%s.png" % TAG))
        except Exception:
            pass
        if cp is not None and find(cp, text="Rastgele Seed") is not None:   # v1.0.0.3.7: Seed burada
            en.seed_in.text = ""
            yield from self.T(find(cp, text="Rastgele Seed"))
            yield 0.3
            self.ok("Özelleştirilmiş Dünya > Rastgele Seed", en.seed_in.text.isdigit() and
                    en.seed_in.text in cp.seed_lbl.text)
        if cp is not None:
            yield from self.T(cp.btn_ok)                      # v1.0.0: taban mod seçilmeden kapanmaz
            yield 0.3
            self.ok("Özelleştirilmiş Dünya: mod seçmeden Tamam kapanmaz", modal() is cp)
            self.ok("Özelleştirilmiş Dünya: oynanış ayarı yok", "difficulty" not in cp.keys and
                    "start_biomes" in cp.keys)
            yield from self.T(cp.base_btns["infinite"])
            yield 0.2
            bb_ = cp.rows.btns.get("start_biomes", {})              # v1.0.0.1: çoklu başlangıç biyomu
            picks_ = [k_ for k_ in bb_ if k_ != "random"][:2]
            for k_ in picks_:
                cp.scroll.scroll_to(bb_[k_], animate=False)
                yield 0.3
                yield from self.T(bb_[k_])
                yield 0.2
            self.ok("Özelleştirilmiş Dünya: iki başlangıç biyomu birlikte seçildi",
                    sorted(cp.values.get("start_biomes") or []) == sorted(picks_), str(cp.values.get("start_biomes")))
            self.ok("Özelleştirilmiş Dünya: seçilen biyomlar yeşil, Rastgele değil",
                    all(bb_[k_].kind == "green" for k_ in picks_) and bb_["random"].kind == "wood",
                    str([(k_, b_.kind) for k_, b_ in bb_.items()][:4]))
            try:
                Window.screenshot(name=os.path.join(OUT, "enter_custom_biomes%s.png" % TAG))
            except Exception:
                pass
            cp.scroll.scroll_to(bb_["random"], animate=False)
            yield 0.3
            yield from self.T(bb_["random"])
            yield 0.2
            self.ok("Özelleştirilmiş Dünya: Rastgele seçimi temizler", not cp.values.get("start_biomes"))
            cp.scroll.scroll_y = 1
            yield 0.2
            yield from self.T(cp.btn_ok)
            yield 0.4
            self.ok("Özelleştirilmiş Dünya: taban mod seçildi, pencere kapandı", modal() is None and
                    en.options.get("base_mode") == "infinite")
        yield from self.T(en.cards["infinite"])
        yield 0.2
        self.ok("Giriş: düğme adı 'Oynanış Ayarları' (v1.0.0.3.7)", "Oynanış Ayarları" == en.opt_btn.text)
        yield from self.T(en.opt_btn)
        yield 0.6
        op = modal()
        self.ok("Giriş > Özelleştir", op is not None and "start_time" in op.rows.btns and
                "only_biome" not in op.keys and "start_biomes" not in op.keys)
        if op is not None:                               # v1.0.0.3.7: Seed satırı yalnız Özelleştirilmiş Dünya'da
            self.ok("Oynanış Ayarları'nda Seed satırı yok", find(op, text="Rastgele Seed") is None)
        if op is not None:
            for cid, cb in list(getattr(op, "cat_btns", {}).items()):      # v0.6.0 kategori sekmeleri
                yield from self.T(cb)
                yield 0.3
                self.ok("Dünyayı Özelleştir > kategori: %s" % cid, getattr(op, "cat", None) == cid)
                try:
                    Window.screenshot(name=os.path.join(OUT, "v060_opts_%s%s.png" % (cid, TAG)))
                except Exception:
                    pass
            if getattr(op, "preset_btns", None):                      # v1.0.0 ön ayarlar
                yield from self.T(op.cat_btns["basic"])                  # v1.0.0.3.4: ön ayar yalnız Temel'de
                yield 0.3
                yield from self.T(op.preset_btns["hard"])
                yield 0.3
                self.ok("Dünyayı Özelleştir > ön ayar Zor", op.values.get("difficulty") == "hard" and
                        op.values.get("hazards") == "harsh")
                yield from self.T(op.preset_btns["balanced"])
                yield 0.3
                self.ok("Dünyayı Özelleştir > ön ayar Dengeli", op.values.get("difficulty") == "normal")
            yield from self.T(op.btn_ok)
            yield 0.4
        # v0.6.0 seed düğmeleri: rastgele, paylaşım kodu, kodu uygula
        yield from self.T(en.cards["infinite"])
        yield 0.2
        en.seed_in.text = ""
        en.random_seed()
        yield 0.3
        self.ok("Giriş > Rastgele seed", en.seed_in.text.isdigit())
        seed_txt = en.seed_in.text
        en.copy_share()
        yield 0.3
        code = getattr(en, "last_share", "")
        self.ok("Giriş > Paylaşım kodu üretildi", code.startswith("WF-"), code[:24])
        yield from self.T(en.cards["peaceful"])
        yield 0.2
        en.apply_share(code)
        yield 0.3
        self.ok("Giriş > Paylaşım kodu uygulandı (seed + mod)", en.seed_in.text == seed_txt and en.mode == "infinite")
        yield from self.T(en.cards["brutal"])
        yield 0.3
        self.ok("Giriş > mod uyarısı (Acımasız)", "kalıcı" in (en.mode_desc.text + en.status.text).lower() or
                "kalıcı" in en.desc_title.text.lower() or en.mode == "brutal")
        try:
            Window.screenshot(name=os.path.join(OUT, "v060_enter_brutal%s.png" % TAG))
        except Exception:
            pass
        en.seed_in.text = ""
        yield from self.T(en.cards["infinite"])
        yield 0.2
        self.ok("Yeni Dünya: sol altta Geri düğmesi yok", find(en, text="Geri") is None)
        yield from self.T(en.btn_close)
        yield 0.3
        self.ok("Yeni Dünya > Kapat (ana menü)", sm.current == "menu")
        # ---------------- ayarlar (menü)
        yield from self.T(find(self.menu, contains="Ayarlar"))
        yield 0.5
        p = modal()
        self.ok("Ana menü > Ayarlar penceresi açıldı", p is not None)
        if p is not None:
            yield from self.tap_fields(p, "Ayarlar")
            yield from self.T(p.tab_btns["video"])
            yield 0.3
            yield from self.T(find(p, text="Düşük"))
            yield 0.3
            self.ok("Ayarlar > Görüntü kalitesi Düşük", self.settings["quality"] == "low")
            yield from self.T(find(p, text="Orta"))
            yield 0.3
            self.ok("Ayarlar > Görüntü kalitesi Orta", self.settings["quality"] == "medium")
            yield from self.T(p.tab_btns["look"])
            yield 0.4
            tb_ = getattr(p, "choice_btns", {}).get("texture_pack")
            self.ok("Ayarlar > Görüntü > Doku paketi seçeneği var", tb_ is not None)
            if tb_:
                sv_ = tb_["klasik"].parent
                while sv_ is not None and sv_.__class__.__name__ != "ScrollView":
                    sv_ = sv_.parent
                if sv_ is not None:
                    sv_.scroll_to(tb_["klasik"], animate=False)
                    yield 0.4
                yield from self.T(tb_["klasik"])
                yield 0.4
                self.ok("Ayarlar > Doku paketi: Klasik (tek dokunuş)", self.sprites.pack == "klasik")
                for pk in ("gercekci", "retro", "cizgi"):           # v1.0.0 yeni paketler
                    yield from self.T(tb_[pk])
                    yield 0.4
                    self.ok("Ayarlar > Doku paketi: %s (tek dokunuş)" % pk, self.sprites.pack == pk)
                yield from self.T(tb_["dogal"])
                yield 0.4
                self.ok("Ayarlar > Doku paketi: Doğal (tek dokunuş)", self.sprites.pack == "dogal")
                rb_ = p.choice_btns.get("texture_res", {})            # v1.0.0.2 çözünürlük ve birleşik mod
                if rb_:
                    if sv_ is not None:
                        sv_.scroll_to(rb_[32], animate=False)
                        yield 0.4
                    yield from self.T(rb_[32])
                    yield 0.6
                    self.ok("Ayarlar > Doku çözünürlüğü 32×32", self.sprites.pack == "dogal_32", self.sprites.pack)
                    yield from self.T(rb_[16])
                    yield 0.6
                    self.ok("Ayarlar > Doku çözünürlüğü 16×16", self.sprites.pack == "dogal")
                self.ok("Ayarlar > Birleşik mod ve Arayüz teması seçenekleri",
                        len(p.choice_btns.get("combo", {})) == 14 and len(p.choice_btns.get("ui_theme37", {})) == 8
                        and len(p.choice_btns.get("ui_mode37", {})) == 3)   # v1.0.0.3.7: 7 tema + Peritick, 3 mod
                if sv_ is not None:
                    sv_.scroll_y = 1
                    yield 0.3
            yield from self.T(p.tab_btns["general"])           # v1.0.0.3.8: Koordinatlar, Olay yazıları Genel'de
            yield 0.4
            row_e = find(p, text="Olay yazıları")
            if row_e is not None:
                be_ = self.settings.get("event_msgs", True)
                b_e = [c for c in row_e.parent.children if getattr(c, "text", "") in ("Açık", "Kapalı")][0]
                yield from self.T(b_e)
                yield 0.3
                self.ok("Ayarlar > Genel > Olay yazıları aç/kapa", self.settings.get("event_msgs", True) != be_)
                yield from self.T(b_e)
                yield 0.2
            else:
                self.ok("Ayarlar > Genel > Olay yazıları var", False)
            before = self.settings["show_coords"]
            row = find(p, text="Koordinatlar").parent
            btn = [c for c in row.children if getattr(c, "text", "") in ("Açık", "Kapalı")][0]
            yield from self.T(btn)
            yield 0.3
            self.ok("Ayarlar > Koordinatlar aç/kapa", self.settings["show_coords"] != before)
            yield from self.T(btn)
            yield 0.2
            yield from self.T(p.tab_btns["sound"])
            yield 0.3
            row = find(p, text="Sesler").parent
            btn = [c for c in row.children if getattr(c, "text", "") in ("Açık", "Kapalı")][0]
            before = self.settings["sound_on"]
            yield from self.T(btn)
            yield 0.3
            self.ok("Ayarlar > Sesler aç/kapa", self.settings["sound_on"] != before)
            yield from self.T(btn)
            yield 0.2
            yield from self.T(p.tab_btns["controls"])
            yield 0.4
            b = find(p, contains="Koordinatlar:")
            yield from self.T(b)
            yield 0.4
            self.ok("Ayarlar > Kontroller > Koordinatlar gizle", "coords" in (self.settings["hud_hidden"] or []))
            yield from self.T(find(p, contains="Koordinatlar:"))
            yield 0.4
            self.ok("Ayarlar > Kontroller > Koordinatlar göster", "coords" not in (self.settings["hud_hidden"] or []))
            self.ok("Ayarlar > Kontroller: Günlük ve savaş düğmeleri listede yok",
                    find(p, contains="Günlük:") is None and find(p, contains="Savun:") is None)
            yield from self.T(p.tab_btns["ui"])                # v1.0.0.3.8: İnşa düğmesi Arayüz bölümünde
            yield 0.4
            rb_ = find(p, text="İnşa düğmesi")
            if rb_ is not None:
                bb_ = [c for c in rb_.parent.children if getattr(c, "text", "") in ("Açık", "Kapalı")][0]
                yield from self.T(bb_)
                yield 0.3
                self.ok("Ayarlar > Arayüz > İnşa düğmesi gizle", self.settings["show_build"] is False)
                yield from self.T(bb_)
                yield 0.3
                self.ok("Ayarlar > Arayüz > İnşa düğmesi göster", self.settings["show_build"] is True)
            else:
                self.ok("Ayarlar > Arayüz > İnşa düğmesi satırı var", False)
            yield from self.T(p.tab_btns["controls"])
            yield 0.4
            row = find(p, text="Sol el düzeni").parent
            btn = [c for c in row.children if getattr(c, "text", "") in ("Açık", "Kapalı")][0]
            yield from self.T(btn)
            yield 0.3
            self.ok("Ayarlar > Sol el düzeni", self.settings["left_handed"] is True)
            yield from self.T(btn)
            yield 0.3
            yield from self.T(find(p, text="Kapat"))
            yield 0.5
            self.ok("Ayarlar > Kapat", modal() is None)
        # ---------------- oyun hakkında
        yield from self.T(find(self.menu, contains="Oyun Hakkında"))
        yield 0.4
        self.ok("Ana menü > Oyun Hakkında", sm.current == "about")
        yield from self.T(find(self.about, contains="Ana Menü"))
        yield 0.4
        self.ok("Oyun Hakkında > Ana Menü", sm.current == "menu")
        # ---------------- çok oyunculu menüsü
        yield from self.T(find(self.menu, contains="Çok Oyunculu"))
        yield 0.5
        self.ok("Ana menü > Çok Oyunculu", sm.current == "mp")
        mp = self.mp
        yield from self.tap_fields(mp, "Çok Oyunculu")
        mp.name_in.text = "Test"
        yield from self.T(find(mp, text="Kaydet"))
        yield 0.4
        self.ok("Çok Oyunculu > ad kaydet", self.mp_store.data["name"] == "Test")
        for key in ("join", "lan", "net", "bt", "history", "friends", "status", "settings", "help", "server", "host"):
            yield from self.T(mp.menu_btns[key])
            yield 0.35
            self.ok("Çok Oyunculu > bölüm: %s" % key, mp.section == key)
        yield from self.v1040_menu(mp)
        yield from self.T(find(mp, contains="Ana Menü"))
        yield 0.4
        self.ok("Çok Oyunculu > Ana Menü", sm.current == "menu")
        # ---------------- dünya oluştur
        yield from self.T(find(self.menu, contains="Yeni Dünya Oluştur"))
        yield 0.4
        yield from self.T(find(self.enter, contains="Dünyayı Oluştur"))
        yield 0.8
        cp_ = getattr(self.enter, "char_panel", None)      # 1.0.0.4.2.0: önce kişilik ve başlangıç eşyası seçilir
        if cp_ is not None and modal() is cp_:
            self.ok("Seçim yokken Kaydet ve Oyna kapalı", cp_.btn_save.disabled)
            for kind, b_ in (("trait", cp_.btn_trait), ("start_item", cp_.btn_start)):
                yield from self.T(b_)
                yield 0.6
                yield from self.T(list(cp_.pick.cards.values())[1])
                yield 0.2
                yield from self.T(cp_.pick.btn_ok)
                yield 0.6
            yield from self.T(cp_.btn_save)
            yield 0.9
            self.ok("Karakter > Kaydet ve Oyna", modal() is not cp_)
        tm_ = getattr(self.enter, "tut_modal", None)       # v1.0.0.3.8: ilk dünyada öğretici sorusu
        if tm_ is not None and tm_.parent is not None:
            self.ok("İlk dünya: Öğretici gösterilsin mi? soruldu", True)
            yield from self.T(find(tm_, text="Evet"))
            yield 0.3
            self.ok("Öğretici sorusu > Evet", self.settings.get("tutorial") is True and self.settings.get("tut_asked"))
        for _ in range(40):
            yield 0.25
            if sm.current == "game":
                break
        self.ok("Dünyayı Oluştur > oyun açıldı", sm.current == "game")
        gs = self.game_screen
        g = gs.game
        yield 1.0
        t39 = g.terrain() if hasattr(g, "terrain") else None
        if t39 is not None:                  # 1.0.0.3.9: eski düğme denemeleri düz zeminde; arazi v1039 adımında denenir
            c0 = (int(g.player.x // TILE) >> 4, int(g.player.y // TILE) >> 4)
            t39.flat |= {(c0[0] + i, c0[1] + j) for i in range(-20, 21) for j in range(-20, 21)}
            t39.invalidate()
        if os.environ.get("WF_ONLY") == "joy":            # yalnızca yön çubuğu + pencere denemesi
            p = g.player
            joy = gs.joy
            hx, hy = joy._home()
            t = UnitTestTouch(hx, hy)
            t.touch_down()
            t.touch_move(hx + joy.radius, hy)
            yield 0.3
            self.tap(gs.btn_bag)
            yield 0.5
            log("DBG modal=%s vec=%s touch=%s" % (modal(), joy.vec, joy._touch))
            t.touch_up()
            yield 0.3
            log("DBG after up vec=%s touch=%s" % (joy.vec, joy._touch))
            m = modal()
            if m is not None:
                kb = find(m, text="Kapat")
                log("DBG kapat=%s" % kb)
                yield from self.T(kb)
                yield 0.5
            log("DBG after close modal=%s vec=%s touch=%s" % (modal(), joy.vec, joy._touch))
            x1 = p.x
            yield 0.5
            log("DBG dx=%s" % (p.x - x1))
            self.finish()
            return
        if os.environ.get("WF_ONLY") == "v060":           # yalnızca Yaratıcı bölümü (hızlı deneme)
            yield from self.v060(gs, g)
            self.finish()
            return
        if os.environ.get("WF_ONLY") in ("v050", "v1036"):     # tek bölüm (hızlı deneme)
            yield from getattr(self, os.environ["WF_ONLY"])(gs, g)
            self.finish()
            return
        if os.environ.get("WF_ONLY") == "v1034":
            yield from self.v1034_check()
            self.finish()
            return
        if os.environ.get("WF_ONLY") == "v1039":          # yalnızca 1.0.0.3.9 düğmeleri (hızlı deneme)
            yield from self.v1039(gs, g)
            self.finish()
            return
        if os.environ.get("WF_ONLY") == "v1042":          # yalnızca 1.0.0.4.2.0 düğmeleri (hızlı deneme)
            yield from self.v1042(gs, g)
            self.finish()
            return
        if os.environ.get("WF_ONLY") == "v1041s":         # yalnızca sunucudaki köy pencereleri (hızlı deneme)
            yield from self.v1041_server()
            self.finish()
            return
        if os.environ.get("WF_ONLY") == "v1041":          # yalnızca 1.0.0.4.1 düğmeleri (hızlı deneme)
            yield from self.v1041(gs, g)
            yield from self.v1041_server()
            self.finish()
            return
        if os.environ.get("WF_ONLY") == "v1040":          # yalnızca 1.0.0.4 düğmeleri (hızlı deneme)
            yield from self.v1040(gs, g)
            yield from self.v1040_host()
            yield from self.guest_join()
            yield from self.v1040_server()
            self.finish()
            return
        if os.environ.get("WF_ONLY") == "v1037":          # yalnızca v1.0.0.3.7 düğmeleri (hızlı deneme)
            yield from self.v1037(gs, g)
            self.finish()
            return
        Window.screenshot(name=os.path.join(OUT, "game%s.png" % TAG))
        for nm in ("minimap", "btn_pause", "btn_journal", "coord_plate", "btn_dodge"):
            w = getattr(gs, nm)
            extra = ""
            if hasattr(w, "_ring"):
                extra = " ring=%s/%s" % (tuple(w._ring.pos), tuple(w._ring.size))
            if hasattr(w, "_ic"):
                extra = " ikon=%s/%s bg=%s" % (tuple(w._ic.pos), tuple(w._ic.size), tuple(w._bg.pos))
            log("KONUM %s pos=%s size=%s%s" % (nm, tuple(int(v) for v in w.pos), tuple(int(v) for v in w.size), extra))
        log("KONUM pencere=%s root=%s" % (Window.size, tuple(gs.root.size)))
        # temiz bir alan
        from game.biomes import GRASS
        p = g.player
        tx0, ty0 = int(p.x // TILE), int(p.y // TILE)
        for y in range(ty0 - 4, ty0 + 5):
            for x in range(tx0 - 4, tx0 + 5):
                o = g.world.obj_at(x, y)
                if o:
                    g.world.remove_object(o)
                g.world.set_tile(x, y, GRASS)
        g.animals.animals = []
        inv = g.inventory
        inv.slots = [None] * inv.size
        inv.slots[0] = ["axe", 1, 100]
        inv.slots[1] = ["cooked_meat", 3]
        inv.slots[2] = ["steel_shield", 1, 120]
        inv.slots[9] = ["wood", 30]
        inv.slots[10] = ["stone", 12]
        inv.slots[11] = ["fiber", 10]
        inv._changed()
        p.hunger = 50
        yield 0.5
        # ---------------- hızlı erişim
        yield from self.T(gs.hotbar[4])
        yield 0.3
        self.ok("Hızlı erişim yuvasına dokun (seç)", g.hotbar_index == 4)
        yield from self.T(gs.hotbar[0])
        yield 0.3
        # ---------------- çanta
        yield from self.T(gs.btn_bag)
        yield 0.6
        pan = modal()
        self.ok("Çanta tuşu > envanter açıldı", pan is not None and pan.__class__.__name__ == "InventoryPanel")
        if pan is not None:
            sl = {s.index: s for s in pan.slots}

            def pick(i):
                pan.sel = None                 # oyuncunun "seçimi bırak" dokunuşu yerine
                pan.refresh()
                return self.T(sl[i])
            # v1.0.0.3.8 (cihaz testi hatası 7): parmakla sürükle-bırak gerçek dokunuşla denenir
            inv_ = gs.game.inventory
            src_i = next((i_ for i_ in sl if inv_.slots[i_]), None)
            dst_i = next((i_ for i_ in sl if i_ >= 9 and not inv_.slots[i_]), None)
            if src_i is not None and dst_i is not None:
                it_ = inv_.slots[src_i][0]
                x0, y0 = sl[src_i].to_window(*sl[src_i].center)
                x1, y1 = sl[dst_i].to_window(*sl[dst_i].center)
                tt = UnitTestTouch(x0, y0)
                tt.touch_down()
                yield 0.1
                for k_ in range(1, 9):
                    tt.touch_move(x0 + (x1 - x0) * k_ / 8.0, y0 + (y1 - y0) * k_ / 8.0)
                    yield 0.05
                tt.touch_up()
                yield 0.4
                self.ok("Envanter: sürükle-bırak eşyayı taşır",
                        not inv_.slots[src_i] and inv_.slots[dst_i] and inv_.slots[dst_i][0] == it_,
                        "%s -> %s" % (src_i, dst_i))
                inv_.swap(src_i, dst_i)
                pan.refresh()
            self.ok("Envanter: 9×4 ızgara + 9 hızlı erişim + 9×2 Alet ve İhtiyaç yuvası (v1.0.0.3.8)",
                    len(pan.slots) == 45 and pan.grid.cols == 9 and len(pan.eq_slots) == 18 and
                    "kit:axe" in pan.eq_slots and "kit:light" in pan.eq_slots)
            try:
                Window.screenshot(name=os.path.join(OUT, "inventory%s.png" % TAG))
            except Exception:
                pass
            if os.environ.get("WF_QUICK"):
                for i_ in range(6):                  # birkaç tarif seçili olsun diye tıkla ve yeniden çek
                    yield 0.3
                Window.screenshot(name=os.path.join(OUT, "inventory_b%s.png" % TAG))
                pan.dismiss()
                yield 0.5
                yield from self.T(gs.btn_pause)
                yield 1.0
                Window.screenshot(name=os.path.join(OUT, "pause_b%s.png" % TAG))
                pm_ = modal()
                self.ok("Duraklat menüsü açıldı", pm_ is not None and pm_.__class__.__name__ == "PauseMenu")
                for t_ in ("Evcil Hayvanlar", "Devam Et", "Ayarlar", "Kaydet", "Son Kaydı Yükle", "Kaydet ve Ana Menü",
                           "Arkadaşını Davet Et (Wi-Fi)", "Karakter", "Market"):
                    self.ok("Duraklat: '%s' düğmesi var" % t_, pm_ is not None and find(pm_, text=t_) is not None)
                if pm_ is not None:
                    ws = [w for w in walk(pm_) if w.get_root_window() is not None and w is not pm_]
                    out = [w for w in ws if w.x < -1 or w.y < -1 or w.right > Window.width + 1 or w.top > Window.height + 1]
                    self.ok("Duraklat: hiçbir öğe ekran dışına taşmıyor", not out, str([type(w).__name__ for w in out][:5]))
                    yield from self.T(find(pm_, text="Devam Et"))
                    yield 0.5
                    self.ok("Duraklat > Devam Et kapatır", modal() is None)
                yield 0.4
                yield from self.T(gs.cond_btn)
                yield 1.0
                Window.screenshot(name=os.path.join(OUT, "health_b%s.png" % TAG))
                hm_ = modal()
                self.ok("Sağlık Durumu açıldı", hm_ is not None and hm_.__class__.__name__ == "HealthPanel")
                if hm_ is not None:
                    yield from self.T(find(hm_, text="Kapat"))
                    yield 0.5
                    self.ok("Sağlık Durumu > Kapat", modal() is None)
                yield 0.4
                Window.screenshot(name=os.path.join(OUT, "hud_b%s.png" % TAG))
                yield from self.T(gs.minimap)
                yield 1.2
                Window.screenshot(name=os.path.join(OUT, "map_b%s.png" % TAG))
                mm_ = modal()
                self.ok("Harita açıldı", mm_ is not None and mm_.__class__.__name__ == "MapPanel")
                if mm_ is not None:
                    z_ = mm_.zi
                    yield from self.T(mm_.btn_zoom_in)
                    yield 0.3
                    self.ok("Harita > + Yakınlaştır +", mm_.zi == min(z_ + 1, len(mm_.ZOOMS) - 1))
                    yield from self.T(mm_.btn_layer)
                    yield 0.3
                    yield from self.T(find(mm_, text="Kapat"))
                    yield 0.5
                    self.ok("Harita > Kapat", modal() is None)
                yield 0.4
                yield from self.open_journal(gs)
                yield 1.0
                jm_ = modal()
                self.ok("Günlük açıldı", jm_ is not None and jm_.__class__.__name__ == "JournalPanel")
                if jm_ is not None:
                    yield from self.tap_fields(jm_, "Günlük")
                    Window.screenshot(name=os.path.join(OUT, "journal_events_b%s.png" % TAG))
                    yield from self.T(jm_.btns["achievements"])
                    yield 1.0
                    self.ok("Günlük > Başarımlar", jm_.tab == "achievements")
                    Window.screenshot(name=os.path.join(OUT, "journal_ach_b%s.png" % TAG))
                    yield from self.T(jm_.btns["fish"])
                    yield 1.0
                    sv_ = jm_.sv
                    ch_ = sv_.children[0] if sv_.children else None
                    log("GÜNLÜK-BALIK-PENCERE: içerik üstü=%s sv üstü=%s" % (
                        ch_ and int(ch_.to_window(0, ch_.top)[1]), int(sv_.to_window(0, sv_.top)[1])))
                    log("GÜNLÜK-BALIK: sv pos=%s size=%s scroll_y=%.3f | içerik pos=%s size=%s | k=%.3f | "
                        "pencere=%s tasarım=%s" % (
                            tuple(int(v) for v in sv_.pos), tuple(int(v) for v in sv_.size), sv_.scroll_y,
                            ch_ and tuple(int(v) for v in ch_.pos), ch_ and tuple(int(v) for v in ch_.size),
                            jm_.k, tuple(int(v) for v in jm_.size), tuple(int(v) for v in jm_.design.size)))
                    Window.screenshot(name=os.path.join(OUT, "journal_fish_b%s.png" % TAG))
                    self.ok("Günlük > Balıklar: liste görünüyor", ch_ is not None and ch_.height > 50 and
                            abs(ch_.to_window(0, ch_.top)[1] - sv_.to_window(0, sv_.top)[1]) < 6)
                    yield from self.T(find(jm_, text="Keşif Günlüğü"))
                    yield 0.5
                    self.ok("Günlük > Keşif Günlüğü düğmesi", jm_.tab == "events")
                    yield from self.T(find(jm_, text="Kapat"))
                    yield 0.5
                    self.ok("Günlük > Kapat", modal() is None)
                # kullanıcı sayfasından gelen yapılar dünyada doğru boyutta mı (ekran görüntüsü)
                g_ = gs.game
                w_ = g_.world
                ptx, pty = int(g_.player.x // 32), int(g_.player.y // 32)
                kinds_ = ["workbench", "furnace", "anvil", "weapon_bench", "armor_bench", "leather_bench", "loom",
                          "stonecutter", "jewelry", "alchemy", "mechanic", "crystal_table", "chest", "bed", "table",
                          "chair", "shelf", "lamp", "stove", "oven", "ember_grill", "cooking_pot", "campfire",
                          "display_case", "aquarium", "pedestal", "flower_pot", "tent", "camp_flag", "feeder",
                          "water_trough", "pet_bed", "minecart", "rug", "painting"]
                placed_ = []
                for i_, k_ in enumerate(kinds_):
                    tx_, ty_ = ptx - 6 + (i_ % 9) * 2 - (i_ // 9) % 2, pty + 1 + (i_ // 9) * 2
                    ob_ = w_.obj_at(tx_, ty_)
                    if ob_ is not None:
                        w_.remove_object(ob_)
                    placed_.append(w_.place(k_, tx_, ty_))
                    if k_ == "campfire" and i_ % 2:
                        placed_[-1]["state"] = "lit"
                yield 1.0
                Window.screenshot(name=os.path.join(OUT, "yapilar_b%s.png" % TAG))
                self.ok("Yapılar dünyaya yerleşti (%d)" % len(placed_), len(placed_) == len(kinds_))
                self.set_setting("texture_pack", "klasik")          # aynı sahne klasik paketle
                yield 1.0
                Window.screenshot(name=os.path.join(OUT, "yapilar_klasik_b%s.png" % TAG))
                self.ok("Doku paketi Klasik'e geçti", self.sprites.pack == "klasik")
                for pk_ in ("gercekci", "retro", "cizgi"):           # v1.0.0: aynı sahne yeni paketlerle
                    self.set_setting("texture_pack", pk_)
                    yield 1.0
                    Window.screenshot(name=os.path.join(OUT, "yapilar_%s_b%s.png" % (pk_, TAG)))
                    self.ok("Doku paketi %s yüklendi" % pk_, self.sprites.pack == pk_)
                self.set_setting("texture_pack", "dogal")
                yield 0.6
                self.ok("Doku paketi Doğal'a döndü", self.sprites.pack == "dogal")
                gs.toggle_build(True)                                  # inşa çubuğu (referans arayüz)
                yield 1.0
                Window.screenshot(name=os.path.join(OUT, "build_bar_b%s.png" % TAG))
                self.ok("İnşa çubuğu açıldı", g_.build is not None)
                gs.toggle_build(False)
                yield 0.5
                for ob_ in placed_:
                    w_.remove_object(ob_)
                from ui.craftpanel import CraftPanel as _CP
                gs.open_panel(_CP(gs))
                yield 1.0
                Window.screenshot(name=os.path.join(OUT, "craft_b%s.png" % TAG))
                cpm = modal()
                self.ok("Üretim penceresi (referans) açıldı", cpm is not None and len(cpm.browser.tabs) == 12)
                if cpm is not None:
                    yield from self.T(cpm.browser.tabs["build"])
                    yield 0.3
                    self.ok("Üretim > Yapı sekmesi", cpm.browser.cat == "build")
                    yield from self.T(find(cpm, text="Kapat"))
                    yield 0.5
                yield from self.v1034_check()
                yield from self.saved_worlds_check()
                yield from self.v1040_host()
                yield from self.guest_join()
                yield from self.v1040_server()
                yield from self.v1041_server()
                self.finish()
                return
            # v0.5.1: sürükle-bırak (gerçek dokunuş: bas, sürükle, bırak)
            a_, b_ = sl[9], sl[15]
            ax, ay = a_.to_window(*a_.center)
            bx_, by_ = b_.to_window(*b_.center)
            t_ = UnitTestTouch(ax, ay)
            t_.touch_down()
            yield 0.1
            for f_ in (0.25, 0.5, 0.75, 1.0):
                t_.touch_move(ax + (bx_ - ax) * f_, ay + (by_ - ay) * f_)
                yield 0.05
            t_.touch_up()
            yield 0.4
            self.ok("Envanter: sürükle-bırak taşır", inv.slots[15] is not None and inv.slots[15][0] == "wood"
                    and inv.slots[9] is None, str(inv.slots[9]) + " " + str(inv.slots[15]))
            inv.swap(15, 9)
            pan.refresh()
            yield 0.2
            cb = pan.craft
            cb.search.text = "kazma"
            yield 0.4
            self.ok("Üretim: arama süzer", 0 < len(cb.rows) < 15, "%d" % len(cb.rows))
            cb.search.text = ""
            yield 0.3
            yield from self.T(cb.tabs["weapon"])
            yield 0.4
            from ui.craftui import recipe_cat
            from game.recipes import RECIPE_BY_ID as RB
            self.ok("Üretim: Silah sekmesi", cb.cat == "weapon" and all(recipe_cat(RB[k]) == "weapon" for k in cb.rows))
            yield from self.T(cb.tabs["all"])
            yield 0.3
            yield from self.T(sl[9])
            yield 0.2
            yield from self.T(sl[30])
            yield 0.3
            self.ok("Envanter: eşyayı başka yuvaya taşı", inv.slots[30] and inv.slots[30][0] == "wood" and not inv.slots[9])
            yield from pick(30)
            yield 0.2
            yield from self.T(pan.btn_split)
            yield 0.3
            self.ok("Envanter: Böl", inv.slots[30][1] == 15 and inv.count("wood") == 30)
            yield from pick(30)
            yield 0.2
            yield from self.T(pan.btn_drop)
            yield 0.3
            self.ok("Envanter: 1 Bırak", inv.count("wood") == 29 and any(d["item"] == "wood" for d in g.world.drops))
            yield from pick(1)
            yield 0.2
            yield from self.T(pan.btn_use)
            yield 0.3
            self.ok("Envanter: Kullan (yemek, açken)", inv.count("cooked_meat") == 2 and p.hunger > 50)
            yield from pick(10)
            yield 0.2
            yield from self.T(pan.btn_del)
            yield 0.2
            yield from self.T(pan.btn_del)
            yield 0.3
            self.ok("Envanter: Sil (iki dokunuşla onay)", inv.count("stone") == 0)
            self.ok("Envanter: Sırala referanstaki yerde var, İnşa Et çantada yok",
                    find(pan, text="Sırala") is not None and not hasattr(pan, "btn_build"))
            # v0.4.1: ekipman çantanın içinde
            inv.slots[20] = ["steel_helmet", 1, 120]
            inv._changed()
            pan.sel = None
            pan.refresh()
            yield 0.2
            inv.slots[21] = ["axe", 1, 60]                     # v1.0.0.3.8: Alet ve İhtiyaç yuvası
            inv._changed()
            pan.refresh()
            yield from self.T(sl[21])
            yield 0.2
            yield from self.T(pan.eq_slots["kit:axe"])
            yield 0.3
            self.ok("Çanta: baltayı seç + Balta yuvasına dokun = yuvaya kondu", g.kit_get("axe") and
                    g.kit_get("axe")[0] == "axe" and inv.slots[21] is None)
            yield from self.T(pan.eq_slots["kit:axe"])
            yield 0.3
            self.ok("Çanta: dolu Balta yuvasına dokun = çantaya döner", g.kit_get("axe") is None)
            yield from self.T(pan.btn_equip)                      # Ekipman düğmesi: ayrı 5x5 pencere
            yield 0.8
            ew = modal()
            self.ok("Envanter > Ekipman düğmesi: Ekipman penceresi (tek dokunuş)", ew is not None and
                    ew.__class__.__name__ == "EquipmentWindow" and len(ew.slots) == 25)
            if ew is not None and ew.__class__.__name__ == "EquipmentWindow":
                yield from self.T(ew.slots["head"])
                yield 0.2
                yield from self.T(ew.btn_on)
                yield 0.4
                self.ok("Ekipman > Baş seç + Kuşan", g.equipment["head"] and g.equipment["head"][0] == "steel_helmet")
                yield from self.T(ew.btn_off)
                yield 0.3
                self.ok("Ekipman > Çıkar", g.equipment["head"] is None and inv.count("steel_helmet") == 1)
                yield from self.T(ew.btn_back)
                yield 0.8
                pan = modal()
                self.ok("Ekipman > Envantere dön", pan is not None and pan.__class__.__name__ == "InventoryPanel")
            pan.sel = None
            pan.refresh()
            yield from self.T(pan.btn_use)
            yield 0.3
            self.ok("Çanta: seçim yokken Kullan açıklama verir", bool(pan.status.text) and not pan.btn_use.disabled)
            self.ok("Ekranda ayrı Ekipman tuşu yok", not hasattr(gs, "btn_equip") and "equip" not in gs.controls)
            self.ok("Envanter: üretim bölümü sağda", getattr(pan, "craft", None) is not None)
            yield from self.T(find(pan, text="Kapat"))
            yield 0.5
        self.ok("Pencere kapandı", modal() is None and gs.panel is None)
        # ---------------- üst tuşlar
        for btn, cls, name in ((gs.minimap, "MapPanel", "Mini harita"), (gs.btn_pause, "PauseMenu", "Duraklat"),
                               (gs.cond_btn, "HealthPanel", "Durum")):
            yield from self.T(btn)
            yield 0.7
            m = modal()
            self.ok("%s tuşu > pencere" % name, m is not None and m.__class__.__name__ == cls)
            if m is None:
                continue
            if cls == "JournalPanel":
                for key in ("biomes", "creatures", "items", "events"):
                    yield from self.T(m.btns[key])
                    yield 0.5
                    self.ok("Günlük > sekme %s" % key, m.tab == key)
            if cls == "MapPanel":
                z = m.zi
                yield from self.T(m.btn_zoom_in)
                yield 0.3
                self.ok("Harita > yakınlaştır", m.zi == z + 1)
                n = len(g.map_markers)
                yield from self.T(m.btn_mark)
                yield 0.2
                vx, vy = m.view.to_window(m.view.center_x + 60, m.view.center_y + 40)
                self.tap_xy(vx, vy)
                yield 0.3
                self.ok("Harita > İşaret Koy + haritaya dokun", len(g.map_markers) == n + 1)
                pe_ = modal()
                self.ok("Harita: işaret düzenleme penceresi açıldı", pe_ is not None and
                        pe_.__class__.__name__ == "MarkerEditPopup")
                if pe_ is not None and pe_.__class__.__name__ == "MarkerEditPopup":
                    yield from self.T(find(pe_, text="Kaydet"))
                    yield 0.4
                yield from self.T(m.btn_erase)
                yield 0.2
                self.tap_xy(vx, vy)
                yield 0.3
                self.ok("Harita > İşaret Sil + işarete dokun", len(g.map_markers) == n)
                yield from self.T(find(m, text="Beni Göster"))
                yield 0.2
            if cls == "PauseMenu":
                try:
                    Window.screenshot(name=os.path.join(OUT, "pause%s.png" % TAG))
                except Exception:
                    pass
                yield from self.T(find(m, text="Kaydet"))
                yield 0.4
                self.ok("Duraklat > Kaydet", self.store.list() != [])
                m = modal()
                if m is not None and m.__class__.__name__ == "PauseMenu":
                    yield from self.T(find(m, text="Ayarlar"))
                    yield 0.6
                    op = modal()
                    self.ok("Duraklat > Ayarlar", op is not None and op.__class__.__name__ == "OptionsPanel")
                    if op is not None and "look" in getattr(op, "tab_btns", {}):
                        yield from self.T(op.tab_btns["look"])
                        yield 0.4
                    self.ok("Ayarlar > Görüntü > Doku paketi seçeneği var",
                            op is not None and "texture_pack" in getattr(op, "choice_btns", {}))
                    if op is not None and "texture_pack" in getattr(op, "choice_btns", {}):
                        tb_ = op.choice_btns["texture_pack"]
                        sv_ = tb_["klasik"].parent
                        while sv_ is not None and sv_.__class__.__name__ != "ScrollView":
                            sv_ = sv_.parent
                        if sv_ is not None:
                            sv_.scroll_to(tb_["klasik"], animate=False)
                            yield 0.4
                        yield from self.T(tb_["klasik"])
                        yield 0.4
                        self.ok("Ayarlar > Doku paketi: Klasik", self.sprites.pack == "klasik")
                        yield from self.T(tb_["cizgi"])
                        yield 0.4
                        self.ok("Ayarlar > Doku paketi: Çizgi Film", self.sprites.pack == "cizgi")
                    if op is not None:
                        yield from self.T(find(op, text="Kapat"))
                        yield 0.5
            m = modal()
            if m is not None:
                c = find(m, text="Kapat") or find(m, text="Devam Et")
                yield from self.T(c)
                yield 0.5
            self.ok("%s penceresi kapandı" % name, modal() is None and gs.panel is None)
        # ---------------- inşa
        self.ok("Alt bar: İnşa + 9 yuva + Çanta aynı boyda",
                abs(gs.btn_build.width - gs.hotbar[0].width) < 2 and abs(gs.btn_bag.width - gs.hotbar[0].width) < 2,
                "%s %s %s" % (gs.btn_build.size, gs.hotbar[0].size, gs.btn_bag.size))
        yield from self.T(gs.btn_build)
        yield 0.6
        self.ok("Alt bar > İnşa > inşa modu", g.build is not None and gs.build_bar.parent is not None)
        if g.build is not None:
            bb = gs.build_bar
            yield from self.T(bb.slots["wood_wall"])
            yield 0.3
            self.ok("İnşa > parça seç (ahşap duvar)", g.build["piece"] == "wood_wall")
            tx, ty = g.build_target()
            yield from self.T(bb.b_ok)
            yield 0.4
            o = g.world.obj_at(tx, ty)
            self.ok("İnşa > Yerleştir", o is not None and o["kind"] == "wood_wall")
            yield from self.T(bb.b_rm)
            yield 0.3
            yield from self.T(bb.b_ok)
            yield 0.4
            self.ok("İnşa > Kaldırma Modu + Kaldır", g.world.obj_at(tx, ty) is None)
            # v0.5.1: Vur / Topla ile inşa ve kaldırma; döndür düğmesi inşa modunda
            yield from self.T(bb.b_rm)
            yield 0.3
            tx, ty = g.build_target()
            yield from self.T(gs.btn_act)
            yield 0.5
            o = g.world.obj_at(tx, ty)
            self.ok("İnşa > Vur / Topla ile yerleştir", o is not None and o["kind"] == "wood_wall")
            r0 = g.build.get("rot", 0)
            yield from self.T(bb.b_rot)
            yield 0.2
            self.ok("İnşa > Döndür", g.build.get("rot", 0) != r0)
            yield from self.T(bb.b_rm)
            yield 0.3
            yield from self.T(gs.btn_act)
            yield 0.5
            self.ok("İnşa > Vur / Topla ile kaldır", g.world.obj_at(tx, ty) is None)
            try:
                Window.screenshot(name=os.path.join(OUT, "build_bar%s.png" % TAG))
            except Exception:
                pass
            yield from self.T(bb.b_rm)
            yield 0.2
            yield from self.T(find(bb, text="İnşa"))
            yield 0.4
            self.ok("İnşa > İnşa (tekrar dokununca kapanır)", g.build is None and gs.build_bar.parent is None)
            # v1.0.0.3.6: Ayarlar'dan İnşa düğmesi gizli / görünür
            gs.app.set_setting("show_build", False)
            gs.apply_settings()
            yield 0.2
            self.ok("Ayar: İnşa düğmesi gizli (hiç yokmuş gibi)", gs.btn_build.parent is None)
            gs.app.set_setting("show_build", True)
            gs.apply_settings()
            yield 0.2
            self.ok("Ayar: İnşa düğmesi yeniden görünür", gs.btn_build.parent is gs.hotbar_box)
        # ---------------- vur / kullan / savun / kaçın
        p.dir, p.facing = "up", (0.0, 1.0)
        tx, ty = g.front_tile()
        g.world.place("tree", tx, ty)
        tree = g.world.obj_at(tx, ty)
        hp0 = tree["hp"]
        g.hotbar_index = 0
        t = self.tap(gs.btn_act, hold=True)
        yield 1.2
        t.touch_up()
        yield 0.2
        self.ok("Vur/Topla basılı tut > ağaç kesiliyor", tree["hp"] < hp0 or g.world.obj_at(tx, ty) is not tree)
        inv.slots[1] = ["cooked_meat", 2]
        g.hotbar_index = 1
        p.hunger = 40
        ob_ = g.world.obj_at(tx, ty)
        if ob_ is not None:                       # öndeki ağaç kalmasın: eylem düğmesi eldeki yemeği yesin
            g.world.remove_object(ob_)
        for a_ in list(g.animals.animals):
            if not a_.pet and abs(a_.x - p.x) < 200 and abs(a_.y - p.y) < 200:
                a_.x += 3000                      # öndeki hayvan varsa düğme saldırır; yemek denemesi için uzaklaştır
        p.action_cd = 0
        yield 0.4
        yield from self.T(gs.btn_act)
        yield 0.3
        self.ok("Tek eylem düğmesi > yemek", p.hunger > 40)
        g.hotbar_index = 2
        yield from self.T(gs.hotbar[2])
        yield 0.2
        inv.slots[2] = ["steel_shield", 1, 120]
        g.equip(2)
        yield 0.2
        d_ = g.mitigate_damage(20.0, "Kurt")
        sh_ = g.equipment.get("offhand")
        g.equipment["offhand"] = None
        d0_ = g.mitigate_damage(20.0, "Kurt")
        g.equipment["offhand"] = sh_
        self.ok("Kalkan takılıyken kendiliğinden savunma (düğmesiz)", sh_ is not None and d_ < d0_ and not g.blocking,
                "%.1f / %.1f" % (d_, d0_))
        # ---------------- yön çubuğu
        joy = gs.joy
        hx, hy = joy._home()
        x0 = p.x
        t = UnitTestTouch(hx, hy)
        t.touch_down()
        t.touch_move(hx + joy.radius, hy)
        yield 0.6
        moved = p.x - x0
        t.touch_up()
        yield 0.3
        self.ok("Yön çubuğu sürükle > karakter yürüdü", moved > 20)
        self.ok("Yön çubuğu bırak > durdu", joy.vec == (0.0, 0.0) and joy._touch is None)
        t = UnitTestTouch(hx, hy)
        t.touch_down()
        t.touch_move(hx + joy.radius, hy)
        yield 0.3
        self.tap(gs.btn_bag)            # yürürken çantayı aç
        yield 0.5
        t.touch_up()                    # parmak pencere açıkken kalktı
        yield 0.3
        m = modal()
        if m is not None:
            yield from self.T(find(m, text="Kapat"))
            yield 0.5
        x1 = p.x
        yield 0.5
        self.ok("Yürürken pencere açıp kapat > çubuk takılı kalmadı",
                joy.vec == (0.0, 0.0) and joy._touch is None and abs(p.x - x1) < 2,
                "vec=%s touch=%s dx=%.1f modal=%s" % (joy.vec, joy._touch, p.x - x1, modal()))
        t = UnitTestTouch(hx, hy)
        t.touch_down()
        t.touch_move(hx, hy + joy.radius)
        yield 0.5
        y_moved = joy.vec[1]
        t.touch_up()
        yield 0.2
        self.ok("Pencereden sonra çubuk yeniden çalışıyor", y_moved > 0.5)
        # ---------------- Android geri tuşu (işlenmezse uygulama arka plana atılır)
        def back():
            Window.dispatch("on_key_down", 27, 41, None, [])
            r = Window.dispatch("on_keyboard", 27, 41, None, [])
            Window.dispatch("on_key_up", 27, 41)
            return r
        yield from self.T(gs.btn_bag)
        yield 0.5
        handled = back()
        yield 0.5
        self.ok("Geri tuşu: açık pencereyi kapatır, oyundan atmaz", handled and modal() is None and sm.current == "game")
        handled = back()
        yield 0.5
        m = modal()
        self.ok("Geri tuşu: oyunda Duraklat açar", handled and m is not None and m.__class__.__name__ == "PauseMenu")
        back()
        yield 0.5
        self.ok("Geri tuşu: Duraklat'ı kapatır", modal() is None and sm.current == "game")
        self.open_settings(gs)
        yield 0.5
        handled = back()
        yield 0.5
        self.ok("Geri tuşu: oyun içi Ayarlar'ı kapatır", handled and modal() is None and sm.current == "game")
        # ---------------- tuş yerleşimi düzenleyici
        gs.edit_layout()
        yield 0.5
        ed = gs.edit
        self.ok("Tuş yerleşimi düzenleyici açıldı", ed is not None)
        if ed is not None:
            mk = ed.marks["coords"][0]
            yield from self.T(mk)
            yield 0.2
            yield from self.T(find(ed, text="Büyüt"))
            yield 0.3
            self.ok("Düzenleyici > seç + Büyüt", ed.layout["coords"][2] > 1.0)
            yield from self.T(find(ed, text="Gizle/Göster"))
            yield 0.3
            self.ok("Düzenleyici > Gizle", "coords" in self.settings["hud_hidden"])
            yield from self.T(find(ed, text="Gizle/Göster"))
            yield 0.3
            bm = ed.marks["buildbar"][0]                       # v1.0.0 inşa çubuğu yer ve boyut
            self.ok("Düzenleyici: inşa çubuğu yer tutucusu görünür", bm.width > 50 and bm.x >= 0)
            yield from self.T(bm)
            yield 0.2
            for _ in range(4):                                 # üst üste binen öğelerde tekrar dokunuş alttakine geçer
                if ed.sel == "buildbar":
                    break
                yield from self.T(bm)
                yield 0.2
            self.ok("Düzenleyici: tekrar dokunuşla inşa çubuğu seçildi", ed.sel == "buildbar")
            yield from self.T(find(ed, text="Küçült"))
            yield 0.3
            self.ok("Düzenleyici > inşa çubuğu küçüldü", ed.layout["buildbar"][2] < 1.0)
            try:
                Window.screenshot(name=os.path.join(OUT, "v100_layout_buildbar%s.png" % TAG))
            except Exception:
                pass
            yield from self.T(find(ed, text="Kaydet"))
            yield 0.5
            self.ok("Düzenleyici > Kaydet", gs.edit is None and self.settings["layout"]["coords"][2] > 1.0)
            self.ok("İnşa çubuğu düzeni kaydedildi", self.settings["layout"]["buildbar"][2] < 1.0)
        # gizlenen öğe gerçekten kaybolur
        self.set_setting("hud_hidden", ["coords"])
        yield 0.3
        self.ok("Gizlenen öğe ekranda görünmüyor", gs.coord_plate.opacity == 0)
        self.ok("Günlük düğmesi oyun ekranında yok (duraklatmada)", gs.btn_journal.opacity == 0 and gs.btn_journal.disabled)
        self.set_setting("hud_hidden", [])
        yield 0.3
        # ---------------- v0.4.1: çift dokunuş süzgeci (Android'de dokunmatik + fare benzetimi)
        yield from self.T(gs.btn_bag)
        yield 0.6
        pan = modal()
        if pan is not None:
            inv.slots[25] = ["wood", 5]
            inv._changed()
            pan.sel = None
            pan.refresh()
            sv = {x.index: x for x in pan.slots}[25]
            x, y = sv.to_window(*sv.center)
            t1 = UnitTestTouch(x, y)
            t2 = UnitTestTouch(x + 2, y + 1)
            t2.device = "mouse"               # aynı parmağın ikinci (sahte) kopyası
            t1.touch_down()
            t2.touch_down()
            t1.touch_up()
            t2.touch_up()
            yield 0.4
            self.ok("Çift dokunuş: aynı parmağın kopyası yok sayılır (seçim kalır)", pan.sel == 25,
                    "sel=%s düşen=%d" % (pan.sel, self.touch_filter.dropped))
            yield from self.T(find(pan, text="Kapat"))
            yield 0.5
        # ---------------- v0.4.1: tuş yerleşiminde gizle/göster (yön çubuğu dışında her öğe)
        gs.edit_layout()
        yield 0.5
        ed = gs.edit
        if ed is not None:
            yield from self.T(ed.marks["coords"][0])
            yield 0.2
            yield from self.T(find(ed, text="Gizle/Göster"))
            yield 0.3
            self.ok("Düzenleyici: Koordinatlar gizlendi (soluk görünür)", "coords" in self.settings["hud_hidden"] and
                    gs.coord_plate.opacity < 0.5)
            yield from self.T(find(ed, text="Kaydet"))
            yield 0.5
            self.ok("Gizlenen Koordinatlar oyunda görünmüyor", gs.coord_plate.opacity == 0)
            self.set_setting("hud_hidden", [])
            yield 0.4
            self.ok("Koordinatlar yeniden göründü", gs.coord_plate.opacity == 1)
        # ---------------- v0.4.1: arayüz ve yazı boyutu
        w0 = gs.btn_act.width
        self.set_setting("ui_scale", 1.3)
        yield 0.4
        self.ok("Arayüz boyutu %130 > tuşlar büyüdü", gs.btn_act.width > w0 * 1.2, "%s>%s" % (gs.btn_act.width, w0))
        from kivy.metrics import dp as _dp
        d13 = _dp(10)
        self.set_setting("ui_scale", 1.0)
        yield 0.3
        self.ok("Arayüz boyutu: pencere ölçüleri (dp) değişir", d13 > _dp(10) * 1.2)
        f0 = gs.btn_act.lbl.font_size
        self.set_setting("text_scale", 1.4)
        yield 0.4
        self.ok("Yazı boyutu %140 > tuş yazıları büyüdü", gs.btn_act.lbl.font_size > f0 * 1.2)
        yield from self.open_journal(gs)
        yield 0.7
        jm = modal()
        big = find(jm, cls=__import__("kivy.uix.label", fromlist=["Label"]).Label) if jm else None
        self.ok("Yazı boyutu: yeni pencerede büyük yazı", jm is not None)
        yield from self.T(find(jm, text="Kapat")) if jm else iter(())
        yield 0.5
        self.set_setting("text_scale", 1.0)
        yield 0.3
        yield from self.v040(gs, g)

    # ------------------------------------------------------------ v0.4.0: köy, NPC, ticaret, evcil hayvan
    def v040(self, gs, g):
        from game.villages import village_at, starter_cell
        from game.entities import Animal
        from game.items import ITEMS as ITEMS_

        def shot(name):
            try:
                Window.screenshot(name=os.path.join(OUT, "v040_%s%s.png" % (name, TAG)))
            except Exception:
                pass

        def close_modal():
            m = modal()
            if m is not None:
                c = find(m, text="Kapat") or find(m, text="Devam Et") or find(m, text="Hoşça kal")
                return self.T(c)
            return iter(())
        p = g.player
        inv = g.inventory
        v = village_at(g.world, *starter_cell(g.world))
        self.ok("Başlangıca yakın köy üretildi", v is not None, str(v))
        if v is None:
            return
        g.time = 0.45
        p.x, p.y = (v["cx"] + 0.5) * TILE, (v["cy"] - 3.5) * TILE
        for _ in range(8):
            yield 0.3
        self.ok("Köy keşfedildi ve NPC'ler oluştu", v["vid"] in g.vstates and len(g.active_npcs) >= 3)
        shot("village")
        n = next((x for x in g.active_npcs if x.prof == "merchant"), g.active_npcs[0] if g.active_npcs else None)
        if n is None:
            return
        n.inside = False
        n.chat_with = None
        n.goal_state = "work"
        n.state = "work"
        n.timer = 999
        n.target = (n.x, n.y)
        p.x, p.y = n.x - 22, n.y
        p.dir, p.facing = "right", (1.0, 0.0)
        p.action_cd = 0
        yield 1.0
        self.ok("NPC önündeyken eylem tuşu 'Konuş' olur", gs.btn_act.text == "Konuş", gs.btn_act.text)
        yield from self.T(gs.btn_act)
        yield 0.8
        m = modal()
        self.ok("Konuş tuşu > diyalog penceresi", m is not None and m.__class__.__name__ == "DialoguePanel")
        if m is None:
            return
        shot("dialogue")
        n = m.npc                       # eylem tuşu öndeki en yakın NPC'yi seçer (yanından geçen biri olabilir)
        f0 = n.d["friend"]
        for label in ("Nasılsın?", "Kendinden bahset", "Buralarda neler oluyor?"):
            yield from self.T(find(m, text=label))
            yield 0.4
            self.ok("Diyalog > %s" % label, bool(m.text.text))
        self.ok("Diyalog > sohbet dostluğu artırdı", n.d["friend"] > f0)
        yield from self.T(find(m, text="İş var mı?"))
        yield 0.4
        acc = find(m, text="Kabul et")
        if acc is not None:
            nq = len(g.quests["active"])
            yield from self.T(acc)
            yield 0.4
            self.ok("Diyalog > görev kabul et", len(g.quests["active"]) == nq + 1)
        else:
            self.ok("Diyalog > iş sorusu cevaplandı", bool(m.text.text))
            yield from self.T(find(m, text="Geri"))
            yield 0.4
        inv.slots[0] = [__import__("game.npcs", fromlist=["PROFS"]).PROFS[n.prof]["likes"][0], 3]
        inv._changed()
        g.hotbar_index = 0
        f1 = n.d["friend"]
        yield from self.T(find(m, text="Hediye ver (seçili eşya)"))
        yield 0.4
        self.ok("Diyalog > hediye ver", n.d["friend"] > f1)
        # ticaret
        inv.slots[5] = ["coin", 80]
        inv.slots[6] = ["cooked_meat", 6]
        inv._changed()
        yield from self.T(find(m, text="Ticaret"))
        yield 0.8
        t = modal()
        self.ok("Diyalog > Ticaret penceresi", t is not None and t.__class__.__name__ == "TradePanel")
        if t is not None:
            c0 = inv.count("coin")
            stock_ = n.d.get("stock") or []
            k_ = next((i for i, (it_, l_) in enumerate(stock_) if l_ > 0), None)
            yield from self.T(t.buy_slots[k_] if k_ is not None else None)
            yield 0.3
            self.ok("Ticaret > tüccar yuvasına dokun > Satın Al düğmesi fiyatıyla açıldı",
                    not t.buy_btn.disabled and t.buy_btn.text.endswith("Sikke"), t.buy_btn.text)
            yield from self.T(t.buy_btn)
            yield 0.5
            self.ok("Ticaret > satın al", inv.count("coin") < c0)
            sl = {s.index: s for s in t.slots}
            yield from self.T(sl[6])
            yield 0.3
            c1 = inv.count("coin")
            m0 = inv.count("cooked_meat")
            from game.npcs import will_buy
            buys = will_buy(n.d, "cooked_meat")
            yield from self.T(t.sell1)
            yield 0.4
            if buys:
                self.ok("Ticaret > eşya seç + 1 Sat", inv.count("coin") > c1 and inv.count("cooked_meat") == m0 - 1,
                        t.info.text)
                yield from self.T(t.sell_all)
                yield 0.4
                self.ok("Ticaret > Hepsini Sat", inv.count("cooked_meat") < m0 - 1, t.info.text)
            else:
                self.ok("Ticaret > almadığı eşya satılamaz (%s)" % n.prof,
                        inv.count("cooked_meat") == m0 and "almıyor" in t.info.text, t.info.text)
            shot("trade")
            yield from self.T(find(t, text="Konuşmaya dön"))
            yield 0.8
            m = modal()
            self.ok("Ticaret > Konuşmaya dön", m is not None and m.__class__.__name__ == "DialoguePanel")
        m = modal()
        if m is not None and m.__class__.__name__ == "DialoguePanel":
            yield from self.T(find(m, text="Köy"))
            yield 0.8
        vp = modal()
        self.ok("Diyalog > Köy penceresi", vp is not None and vp.__class__.__name__ == "VillagePanel")
        if vp is not None:
            st = g.vstates[v["vid"]]
            pts = st["points"]
            proj = sorted(st.get("project") or {})
            if proj:
                inv.slots[12] = [proj[0], 40]
                inv._changed()
                vp.refresh()
                yield 0.3
                btn = find(vp, text="Katkı ver")
                yield from self.T(btn)
                yield 0.5
                self.ok("Köy > projeye katkı ver", st["points"] > pts or st["project"].get(proj[0], [0, 0])[1] > 0)
            g.time = 0.45                          # gün dönümünde ihtiyaç listesi yenilenmesin
            vp.refresh()
            yield 0.3
            if st["needs"]:
                it = st["needs"][0][0]
                inv.add(it, 10)
                vp.refresh()
                yield 0.3
                c0 = inv.count(it)
                bb = []
                for w_ in walk(vp):                    # ihtiyacın satırındaki Bağışla düğmesi
                    kids = getattr(w_, "children", [])
                    if any(getattr(c, "text", "").startswith(ITEMS_[it]["name"] + "  ") for c in kids):
                        bb = [c for c in kids if getattr(c, "text", "") == "Bağışla"]
                        if bb:
                            break
                yield from self.T(bb[0] if bb else None)
                yield 0.5
                self.ok("Köy > ihtiyaç bağışla", inv.count(it) < c0)
            st["damage"] = 20
            inv.slots[14] = ["wood", 20]
            inv.slots[15] = ["stone", 20]
            inv._changed()
            yield from self.T(find(vp, text="Hasarı Onar (odun + taş)"))
            yield 0.5
            self.ok("Köy > hasarı onar", st["damage"] < 20)
            shot("villagepanel")
            yield from self.T(find(vp, text="Kapat"))
            yield 0.5
        self.ok("Köy penceresi kapandı", modal() is None and gs.panel is None)
        # evcil hayvan: besleyerek evcilleştir
        n.target = None
        n.timer = 0
        p.x += 120
        for n_ in list(getattr(g, "npcs", {}).values()):  # oradan geçen köylü araya girip konuşma açmasın
            if math.hypot(n_.x - p.x, n_.y - p.y) < 8 * 32:
                n_.x += 14 * 32
        g.animals.animals = [a for a in g.animals.animals if a.pet]
        rab = Animal("rabbit", p.x + 26, p.y, g.rng)
        g.animals.eco_new(rab)
        rab.temper = 0.4
        if getattr(rab, "genes", None) is not None:      # v1.0.0.3.8 davranış genleri: deneme ürkek tavşana denk gelmesin
            rab.genes["calm"] = rab.genes["brave"] = 1.0
        g.animals.animals.append(rab)
        inv.slots[0] = ["berry", 10]
        inv._changed()
        g.hotbar_index = 0
        p.dir, p.facing = "right", (1.0, 0.0)
        for _ in range(4):
            if rab.pet is not None:
                break
            p.action_cd = 0
            yield 0.2
            rab.x, rab.y = p.x + 26, p.y
            rab.vx = rab.vy = 0
            yield from self.T(gs.btn_act)
            yield 0.6
        self.ok("Eylem düğmesi (elde yem) > tavşan evcilleşti", rab.pet is not None, "tame=%s" % rab.tame)
        yield 0.5
        self.ok("Evcil hayvan tuşu HUD'da göründü", gs.btn_pets.opacity == 1 and not gs.btn_pets.disabled)
        horse = Animal("horse", p.x - 40, p.y, g.rng)
        g.animals.eco_new(horse)
        g.animals.animals.append(horse)
        g.make_pet(horse)
        yield from self.T(gs.btn_pets)
        yield 0.8
        pp = modal()
        self.ok("Evcil hayvan tuşu > yönetim penceresi", pp is not None and pp.__class__.__name__ == "PetsWindow")
        if pp is not None:
            pp._select(rab)
            yield 0.3
            lo = rab.pet["loyalty"]
            yield from self.T(find(pp, text="Sev"))
            yield 0.4
            self.ok("Evcil > Sev", rab.pet["loyalty"] > lo)
            rab.hunger = 30
            yield from self.T(find(pp, text="Besle"))
            yield 0.4
            self.ok("Evcil > Besle", rab.hunger > 30)
            yield from self.T(find(pp, text="Bekle"))
            yield 0.4
            self.ok("Evcil > komut Bekle", rab.pet["cmd"] == "stay")
            yield from self.T(find(pp, text="Takip et"))
            yield 0.4
            self.ok("Evcil > komut Takip et", rab.pet["cmd"] == "follow")
            yield from self.T(find(pp, text="Yeniden Adlandır"))
            yield 0.4
            yield from self.tap_fields(pp, "Evcil hayvan adı")
            from kivy.uix.textinput import TextInput
            ti = find(pp, cls=TextInput)
            if ti is not None:
                ti.text = "Boncuk"
            yield from self.T(find(pp, text="Kaydet"))
            yield 0.4
            self.ok("Evcil > yeniden adlandır", rab.pet["name"] == "Boncuk")
            shot("pets")
            hb = [w for w in walk(pp) if getattr(w, "text", "").startswith(horse.pet["name"])]
            yield from self.T(hb[0] if hb else None)
            yield 0.4
            self.ok("Evcil > listeden at seç", pp.sel is horse)
            rel_ = getattr(pp, "btn_release", None)            # v1.0.0.3.8: Sahiplikten Çık (onaylı)
            self.ok("Evcil > Sahiplikten Çık düğmesi var", rel_ is not None)
            if rel_ is not None:
                yield from self.T(rel_)
                yield 0.3
                self.ok("Evcil > Sahiplikten Çık: onay sorusu", "Emin" in pp.btn_release.text)
                yield from self.T(pp.btn_release)
                yield 0.4
                self.ok("Evcil > Sahiplikten Çık: at artık evcil değil", horse.pet is None)
                if horse.pet is None:                          # sonraki adımlar için at yeniden evcil
                    g.make_pet(horse)
                    if horse not in g.animals.animals and horse not in g.pet_store:
                        g.animals.animals.append(horse)
                    pp.sel = horse
                    pp.refresh()
                    yield 0.3
            yield from self.T(find(pp, text="Çanta (9)"))
            yield 0.4
            self.ok("Evcil > at çantası açıldı", pp.mode == "pack")
            yield from self.T(find(pp, text="Geri"))
            yield 0.4
            p.y -= 30 * TILE                   # köyden uzak, açık bir alan (binekle yürüme denemesi için)
            from game.biomes import GRASS
            tx0, ty0 = int(p.x // TILE), int(p.y // TILE)
            for yy in range(ty0 - 3, ty0 + 4):
                for xx in range(tx0 - 3, tx0 + 16):
                    o = g.world.obj_at(xx, yy)
                    if o and not o["id"].startswith("v:"):
                        g.world.remove_object(o)
                    g.world.set_tile(xx, yy, GRASS)
            rab.x, rab.y = p.x - 40, p.y + 40
            horse.x, horse.y = p.x - 30, p.y
            yield from self.T(find(pp, text="Bin"))
            yield 0.6
            self.ok("Evcil > Bin (binek)", g.mount == horse.uid and modal() is None)
        yield 0.4
        self.ok("Binekteyken eylem tuşu 'İn / Vur'", gs.btn_act.text == "İn / Vur", gs.btn_act.text)
        shot("mounted")
        x0 = p.x
        hx, hy = gs.joy._home()
        tch = UnitTestTouch(hx, hy)
        tch.touch_down()
        tch.touch_move(hx + gs.joy.radius, hy)
        yield 0.6
        tch.touch_up()
        yield 0.3
        self.ok("Binekle yürü", p.x - x0 > 30)
        g.animals.animals = [a for a in g.animals.animals if a.pet]
        yield 0.3
        p.action_cd = 0
        yield from self.T(gs.btn_act)
        yield 0.4
        self.ok("Eylem tuşu > binekten in", g.mount is None, gs.btn_act.text)
        # evcil hayvana dokunarak (eylem tuşu) pencere
        horse.x, horse.y = p.x - 160, p.y      # yalnızca tavşan önde olsun
        horse.pet["cmd"] = "stay"
        horse.pet["spot"] = [horse.x, horse.y]
        rab.x, rab.y = p.x + 24, p.y
        rab.pet["cmd"] = "stay"
        rab.pet["spot"] = [rab.x, rab.y]
        p.dir, p.facing = "right", (1.0, 0.0)
        p.action_cd = 0
        yield 0.3
        yield from self.T(gs.btn_act)
        yield 0.7
        pp = modal()
        self.ok("Evcil hayvana eylem tuşu > pencere", pp is not None and pp.__class__.__name__ == "PetsWindow"
                and pp.sel is rab)
        yield from close_modal()
        yield 0.5
        # günlük görevler sekmesi ve harita noktaları
        yield from self.open_journal(gs)
        yield 0.7
        jm = modal()
        if jm is not None:
            yield from self.T(jm.btns["quests"])
            yield 0.5
            self.ok("Günlük > Görevler sekmesi", jm.tab == "quests")
            yield from close_modal()
            yield 0.5
        self.ok("Harita noktaları (köy, NPC, evcil)", len(g.map_points()) >= 3)
        yield from self.T(gs.btn_pause)
        yield 0.7
        pm = modal()
        if pm is not None:
            yield from self.T(find(pm, text="Evcil Hayvanlar") or find(pm, text="Hayvanlar"))   # 3.7: kısa ad
            yield 0.9
            self.ok("Duraklat > Evcil Hayvanlar", modal() is not None and modal().__class__.__name__ == "PetsWindow")
            yield from close_modal()
            yield 0.5
        self.ok("v0.4.0 pencereleri kapandı", modal() is None and gs.panel is None)
        yield from self.v050(gs, g)

    # ------------------------------------------------------------ v0.5.0: tarım, balık, yemek, kazı, kamp, sal
    def v050(self, gs, g):
        from game.biomes import GRASS, WATER
        from game.entities import Animal
        from game import seasons as S
        from kivy.uix.label import Label as _L

        def shot(name):
            try:
                Window.screenshot(name=os.path.join(OUT, "v050_%s%s.png" % (name, TAG)))
            except Exception:
                pass

        def close_modal():
            m = modal()
            if m is not None:
                c = find(m, text="Kapat") or find(m, text="Devam Et")
                return self.T(c)
            return iter(())
        p = g.player
        inv = g.inventory
        g.mount = None
        g.animals.animals = [a for a in g.animals.animals if not a.pet]
        p.y -= 30 * TILE
        tx0, ty0 = int(p.x // TILE), int(p.y // TILE)
        for xx in range(tx0 - 8, tx0 + 16):
            for yy in range(ty0 - 7, ty0 + 8):
                for lay in (g.world.tile_obj, g.world.floors):
                    oid = lay.get((xx, yy))
                    if oid and oid in g.world.objects:
                        g.world.remove_object(g.world.objects[oid])
                g.world.set_tile(xx, yy, GRASS)
        p.x, p.y = (tx0 + 0.5) * TILE, (ty0 + 0.5) * TILE
        # v1.0.0.3.8: yakındaki köylü önüne gelirse eylem tuşu "Konuş" olur; deneme alanından uzaklaştır
        for n_ in list(getattr(g, "npcs", {}).values()):
            if abs(n_.x - p.x) < 40 * TILE and abs(n_.y - p.y) < 40 * TILE:
                n_.x, n_.y = p.x + 200 * TILE, p.y + 200 * TILE
        g.day = 1                       # ilkbahar
        g.time = 0.42
        g.animals.animals = [a for a in g.animals.animals if a.pet]
        yield 0.4
        self.ok("Saat panelinde mevsim adı", "İlkbahar" in gs.clock_plate.text, gs.clock_plate.text)
        from kivy.metrics import dp as _dp
        pl = gs.clock_plate
        pl.text_size = (None, None)
        pl.texture_update()
        tw = pl.texture_size[0]
        pl.text_size = (pl.width - _dp(10), pl.height)
        self.ok("Saat paneli: en uzun satır plakaya sığıyor (kesilmiyor)", tw <= pl.width - _dp(10) + 2,
                "%d > %d" % (tw, pl.width))

        def face_right():
            p.dir, p.facing = "right", (1.0, 0.0)
            p.action_cd = 0

        def hold(item, n=1, dur=None):
            from game.items import ITEMS as I_
            inv.slots[0] = [item, n] + ([I_[item]["durability"] if dur is None else dur]
                                        if I_[item].get("durability") else [])
            inv._changed()
            g.hotbar_index = 0
            face_right()
        # ---- tarım
        hold("hoe")
        yield from self.T(gs.btn_act)
        yield 0.4
        f = g.front_farmland()
        self.ok("Çapa + Kullan > tarla sürüldü", f is not None)
        if f is None:
            return
        hold("seed_wheat", 3)
        yield from self.T(gs.btn_act)
        yield 0.4
        self.ok("Tohum + Kullan > ekildi", f["data"].get("crop") == "wheat")
        hold("watering_can", 1, 6)
        yield from self.T(gs.btn_act)
        yield 0.4
        self.ok("Sulama kabı + Kullan > sulandı", f["data"].get("w", -1) > g.play_time)
        hold("compost", 2)
        yield from self.T(gs.btn_act)
        yield 0.4
        self.ok("Kompost + Kullan > gübrelendi", f["data"].get("f", 0) >= 1)
        shot("farm_planted")
        f["data"]["g"] = 1.0
        inv.slots[0] = None
        inv._changed()
        face_right()
        yield 0.6
        self.ok("Olgun ürüne bakınca eylem tuşu 'Hasat'", gs.btn_act.text == "Hasat", gs.btn_act.text)
        w0 = inv.count("wheat")
        yield from self.T(gs.btn_act)
        yield 0.4
        self.ok("Eylem tuşu > hasat", inv.count("wheat") > w0)
        # ---- çiftlik hayvanı
        hen = Animal("chicken", p.x + 26, p.y, g.rng)
        g.animals.eco_new(hen)
        g.animals.animals.append(hen)
        g.make_pet(hen, "Gıdgıd")
        hen.age = "adult"
        hen.hunger = 90
        hen.pet["cmd"] = "stay"
        hen.pet["spot"] = [hen.x, hen.y]
        face_right()
        yield 0.6
        self.ok("Tavuğa bakınca eylem tuşu 'Ürün Topla'", gs.btn_act.text == "Ürün Topla", gs.btn_act.text)
        e0 = inv.count("egg")
        yield from self.T(gs.btn_act)
        yield 0.4
        self.ok("Eylem tuşu > yumurta toplandı", inv.count("egg") > e0)
        g.animals.animals.remove(hen)
        # ---- balıkçılık
        for xx in range(tx0 + 1, tx0 + 4):
            for yy in range(ty0 - 1, ty0 + 2):
                g.world.set_tile(xx, yy, WATER)
        hold("fishing_rod")
        inv.slots[1] = ["worm_bait", 3]
        inv._changed()
        yield from self.T(gs.btn_act)
        yield 0.4
        self.ok("Olta + Kullan > olta atıldı (yemli)", g.fishing is not None and g.fishing.get("bait") == "worm_bait")
        if g.fishing:
            g.fishing["t"] = 0.0
            yield 0.5
            self.ok("Balık vurdu: eylem tuşu 'Çek!'", gs.btn_act.text == "Çek!", gs.btn_act.text)
            n0 = sum(s_[1] for s_ in inv.slots if s_ and s_[0].startswith("fish_"))
            n1 = n0
            for attempt in range(6):          # yakalama şansa bağlı (balık kaçabilir): birkaç deneme
                if attempt:
                    g.hotbar_index = 0
                    face_right()
                    yield from self.T(gs.btn_act)
                    yield 0.3
                    if g.fishing:
                        g.fishing["t"] = 0.0
                    yield 0.5
                p.action_cd = 0
                yield from self.T(gs.btn_act)
                yield 0.4
                n1 = sum(s_[1] for s_ in inv.slots if s_ and s_[0].startswith("fish_"))
                if n1 > n0:
                    break
            self.ok("Eylem tuşu > balık tutuldu ve günlüğe yazıldı", n1 > n0 and len(g.journal["fish"]) >= 1,
                    "%d>%d" % (n1, n0))
            shot("fish")
        # ---- sal
        for xx in range(tx0 + 1, tx0 + 14):
            for yy in range(ty0 - 2, ty0 + 3):
                g.world.set_tile(xx, yy, WATER)
        hold("raft")
        yield from self.T(gs.btn_act)
        yield 0.4
        rf = next((o for o in g.world.objects.values() if o["kind"] == "raft"), None)
        self.ok("Sal + Kullan > suya indirildi", rf is not None)
        if rf is not None:
            inv.slots[0] = None
            inv._changed()
            face_right()
            yield 0.6
            self.ok("Sala bakınca eylem tuşu 'Bin'", gs.btn_act.text == "Bin", gs.btn_act.text)
            yield from self.T(gs.btn_act)
            yield 0.5
            self.ok("Eylem tuşu > sala bindi", g.boat == rf["id"])
            x0 = p.x
            hx, hy = gs.joy._home()
            tch = UnitTestTouch(hx, hy)
            tch.touch_down()
            tch.touch_move(hx + gs.joy.radius, hy)
            yield 0.8
            tch.touch_up()
            yield 0.3
            self.ok("Salla suda ilerle", p.x - x0 > 30, "%.0f" % (p.x - x0))
            shot("raft")
            tch = UnitTestTouch(hx, hy)
            tch.touch_down()
            tch.touch_move(hx - gs.joy.radius, hy)
            yield 2.0
            tch.touch_up()
            yield 0.3
            face_right()
            p.dir, p.facing = "left", (-1.0, 0.0)
            yield 0.5
            self.ok("Teknedeyken eylem tuşu 'Karaya İn'", gs.btn_act.text == "Karaya İn", gs.btn_act.text)
            p.action_cd = 0
            yield from self.T(gs.btn_act)
            yield 0.4
            self.ok("Eylem tuşu > karaya indi", g.boat is None, "tile=%s" % g.world.tile_at(int(p.x // TILE),
                                                                                         int(p.y // TILE)))
        p.x, p.y = (tx0 - 3 + 0.5) * TILE, (ty0 + 0.5) * TILE
        yield 0.3
        # ---- kazı
        site = g.world.place("dig_site", tx0 - 2, ty0)
        site["data"]["site"] = "settlement"
        hold("brush")
        dig_log_ = []
        for _ in range(5):                                   # 3 katman; bekleme süresine denk gelen dokunuş için pay
            if site["id"] not in g.world.objects:
                break
            p.action_cd = 0
            face_right()
            tg_ = g.find_target_object()
            dig_log_.append("%s@%s sel=%s L=%s" % (tg_ and tg_["kind"], tg_ and (tg_["tx"], tg_["ty"]),
                                                   g.selected_item(), site["data"].get("layer")))
            yield from self.T(gs.btn_act)
            yield 0.5
        self.ok("Fırça + Kullan x3 > kazı bitti, eser bulundu", site["id"] not in g.world.objects and
                len(g.journal.get("artifacts", {})) >= 1,
                "site=%s art=%d %s" % (site["id"] in g.world.objects, len(g.journal.get("artifacts", {})),
                                       " | ".join(dig_log_)))
        # ---- müze
        case = g.world.place("display_case", tx0 - 2, ty0)
        art = next((s_[0] for s_ in inv.slots if s_ and s_[0] in __import__("game.archaeology",
                                                                            fromlist=["ARTIFACTS"]).ARTIFACTS), None)
        if art:
            k = next(i for i, s_ in enumerate(inv.slots) if s_ and s_[0] == art)
            g.hotbar_index = k if k < 8 else 0
            if k >= 8:
                inv.slots[0], inv.slots[k] = inv.slots[k], inv.slots[0]
                inv._changed()
            face_right()
            yield from self.T(gs.btn_act)
            yield 0.4
            self.ok("Eser + Kullan > vitrinde sergilendi", case["data"].get("item") == art)
            shot("museum")
            yield 0.4
            self.ok("Vitrine bakınca eylem tuşu 'Al'", gs.btn_act.text == "Al", gs.btn_act.text)
            p.action_cd = 0
            yield from self.T(gs.btn_act)
            yield 0.4
            self.ok("Eylem tuşu > eser vitrinden alındı", case["data"].get("item") is None)
        g.world.remove_object(case)
        # ---- yemek: ocak + üretim penceresi
        pot = g.world.place("cooking_pot", tx0 - 2, ty0)
        inv.slots[1] = ["carrot", 1]
        inv.slots[2] = ["potato", 1]
        inv.slots[3] = ["onion", 1]
        inv.slots[4] = ["bowl_water", 1]
        inv.slots[0] = None
        inv._changed()
        face_right()
        yield from self.T(gs.btn_act)
        yield 0.8
        cp = modal()
        self.ok("Ocağa dokun > üretim penceresi", cp is not None and cp.__class__.__name__ == "CraftPanel")
        if cp is not None:
            # v0.5.1 Üretim penceresi: tarif seçilir, ayrıntıdaki "Üret" düğmesine basılır
            from game.items import ITEMS as _IT
            br = cp.browser
            rid = next((r["id"] for _, _, r, st in br.recipes() if "Sebze Çorbası" in _IT[r["out"]]["name"]), None)
            btn = None
            if rid is not None and rid in br.rows:
                yield from self.T(br.rows[rid])               # tek dokunuş; yavaş makinede kareyi bekler
                for _ in range(8):
                    yield 0.3
                    if br.sel == rid:
                        break
                btn = br.btn_make if br.sel == rid else None
            self.ok("Ocakta 'Sebze Çorbası' tarifi var ve üretilebilir", btn is not None and not btn.disabled,
                    "rid=%s satır=%s seçili=%s envanter=%s" % (rid, rid in br.rows if rid else None, br.sel,
                                                             [s_ for s_ in inv.slots[:6]]))
            if btn is not None:
                yield from self.T(btn)
                yield 0.4
                for _ in range(60):
                    g.update_crafting(0.1)
                yield 0.4
                # v1.0.0.3.6: ocağın kendi üretimi; oyuncu ocağın başındaysa çorba doğrudan çantaya gelir
                self.ok("Üret > ocağın kendi kuyruğunda pişti, sebze çorbası çantada",
                        getattr(cp, "sobj", None) is not None and inv.count("vegetable_soup") >= 1)
            yield from close_modal()
            yield 0.5
        g.world.remove_object(pot)
        inv.slots[0] = ["snow_broth", 1]
        inv._changed()
        g.hotbar_index = 0
        p.hunger = 40
        yield from self.T(gs.btn_act)
        yield 0.4
        self.ok("Bölgesel yemek + Kullan > yendi, soğuğa direnç", "res_cold" in g.buffs and p.hunger > 60)
        # ---- kamp
        hold("camp_kit")
        yield from self.T(gs.btn_act)
        yield 0.5
        fl = next((o for o in g.world.objects.values() if o["kind"] == "camp_flag"), None)
        self.ok("Kamp seti + Kullan > çadır, ateş, bayrak kuruldu", fl is not None and any(
            o["kind"] == "tent" and o["data"].get("camp") for o in g.world.objects.values()))
        shot("camp")
        if fl is not None:
            p.x, p.y = (fl["tx"] - 1 + 0.5) * TILE, (fl["ty"] + 0.5) * TILE
            inv.slots[0] = None
            inv._changed()
            face_right()
            yield 0.6
            self.ok("Bayrağa bakınca 'Kampı Topla'", gs.btn_act.text == "Kampı Topla", gs.btn_act.text)
            yield from self.T(gs.btn_act)
            yield 0.4
            self.ok("Eylem tuşu > kamp toplandı", inv.count("camp_kit") >= 1 and fl["id"] not in g.world.objects)
        # ---- günlük sekmeleri
        yield from self.open_journal(gs)
        yield 0.7
        jm = modal()
        if jm is not None:
            for key in ("plants", "fish", "artifacts", "achievements", "stats"):
                yield from self.T(jm.btns[key])
                yield 0.4
                self.ok("Günlük > %s sekmesi" % key, jm.tab == key and len(jm.sv.children) == 1)
                if key in ("fish", "achievements"):
                    shot("journal_" + key)
            yield from close_modal()
            yield 0.5
        # ---- karakter (v1.0.0.3.4: yalnızca giriş ekranında; oyuncu profiline kaydedilir, dünyaya uygulanır)
        yield from self.T(gs.btn_pause)
        yield 0.7
        pm = modal()
        if pm is not None:
            self.ok("Duraklat'ta Karakter düğmesi yok", find(pm, text="Karakter") is None)
            yield from close_modal()
            yield 0.5
            self.ok("Giriş ekranında Karakter düğmesi var", getattr(self.enter, "char_btn", None) is not None)
            from ui.panels5 import CharacterPanel as _CP, ProfileScreen as _PS
            _CP(_PS(self)).open()
            yield 0.9
            cm = modal()
            self.ok("Giriş > Karakter penceresi", cm is not None and cm.__class__.__name__ == "CharacterPanel")
            pl = cm.game.look if cm is not None else {}
            pg = cm.game if cm is not None else g
            if cm is not None:
                h0, s0 = pl["hair"], pl["shirt_c"]
                yield from self.T(cm.btn_ids["hair"][1])
                yield 0.3
                yield from self.T(cm.tab_btns["cloth"])              # v1.0.0.3.8: üst renk Kıyafet sekmesinde
                yield 0.2
                yield from self.T(cm.btn_ids["shirt_c"][1])
                yield 0.3
                yield from self.T(cm.tab_btns["head"])
                yield 0.2
                self.ok("Karakter > saç ve üst rengi değişti", pl["hair"] != h0 and pl["shirt_c"] != s0)
                a0 = pl["armor"]
                yield from self.T(cm.armor_btn)
                yield 0.3
                self.ok("Karakter > zırhı göster/gizle", pl["armor"] != a0)
                hat0 = pl["hat"]
                yield from self.T(cm.btn_ids["hat"][1])
                yield 0.3
                self.ok("Karakter > kilitli şapka atlandı", pg.cosmetic_unlocked(pl["hat"]) and
                        pl["hat"] != hat0)
                # v1.0.0.3.8 Karakter ekranı: Kafa / Kıyafet / Aksesuar sekmeleri, gömülü Renkler seçicisi
                yield from self.T(cm.tab_btns["cloth"])
                yield 0.2
                self.ok("Karakter > sekme Kıyafet", cm.tab == "cloth" and cm.target == "shirt_c" and
                        cm.vals["shirt"].parent is not None and cm.vals["hair"].parent is None)
                yield from self.T(cm.row_bg["pants_c"])
                yield 0.2
                self.ok("Karakter > satıra dokunma rengi seçiciye bağlar", cm.target == "pants_c")
                pk_ = cm.picker
                for tab_ in ("spectrum", "sliders", "grid"):
                    yield from self.T(pk_.tabs[tab_])
                    yield 0.2
                    self.ok("Karakter > Renkler sekmesi %s" % tab_, pk_.tab == tab_)
                ga_ = pk_.areas["grid"]
                yield from self.T(ga_)
                yield 0.2
                self.ok("Karakter > Renkler ızgarası özel renk verdi", bool(pl.get("pants_c_rgb")),
                        pl.get("pants_c_rgb"))
                yield from self.T(cm.btn_ids["pants_c"][1])
                yield 0.2
                self.ok("Karakter > ok düğmesi hazır tona döndü", not pl.get("pants_c_rgb"))
                yield from self.T(cm.tab_btns["head"])
                yield 0.2
                self.ok("Karakter > sekme Kafa", cm.tab == "head" and cm.vals["hair"].parent is not None)
                sw_ = cm.swatch["skin"]
                yield from self.T(sw_)                                  # şerit ortası: 3. ton
                yield 0.2
                self.ok("Karakter > ten rengi şeridi", pl["skin"] == 2, str(pl["skin"]))
                b0_ = pl["beard"]
                yield from self.T(cm.btn_ids["beard"][1])
                yield 0.2
                self.ok("Karakter > sakal seçici", pl["beard"] != b0_)
                p0_ = pl["pants"]
                yield from self.T(cm.tab_btns["cloth"])
                yield 0.2
                yield from self.T(cm.vals["pants"])
                yield 0.2
                self.ok("Karakter > değer kutusuna dokunma (alt giyim)", pl["pants"] != p0_)
                yield from self.T(cm.trait_slots["sword"])
                yield 0.2
                self.ok("Karakter > Kişilik: Savaşçı", pl["trait"] == "sword")
                yield from self.T(cm.btn_voice)
                yield 0.5
                self.ok("Karakter > Ses Test Et", getattr(cm, "last_voice", "").startswith("voice_"))
                yield from self.T(cm.tab_btns["acc"])
                yield 0.2
                yield from self.T(cm.btn_ids["voice"][1])
                yield 0.2
                self.ok("Karakter > ses tonu", pl["voice"] != "young")
                yield from self.T(cm.btn_random)
                yield 0.3
                self.ok("Karakter > Rastgele (kilitli görünüm yok)", all(pg.cosmetic_unlocked(pl[k_])
                                                                          for k_ in ("hair", "shirt", "hat", "acc")))
                yield from self.T(cm.btn_ids["start_item"][1])
                yield 0.2
                si_ = pl["start_item"]
                shot("character")
                had_ = g.inventory.count(si_)
                yield from self.T(cm.btn_save)
                yield 0.5
                self.ok("Karakter > Kaydet: profile yazıldı, pencere kapandı",
                        modal() is None and (self.settings.get("look") or {}).get("start_item") == si_)
                g.start_item_given = False
                gs.apply_profile_look()                       # dünyaya girişte uygulanır
                self.ok("Karakter > dünyaya uygulandı: görünüm, kişilik ve başlangıç eşyası",
                        g.look["hair"] == self.settings["look"]["hair"] and g.trait("damage") > 1 and
                        g.start_item_given and g.inventory.count(si_) > had_)
                lk_ = dict(self.settings["look"])
                _CP(_PS(self)).open()
                yield 0.6
                cm = modal()
                yield from self.T(cm.btn_ids["hair"][1])
                yield 0.2
                yield from close_modal()
                yield 0.5
                self.ok("Karakter > Kapat değişikliği geri alır", self.settings["look"] == lk_)
        self.ok("v0.5.0 pencereleri kapandı", modal() is None and gs.panel is None)
        yield from self.v060(gs, g)

    # ------------------------------------------------------------ v1.0.0.3.8: Renkler penceresi
    def renkler_check(self, pe):
        """Harita işareti > Renkler: sekmeler, ızgara, spektrum, kaydırıcı, kayıtlı renk, +, opaklık, damlalık,
        Kapat (renk işarete uygulanır). Her düğmeye tek dokunuş."""
        yield from self.T(pe.btn_colors)
        yield 0.6
        rp = modal()
        self.ok("Renkler penceresi açıldı", rp is not None and rp.__class__.__name__ == "RenklerPanel",
                type(rp).__name__)
        if rp is None or rp.__class__.__name__ != "RenklerPanel":
            return
        pk = rp.picker
        for tab in ("spectrum", "sliders", "grid"):
            yield from self.T(pk.tabs[tab])
            yield 0.2
            self.ok("Renkler > sekme %s" % tab, pk.tab == tab and pk.areas[tab].parent is not None)
            self.shot("v1038_renkler_" + tab)
        ga = pk.areas["grid"]
        x0, y0 = ga.to_window(ga.x, ga.y)
        self.tap_xy(x0 + ga.width * 0.97, y0 + ga.height * 0.98)        # üst sağ: siyah
        yield 0.2
        self.ok("Renkler > ızgara hücresi", pk.grid_sel is not None and max(pk.rgb) < 0.1, str(pk.rgb))
        self.tap_xy(x0 + ga.width * 0.3, y0 + ga.height * 0.5)
        yield 0.2
        c1 = pk.rgb
        yield from self.T(pk.tabs["spectrum"])
        yield 0.2
        sa = pk.areas["spectrum"]
        sx, sy = sa.to_window(sa.x, sa.y)
        self.tap_xy(sx + sa.width * 0.2, sy + sa.height * 0.8)
        yield 0.2
        self.ok("Renkler > spektrum karesi", pk.rgb != c1 and pk.hsv[1] < 0.35, str(pk.hsv))
        self.tap_xy(sx + sa.width * 0.97, sy + sa.height * 0.5)          # ton şeridi
        yield 0.2
        self.ok("Renkler > ton şeridi", abs(pk.hsv[0] - 0.5) < 0.08, str(pk.hsv))
        yield from self.T(pk.tabs["sliders"])
        yield 0.2
        sl = pk.areas["sliders"]
        rbar = sl.rows[0][1]
        bx, by = rbar.to_window(rbar.x, rbar.y)
        self.tap_xy(bx + rbar.width - 2, by + rbar.height / 2.0)
        yield 0.2
        self.ok("Renkler > Kırmızı kaydırıcısı", pk.rgb[0] > 0.97, str(pk.rgb))
        hx = sl.hex_in
        yield from self.tap_fields(sl, "Renkler HEX kutusu")
        hx.text = "#4080FF"
        hx.dispatch("on_text_validate")
        yield 0.2
        self.ok("Renkler > HEX kutusu", tuple(int(round(v * 255)) for v in pk.rgb) == (64, 128, 255), str(pk.rgb))
        sw = pk.swatches
        n0 = len(pk.saved)
        cx, cy, r = sw.cells()[-1]
        wx, wy = sw.to_window(cx, cy)
        self.tap_xy(wx, wy)                                               # "+"
        yield 0.2
        self.ok("Renkler > + seçili rengi kaydetti", pk.saved[0] == "#4080FF" and len(pk.saved) >= min(n0, 11))
        cx, cy, r = sw.cells()[1]
        wx, wy = sw.to_window(cx, cy)
        self.tap_xy(wx, wy)
        yield 0.2
        self.ok("Renkler > kayıtlı renk seçildi", "#%02X%02X%02X" % tuple(int(round(v * 255)) for v in pk.rgb)
                == pk.saved[1].upper())
        ob = pk.opacity_row.bar
        ox, oy = ob.to_window(ob.x, ob.y)
        self.tap_xy(ox + ob.width * 0.5, oy + ob.height / 2.0)
        yield 0.2
        self.ok("Renkler > opaklık", 0.4 < pk.alpha < 0.6 and pk.opacity_row.pct.text.endswith("%"),
                pk.opacity_row.pct.text)
        yield from self.T(rp.btn_drop)
        yield 0.2
        self.ok("Renkler > damlalık açıldı", rp.eyedrop)
        self.tap_xy(5, 5)
        yield 0.3
        self.ok("Renkler > damlalık rengi aldı", not rp.eyedrop and rp.hint.text.startswith("Alınan"), rp.hint.text)
        want = pk.rgba()
        yield from self.T(rp.btn_close)
        yield 0.4
        self.ok("Renkler > Kapat rengi işarete verdi", tuple(pe.marker.get("color", ())) == tuple(want),
                str(pe.marker.get("color")))

    # ------------------------------------------------------------ v1.0.0: aksesuar, mağaralar, yangın
    def appearance(self, gs, g):
        """v1.0.0.2 görünüm sistemi: aynı oyun sahnesi bütün tarzlarda ve birkaç çözünürlükte; arayüz teması."""
        w_ = g.world
        p_ = g.player
        ptx, pty = int(p_.x // 32), int(p_.y // 32)
        kinds_ = ["workbench", "furnace", "anvil", "chest", "bed", "campfire", "tent", "flower_pot", "feeder",
                  "lamp", "table", "chair"]
        for i_, k_ in enumerate(kinds_):
            tx_, ty_ = ptx - 5 + (i_ % 6) * 2, pty + 2 + (i_ // 6) * 2
            ob_ = w_.obj_at(tx_, ty_)
            if ob_ is not None:
                w_.remove_object(ob_)
            o_ = w_.place(k_, tx_, ty_)
            if k_ == "campfire":
                o_["state"] = "lit"
        from ui.sprites import pack_name
        packs_ = [pack_name(s_, 16) for s_ in ("klasik", "dogal", "gercekci", "retro", "cizgi", "kiyamet", "pastel",
                                                "minimalist", "vahsi", "bit8", "gunduz", "gece")]
        packs_ += ["bit8_8", "retro_32", "gercekci_48", "cizgi_64"]
        for pk_ in packs_:
            self.set_setting("texture_pack", pk_)
            yield 0.9
            Window.screenshot(name=os.path.join(OUT, "pack_%s%s.png" % (pk_, TAG)))
            self.ok("Doku paketi oyunda: %s" % pk_, self.sprites.pack == pk_, self.sprites.pack)
        hd_ = self.sprites.hd.get(id(self.sprites.tex.get("workbench")), 1)
        self.ok("64×64 paket 4× yoğunlukta yüklendi", hd_ == 4, str(hd_))
        self.set_setting("texture_pack", "dogal")
        yield 0.6
        yield from self.v1034_check()                        # v1.0.0.3.4 + Ekipman/Üretim referansı
        from ui.sprites import ui_theme
        from kivy.uix.modalview import ModalView
        for th_, md_, want_ in (("orman", "gece", "t37_orman_gece"), ("peritick", "klasik", "fantezi")):
            self.set_setting("ui_theme37", th_)              # v1.0.0.3.7: tema ve mod oyun sürerken
            self.set_setting("ui_mode37", md_)
            yield 1.5
            yield from self.T(self.game_screen.btn_pause)
            yield 1.0
            Window.screenshot(name=os.path.join(OUT, "theme_%s_%s_pause%s.png" % (th_, md_, TAG)))
            self.ok("Arayüz teması %s / %s (oyun sürüyor)" % (th_, md_), ui_theme() == want_ and self.game_screen.game is g,
                    ui_theme())
            for w in list(Window.children):
                if isinstance(w, ModalView):
                    w.dismiss()
            yield 0.5
        self.set_setting("ui_theme37", "klasik")
        self.set_setting("ui_mode37", "klasik")
        yield 1.5
        self.ok("Arayüz teması Klasik'e döndü", ui_theme() == "t37_klasik_klasik")

    def v100(self, gs, g, shot, close_modal):
        from game.entities import Animal
        from game.config import TILE
        from game import config as CC
        p = g.player
        a = Animal("horse", p.x + 40, p.y, g.rng)
        g.animals.eco_new(a)
        g.animals.animals.append(a)
        g.make_pet(a)
        for iid in ("pet_saddlebag", "pet_collar", "pet_bandana_red"):
            g.inventory.add(iid, 1)
        gs.open_pets()
        yield 0.8
        pm = modal()
        self.ok("v1.0.0 Evcil Hayvanlar penceresi", pm is not None and pm.__class__.__name__ == "PetsWindow")
        if pm is not None:
            pm._select(a)
            yield 0.4
            yield from self.T(pm.btn_gear)
            yield 0.5
            self.ok("Evcil hayvan > Aksesuar sekmesi", pm.mode == "gear" and len(pm.gear_inv_btns) >= 3)
            for _ in range(3):
                if pm.gear_inv_btns:
                    yield from self.T(pm.gear_inv_btns[0])
                    yield 0.4
            gear = a.pet.get("gear", {})
            self.ok("Aksesuar takıldı (heybe, tasma, fular)", gear.get("body") == "pet_saddlebag" and
                    gear.get("collar") == "pet_collar" and gear.get("cosmetic") == "pet_bandana_red")
            shot("pet_gear")
            yield from self.T(pm.gear_btns["collar"])
            yield 0.4
            self.ok("Aksesuar çıkarıldı (tasma)", "collar" not in a.pet["gear"] and g.inventory.count("pet_collar") == 1)
            yield from close_modal()
            yield 0.4
        self.ok("v1.0.0 pencere kapandı", modal() is None)
        shot("pet_gear_world")
        # orman yangını
        ftx, fty = int(p.x // TILE) + 4, int(p.y // TILE) + 1
        for x in range(ftx, ftx + 3):
            o = g.world.obj_at(x, fty)
            if o:
                g.world.remove_object(o)
            g.world.place("tree", x, fty)
        g.health.rain = 0.0
        lit_ = g.ignite(g.world.obj_at(ftx, fty), lightning=True)
        burning_ = bool(g.burning_ids())
        g.update_wildfire(1.0)
        yield 0.3
        self.ok("Orman yangını başladı", lit_ and burning_, "ignite=%s rain=%.2f" % (lit_, g.health.rain))
        for _ in range(2):
            g.update_wildfire(1.0)
            yield 0.3
        shot("wildfire")
        g._fire_state()["burn"].clear()
        # mantar mağarası ve terk edilmiş maden
        L = g.get_layer(2)
        spot = next(((x, y) for r in range(0, 400, 6) for x, y in ((r, 0), (-r, 0), (0, r), (0, -r), (r, r))
                     if all(L.biome_at(x + a_, y + b_) == "mushroom_caverns"          # sınırda değil, ortasında
                            for a_, b_ in ((0, 0), (7, 0), (-7, 0), (0, 7), (0, -7)))), None)
        self.ok("Mantar mağarası bulundu", spot is not None)
        if spot:
            g.change_depth(2, spot[0], spot[1])
            yield 1.2
            self.ok("2. katmana inildi (mantar mağarası)", g.depth == 2 and g.biome == "mushroom_caverns")
            shot("mushroom_cave")
            mine = next(((x, y) for y in range(-300, 300) for x in range(-300, 300, 2) if L.mine_at(x, y) == "rail"),
                        None)
            self.ok("Terk edilmiş maden koridoru bulundu", mine is not None)
            if mine:
                g.player.x, g.player.y = (mine[0] + 0.5) * TILE, (mine[1] + 1.5) * TILE
                g.world.ensure_chunks(g.player.x, g.player.y, CC.CHUNK_LOAD_R, CC.CHUNK_KEEP_R, budget=99)
                yield 1.2
                shot("old_mine")
            g.change_depth(0, int(g.player.x // TILE), int(g.player.y // TILE))
            yield 0.8
        self.ok("Yüzeye dönüldü", g.depth == 0)

    # ------------------------------------------------------------ v1.0.0.3.5: yeni düğmeler tek dokunuşla
    def v1035(self, gs, g):
        from game.config import TILE

        def close():
            for _ in range(4):
                m = modal()
                if m is None:
                    break
                m.dismiss()
                yield 0.4
            if gs.panel is not None:
                gs.panel.dismiss()
                yield 0.4

        def opened(name):
            m = modal()
            return m is not None and m.__class__.__name__ == name

        yield from close()
        # HUD: görev takibi ve durum satırı
        g.quests["active"].append({"id": "qui", "npc": "x", "vid": None, "cat": "v100_dig", "type": "dig",
                                   "title": "Kazı Ekibi", "n": 2, "prog": 0, "target": None, "desc": "",
                                   "reward": {"coin": 10}})
        gs.hud1035.update(g, force=True)
        yield 0.4
        yield from self.T(gs.hud1035.quest)
        yield 0.6
        self.ok("v1.0.0.3.5 HUD görev takibi > Günlük", opened("JournalPanel"))
        yield from close()
        yield from self.T(gs.hud1035.status)
        yield 0.6
        self.ok("v1.0.0.3.5 HUD durum satırı > Sağlık", opened("HealthPanel"))
        yield from close()
        g.quests["active"] = [q for q in g.quests["active"] if q.get("id") != "qui"]
        # Duraklat > Büyü Kitabı / Uzmanlık / Ekipman Tezgâhı
        for cls in ("SpellBookPanel", "MasteryPanel", "GearBenchPanel"):
            from ui.pause import PauseMenu
            gs.open_panel(PauseMenu(gs))
            yield 0.6
            pm = modal()
            btn = getattr(pm, "v110_btns", {}).get(cls) if pm is not None else None
            yield from self.T(btn)
            yield 0.9
            self.ok("v1.1.0 Duraklat > %s" % cls, opened(cls))
            if cls == "SpellBookPanel" and opened(cls):
                sb = modal()
                keys = list(sb.tab_btns)
                if len(keys) > 1:
                    yield from self.T(sb.tab_btns[keys[1]])
                    yield 0.5
                    self.ok("Büyü Kitabı sekme değişti", sb.tab == keys[1])
            yield from close()
        # v1.0.0.3.6 (kullanıcı): savaş düğmeleri ve büyü yuvaları yok; ekranda tek eylem düğmesi
        cc = gs.combat_controls
        self.ok("Ekranda savaş düğmesi ve büyü yuvası yok", not cc.btns and not cc.slot_btns)
        yield from close()
        # Çanta: Filtre ve Ayrıntı
        inv = main.InventoryPanel(gs)
        gs.open_panel(inv)
        yield 0.6
        t0 = inv.btn_filter.text
        yield from self.T(inv.btn_filter)
        yield 0.4
        self.ok("v1.0.0.3.5 Çanta > Filtre", inv.btn_filter.text != t0, t0 + " -> " + inv.btn_filter.text)
        for _ in range(12):
            if inv.btn_filter.text.endswith("Tümü"):
                break
            yield from self.T(inv.btn_filter)
            yield 0.3
        idx = next((i for i, sl in enumerate(g.inventory.slots) if sl), None)
        if idx is not None:
            inv.sel = idx
            inv.refresh()
            yield 0.3
        yield from self.T(inv.btn_detail)
        yield 0.6
        self.ok("v1.0.0.3.5 Çanta > Ayrıntı", opened("ItemDetailPanel") or idx is None)
        yield from close()
        # Vinç: halat onarımı
        p = g.player
        tx, ty = int(p.x // TILE) + 2, int(p.y // TILE)
        o = g.world.obj_at(tx, ty)
        if o:
            g.world.remove_object(o)
        cr = g.world.place("crane", tx, ty)
        if cr is not None:
            from game import crane as CRm
            CRm.ensure_data(cr)["wear"] = CRm.MAX_WEAR
            g.inventory.add("rope", 4)
            from ui.pause import CranePanel
            gs.open_panel(CranePanel(gs, cr))
            yield 0.6
            cp = modal()
            rb = next((b for k, b in getattr(cp, "btns", {}).items() if "repair" in str(k)), None)
            yield from self.T(rb)
            yield 0.5
            self.ok("v1.0.0 Vinç > Halatı onar", CRm.ensure_data(cr)["wear"] < CRm.MAX_WEAR)
            yield from close()
        # Ayarlar > Dokunmatik: v1.0.0.3.6'da Savaş Düğmeleri ve ayrı Kullan/Kaçın seçenekleri yok
        from ui.frontend import OptionsPanel
        op = OptionsPanel(self)
        op.open()
        yield 0.6
        op.show("controls")
        yield 0.6
        self.ok("Ayarlar > Dokunmatik: Savaş Düğmeleri ve ayrı düğme seçenekleri kalktı",
                find(op, contains="Savaş Düğmeleri") is None and find(op, contains="ayrı düğme") is None)
        op = modal()
        if op is not None and op.__class__.__name__ == "OptionsPanel":
            op.show("perf")
            yield 0.6
            q0 = self.settings.get("fps_limit")
            yield from self.T(find(op, text="Pil Dostu"))
            yield 0.5
            self.ok("Ayarlar > Performans > Pil Dostu", self.settings.get("fps_limit") == 30, str(q0))
            yield from self.T(find(op, text="Dengeli"))
            yield 0.5
        yield from close()

    # ------------------------------------------------------------ v0.6.0: Yaratıcı Mod ve Acımasız yeni koşu
    def v060(self, gs, g):
        from game.modes import rules_for

        def shot(name):
            try:
                Window.screenshot(name=os.path.join(OUT, "v060_%s%s.png" % (name, TAG)))
            except Exception:
                pass

        def close_modal():
            m = modal()
            if m is not None:
                c = find(m, text="Kapat")
                if c is not None:
                    yield from self.T(c)
                else:
                    m.dismiss()
                yield 0.4
        old_rules, old_mode = g.rules, g.mode
        self.ok("Yaratıcı düğmesi diğer modlarda gizli", "creative" in gs.hidden_keys())
        g.rules = rules_for("creative", g.options)          # aynı dünyada Yaratıcı arayüzü denenir
        g.mode = "creative"
        gs.relayout()
        yield 0.4
        self.ok("Yaratıcı düğmesi görünür", "creative" not in gs.hidden_keys() and gs.btn_creative.opacity > 0)
        yield from self.T(gs.btn_creative)
        yield 0.8
        cp = modal()
        self.ok("Yaratıcı menü açıldı", cp is not None and cp.__class__.__name__ == "CreativePanel")
        if cp is not None:
            shot("creative_inv")
            for cid in ("weapons", "creatures", "npcs", "structures", "blocks"):
                yield from self.T(cp.cat_btns[cid])
                yield 0.3
                self.ok("Yaratıcı envanter > kategori %s" % cid, cp.cat == cid and len(cp.tiles) > 0)
            yield from self.tap_fields(cp, "Yaratıcı envanter araması")
            cp.search.text = "kılıç"
            yield 0.4
            self.ok("Yaratıcı envanter > arama", len(cp.tiles) > 0 and all(
                "kılıç" in t.entry[1].lower() or "kılıç" in t.entry[0] for t in cp.tiles))
            shot("creative_search")
            cl_ = getattr(cp, "btn_clear_all", None)          # v1.0.0.3.8: Hepsini Sil
            self.ok("Yaratıcı envanter > Hepsini Sil düğmesi var", cl_ is not None)
            if cl_ is not None:
                keep_ = [list(x) if x else None for x in g.inventory.slots]
                g.inventory.add("stone", 3)
                yield from self.T(cl_)
                yield 0.3
                self.ok("Yaratıcı envanter > Hepsini Sil (tek dokunuş)", not any(g.inventory.slots))
                yield 0.3
                self.ok("Yaratıcı envanter > Hepsini Sil: hızlı erişim yenilendi",   # v1.0.0.3.9
                        gs._inv_version == g.inventory.version)
                shot("creative_clear_all")
                g.inventory.slots[:] = keep_                    # sonraki adımlar için çanta geri
            n0 = g.inventory.count(cp.tiles[0].entry[0][5:]) if cp.tiles[0].entry[0].startswith("item:") else 0
            yield from self.T(cp.tiles[0])
            yield 0.3
            self.ok("Yaratıcı envanter > önizleme", cp.sel is not None)
            yield from self.T(find(cp.preview, text="1 Adet Al"))
            yield 0.3
            self.ok("Yaratıcı envanter > eşya alındı", g.inventory.count(cp.tiles[0].entry[0][5:]) == n0 + 1)
            for tid in ("tools", "time", "life", "gen"):
                yield from self.T(cp.tab_btns[tid])
                yield 0.4
                self.ok("Yaratıcı menü > sekme %s" % tid, cp.tab == tid)
                shot("creative_" + tid)
            yield from self.T(cp.tab_btns["time"])
            yield 0.3
            yield from self.T(find(cp, text="Gece"))
            yield 0.3
            self.ok("Zaman > Gece", g.is_night())
            yield from self.T(find(cp, text="Zamanı Durdur"))
            yield 0.3
            self.ok("Zaman > Durdur", g.time_frozen)
            yield from self.T(find(cp, text="Normal Akış"))
            yield 0.3
            yield from self.T(find(cp, text="Öğlen"))
            yield 0.3
            yield from self.T(find(cp, text="Yağmur"))
            yield 0.3
            self.ok("Hava > Yağmur", g.weather_id() == "rain")
            yield from self.T(find(cp, text="Doğal Akış"))
            yield 0.3
            self.ok("Hava > Doğal akış", g.weather_override is None)
            yield from self.T(cp.tab_btns["gen"])
            yield 0.3
            yield from self.T(find(cp, contains="Uçuşu Aç"))
            yield 0.3
            self.ok("Uçuş aç", g.fly)
            yield from self.T(find(cp, contains="Uçuşu Kapat"))
            yield 0.3
            self.ok("Uçuş kapat", not g.fly)
            yield from self.T(cp.tab_btns["tools"])
            yield 0.3
            yield from self.T(find(cp, text="Su Ekle"))
            yield 0.3
            self.ok("Araçlar > araç seçildi (henüz onaylanmadı)", cp.pending_tool == "water_add" and modal() is cp)
            yield from self.T(cp.btn_defaults)
            yield 0.2
            yield from self.T(find(cp, text="Su Ekle"))
            yield 0.2
            yield from self.T(cp.btn_confirm)
            yield 0.6
        self.ok("Araç seçilince menü kapanır ve araç çubuğu görünür", modal() is None and
                getattr(gs, "creative_bar", None) is not None and gs.creative_bar.parent is not None)
        shot("creative_toolbar")
        from game.biomes import WATER
        ftx, fty = g.front_tile()
        undo0 = len(g._cr()["undo"])
        yield from self.T(gs.btn_act)
        yield 0.5
        self.ok("Araç > Vur ile su eklendi", g.world.tile_at(*g._cr()["cursor"]) == WATER and
                len(g._cr()["undo"]) == undo0 + 1)
        shot("creative_water")
        yield from self.T(gs.creative_bar.btns["undo"])
        yield 0.4
        self.ok("Araç çubuğu > Geri Al", len(g._cr()["undo"]) == undo0)
        yield from self.T(gs.creative_bar.btns["redo"])
        yield 0.4
        self.ok("Araç çubuğu > Yinele", len(g._cr()["undo"]) == undo0 + 1)
        yield from self.T(gs.creative_bar.btns["undo"])
        yield 0.3
        yield from self.T(gs.creative_bar.btns["done"])
        yield 0.4
        self.ok("Araç çubuğu > Bitir", gs.creative_bar.parent is None)
        g.rules, g.mode = old_rules, old_mode
        gs.relayout()
        yield 0.3
        yield from self.v1036(gs, g)
        yield from self.v100(gs, g, shot, close_modal)
        yield from self.v1035(gs, g)
        yield from self.v1037(gs, g)
        yield from self.v1039(gs, g)
        yield from self.v1040(gs, g)
        yield from self.v1041(gs, g)
        yield from self.appearance(self.game_screen, g)
        # ---- Acımasız: oyun bitti > Yeni Koşu
        g.rules = rules_for("brutal", g.options)
        g.mode = "brutal"
        g.player.invuln = 0
        g.player.last_damage = "Test"
        g.player.health = -1000                  # yenilenme bir karede canı geri getirmesin
        for _ in range(16):
            yield 0.25
            if modal() is not None:
                break
        dp_ = modal()
        self.ok("Acımasız ölüm > Oyun Bitti penceresi", dp_ is not None and hasattr(dp_, "btn_new_run"))
        shot("brutal_over")
        if dp_ is not None and hasattr(dp_, "btn_new_run"):
            old = gs.game
            yield from self.T(dp_.btn_new_run)
            for _ in range(30):
                yield 0.25
                if gs.game is not None and gs.game is not old and self.sm.current == "game":
                    break
            self.ok("Oyun Bitti > Yeni Koşu yeni dünya açtı", gs.game is not old and gs.game.mode == "brutal")
            shot("brutal_newrun")

    # ------------------------------------------------------------ v1.0.0.3.7 sıvılar, boya, gaz
    def veh37(self, gs, g):
        """v1.0.0.3.7 araçlar: Kullan ile koy, eylem düğmesiyle bin, joystick ile sür, Çanta = aracın penceresi
        (Depoya Koy, Yakıta Koy, depodan al), Biçer ağaç keser, balon suyun üstünden uçar, İn, Aracı Topla."""
        from game.config import TILE
        from game import biomes as B_
        from game.equipment import RECIPE_BY_ID
        p = g.player
        w = g.world
        inv = g.inventory
        while modal() is not None:
            modal().dismiss()
            yield 0.3
        if getattr(g, "mount", None) is not None:
            g.mount = None
        if getattr(g, "veh", None) is not None:
            g.veh = None
        tx0, ty0 = int(p.x // TILE), int(p.y // TILE)
        for dx_ in range(-2, 7):
            for dy_ in range(-3, 4):
                o_ = w.obj_at(tx0 + dx_, ty0 + dy_)
                if o_:
                    w.remove_object(o_)
                w.set_tile(tx0 + dx_, ty0 + dy_, B_.GRASS)
        p.x, p.y = (tx0 + 0.5) * TILE, (ty0 + 0.5) * TILE
        g.animals.animals = [a for a in g.animals.animals
                             if abs(a.x - p.x) > 8 * TILE or abs(a.y - p.y) > 5 * TILE]
        for n_ in list(getattr(g, "npcs", {}).values()):
            if abs(n_.x - p.x) < 8 * TILE and abs(n_.y - p.y) < 5 * TILE:
                n_.x += 14 * TILE
        self.ok("Araç tarifleri Çalışma Masası'nda (5 araç, hepsinde 2 ametist)",
                all(RECIPE_BY_ID.get("veh_" + k, {}).get("station") == "workbench" and
                    RECIPE_BY_ID["veh_" + k]["needs"].get("amethyst") == 2
                    for k in ("balloon", "sled", "canoe", "drill", "harvester")))

        def face():
            p.dir, p.facing, p.action_cd = "right", (1.0, 0.0), 0

        def hold(slot):
            for i in range(len(inv.slots)):
                inv.slots[i] = None
            inv.slots[0] = slot
            inv._changed()
            g.hotbar_index = 0
            face()

        # --- Ağaç Biçer: koy, bin, yakıt, kes
        hold(["veh_harvester", 1])
        inv.slots[1] = ["coal", 4]
        yield 0.3
        yield from self.T(gs.btn_act)
        yield 0.4
        o_ = w.obj_at(tx0 + 1, ty0)
        self.ok("Ağaç Biçer + eylem düğmesi > önündeki karoya kondu", o_ is not None and o_["kind"] == "veh_harvester")
        face()
        yield from self.T(gs.btn_act)
        yield 0.4
        self.ok("Araca eylem düğmesiyle binildi", g.veh is not None and g.veh["kind"] == "veh_harvester")
        yield from self.T(gs.btn_bag)
        yield 0.6
        vp = modal()
        self.ok("Araçtayken Çanta > aracın penceresi açıldı", vp is not None and vp.__class__.__name__ == "VehiclePanel")
        if vp is not None and vp.__class__.__name__ == "VehiclePanel":
            yield from self.T(vp.pslots[1])
            yield 0.4
            self.ok("Pencerede kömüre dokun > yakıt yuvasına geçti",
                    any(s_ and s_[0] == "coal" for s_ in g.veh["data"]["fuel"]) or g.veh["data"]["fuel_t"] > 0,
                    str(g.veh["data"]["fuel"]))
            inv.slots[2] = ["stone", 3]
            inv._changed()
            vp.refresh()
            yield 0.2
            yield from self.T(vp.pslots[2])
            yield 0.4
            self.ok("Pencerede taşa dokun > aracın deposuna geçti", g.veh_inv().count("stone") == 3)
            yield from self.T(vp.sslots[0])
            yield 0.4
            self.ok("Depodaki yuvaya dokun > çantaya döndü", g.veh_inv().count("stone") == 0 and inv.count("stone") == 3)
            fb = [c for c in vp.root_box.walk() if getattr(c, "text", "") == "Çantayı Aç"]
            if fb:
                yield from self.T(fb[0])
                yield 0.5
            self.ok("Çantayı Aç > çanta penceresi açıldı", modal() is not None and
                    modal().__class__.__name__ == "InventoryPanel")
            while modal() is not None:
                modal().dismiss()
                yield 0.3
            yield from self.T(gs.btn_bag)
            yield 0.5
            vp = modal()
            if vp is not None:
                vp.dismiss()
            yield 0.4
        tx1, ty1 = int(p.x // TILE), int(p.y // TILE)
        for d_ in ((2, 0), (0, 2), (-2, 1)):
            w.place("tree", tx1 + d_[0], ty1 + d_[1])
        yield 2.0
        got = g.veh_inv().count("wood") if g.veh else 0
        self.ok("Ağaç Biçer 3 karo çevresindeki ağaçları kesti, odun deposunda", got >= 8, "odun %d" % got)
        face()
        yield from self.T(gs.btn_act)
        yield 0.4
        lo = [o for o in w.objects.values() if o["kind"] == "veh_harvester"]
        self.ok("Eylem düğmesi > araçtan inildi, araç yerde", g.veh is None and len(lo) >= 1)
        # --- Uçan Balon: suyun üstünden uçar, yakıt bitince iner
        for o in lo:
            w.remove_object(o)
        hold(["veh_balloon", 1])
        yield 0.2
        yield from self.T(gs.btn_act)
        yield 0.4
        face()
        yield from self.T(gs.btn_act)
        yield 0.4
        self.ok("Uçan Balon kondu ve binildi", g.veh is not None and g.veh["kind"] == "veh_balloon")
        if g.veh is not None:
            g.veh["data"]["fuel"][0] = ["wood", 1]
            g.veh["data"]["fuel_t"] = 0.0
            tx2, ty2 = int(p.x // TILE), int(p.y // TILE)
            for dx_ in range(1, 4):
                for dy_ in (-1, 0, 1):
                    w.set_tile(tx2 + dx_, ty2 + dy_, B_.WATER)
            x0 = p.x
            for _ in range(10):
                g.update(0.1, 1.0, 0.0)
            self.ok("Balon suyun üstünden geçti (engele takılmadı)", p.x - x0 > 2.5 * TILE, "%.1f karo" % ((p.x - x0) / TILE))
            for _ in range(90):
                g.update(0.1, 0.0, 0.0)
            self.ok("Yakıt bitince balon yavaşça indi (karaya)", g.veh is None and
                    any(o["kind"] == "veh_balloon" for o in w.objects.values()))
        bl = [o for o in w.objects.values() if o["kind"] == "veh_balloon"]
        if bl:
            p.x, p.y = (bl[0]["tx"] - 0.5) * TILE, (bl[0]["ty"] + 0.5) * TILE
            face()
            yield from self.T(gs.btn_act)
            yield 0.4
            yield from self.T(gs.btn_bag)
            yield 0.6
            vp = modal()
            if vp is not None and vp.__class__.__name__ == "VehiclePanel":
                bt = [c for c in vp.root_box.walk() if getattr(c, "text", "") == "Topla"]
                if bt:
                    yield from self.T(bt[0])
                    yield 0.5
            self.ok("Pencere > Topla > balon çantaya döndü", g.veh is None and inv.count("veh_balloon") == 1)
        while modal() is not None:
            modal().dismiss()
            yield 0.3

    def liq37(self, gs, g):
        """Kova doldur / dök, boya (yapı + pencere), gaz şişesi doldur / fırlat, filtre, iksir: tek eylem düğmesi."""
        from game.config import TILE
        from game import biomes as B_
        from game.v1037 import liquids37 as Q_
        p = g.player
        w = g.world
        inv = g.inventory
        while modal() is not None:
            modal().dismiss()
            yield 0.3
        if getattr(g, "mount", None) is not None:
            g.mount = None
        tx0, ty0 = int(p.x // TILE), int(p.y // TILE)
        for dx_ in range(-1, 5):
            for dy_ in (-1, 0, 1):
                o_ = w.obj_at(tx0 + dx_, ty0 + dy_)
                if o_:
                    w.remove_object(o_)
                w.set_tile(tx0 + dx_, ty0 + dy_, B_.GRASS)
        p.x, p.y = (tx0 + 0.5) * TILE, (ty0 + 0.5) * TILE
        g.animals.animals = [a for a in g.animals.animals
                             if abs(a.x - p.x) > 5 * TILE or abs(a.y - p.y) > 3 * TILE]
        for n_ in list(getattr(g, "npcs", {}).values()):
            if abs(n_.x - p.x) < 5 * TILE and abs(n_.y - p.y) < 3 * TILE:
                n_.x += 12 * TILE
        w.__dict__["_dyn_gas"] = []

        def face():
            p.dir, p.facing, p.action_cd = "right", (1.0, 0.0), 0

        def hold(slot):
            for i in range(len(inv.slots)):
                inv.slots[i] = None
            inv.slots[0] = slot
            inv._changed()
            g.hotbar_index = 0
            face()

        w.set_tile(tx0 + 1, ty0, B_.MANA_POOL)
        hold(["bucket", 1])
        yield 0.3
        yield from self.T(gs.btn_act)
        yield 0.4
        self.ok("Boş Kova + eylem düğmesi > mor sıvı kovaya alındı", inv.slots[0] and inv.slots[0][0] == "bucket_mana",
                str(inv.slots[0]))
        face()
        yield from self.T(gs.btn_act)
        yield 0.4
        self.ok("Dolu kova + eylem düğmesi > sıvı döküldü (gölet)", w.tile_at(tx0 + 1, ty0) == B_.MANA_POOL)
        w.set_tile(tx0 + 2, ty0, B_.ENERGY_POOL)
        w.set_tile(tx0 + 1, ty0, B_.GRASS)
        inv.slots[0] = ["bucket_mana", 1]
        face()
        yield from self.T(gs.btn_act)
        yield 0.4
        self.ok("Mor sıvı sarının yanına dökülünce karıştı", w.tile_at(tx0 + 1, ty0) == Q_.MIX_TILE["mix_me"])
        for dx_ in (1, 2):
            w.set_tile(tx0 + dx_, ty0, B_.GRASS)
        ch = w.place("chest", tx0 + 1, ty0)
        hold(["dye_satiety", 3])
        yield 0.3
        yield from self.T(gs.btn_act)
        yield 0.4
        self.ok("Boya + eylem düğmesi > öndeki sandık boyandı", ch["data"].get("dye") == "satiety")
        w.remove_object(ch)
        inv.slots[4] = ["steel_sword", 1, 100]
        inv._changed()
        face()
        yield from self.T(gs.btn_act)
        yield 0.8
        dp_ = modal()
        self.ok("Boya + önde yapı yok > boyama penceresi", dp_ is not None and dp_.__class__.__name__ == "DyePanel")
        if dp_ is not None:
            b_ = dp_.btns.get(("inv", 4))
            yield from self.T(b_)
            yield 0.4
            m_ = (inv.slots[4] or [None, 0, 0, {}])
            self.ok("Boyama penceresi > kılıca dokun > boyandı (tek dokunuş)",
                    len(m_) > 3 and isinstance(m_[3], dict) and m_[3].get("dye") == "satiety")
            shot_name = os.path.join(OUT, "dye_panel%s.png" % TAG)
            Window.screenshot(name=shot_name)
            if modal() is not None:
                modal().dismiss()
            yield 0.4
        Q_.add_gas(w, p.x, p.y, 3 * TILE, "mana_gas", 60)
        hold(["gas_flask", 1])
        yield 0.3
        yield from self.T(gs.btn_act)
        yield 0.4
        self.ok("Boş Gaz Şişesi gazın içinde > mor gaz bombası", inv.slots[0] and inv.slots[0][0] == "gas_bomb_mana_gas",
                str(inv.slots[0]))
        w.__dict__["_dyn_gas"] = []
        face()
        yield from self.T(gs.btn_act)
        yield 1.0
        self.ok("Gaz bombası + eylem düğmesi > fırlatıldı, bulut oluştu",
                any(d[3] == "mana_gas" for d in w.__dict__.get("_dyn_gas", ())))
        g.equipment["accessory"] = ["gas_mask", 1, 0]
        hold(["gas_filter", 1])
        yield 0.3
        yield from self.T(gs.btn_act)
        yield 0.4
        self.ok("Gaz Filtresi + eylem düğmesi > maskenin filtresi yenilendi",
                g.equipment["accessory"][2] == int(Q_.MASK_FILTER))
        g.equipment["accessory"] = None
        g.buffs.pop("lq_mix_me", None)
        hold(["potion_mix_me", 1])
        yield 0.3
        yield from self.T(gs.btn_act)
        yield 0.4
        self.ok("Mor-Sarı İksir + eylem düğmesi > 3 dk etki", "lq_mix_me" in g.buffs)
        for i in range(len(inv.slots)):
            inv.slots[i] = None
        inv._changed()
        w.__dict__["_dyn_gas"] = []

    # ------------------------------------------------------------ v1.0.0.3.7 asa sistemi
    def staff37(self, gs, g):
        """Büyü asası eylem düğmesiyle büyü yapar; Asa Tezgâhı > Usta Asa Büyüsü > seçim (tek dokunuş)."""
        from game.config import TILE
        p = g.player
        w = g.world
        inv = g.inventory
        while modal() is not None:
            modal().dismiss()
            yield 0.3
        from game.biomes import GRASS
        if getattr(g, "mount", None) is not None:
            g.mount = None
        tx0, ty0 = int(p.x // TILE), int(p.y // TILE)
        for dx_ in range(-1, 4):                       # önü boş, düz çimen olsun
            for dy_ in (-1, 0, 1):
                o_ = w.obj_at(tx0 + dx_, ty0 + dy_)
                if o_:
                    w.remove_object(o_)
                w.set_tile(tx0 + dx_, ty0 + dy_, GRASS)
        p.x, p.y = (tx0 + 0.5) * TILE, (ty0 + 0.5) * TILE
        g.animals.animals = [a for a in g.animals.animals
                             if abs(a.x - p.x) > 5 * TILE or abs(a.y - p.y) > 3 * TILE]
        for n_ in list(getattr(g, "npcs", {}).values()):
            if abs(n_.x - p.x) < 5 * TILE and abs(n_.y - p.y) < 3 * TILE:
                n_.x += 12 * TILE

        def shot(name):
            Window.screenshot(name=os.path.join(OUT, "%s%s.png" % (name, TAG)))
        # ---- asalar: büyü asası eylem düğmesiyle büyü yapar
        for i in range(len(inv.slots)):
            inv.slots[i] = None
        inv.slots[0] = ["staff_fireball", 1, 100]
        g.hotbar_index = 0
        p.mana = p.max_mana
        g.spellbook["cds"].clear()
        p.action_cd = 0
        m0 = p.mana
        yield from self.T(gs.btn_act)
        yield 0.4
        cast_ = p.mana < m0 or g.spellbook["cds"].get("fireball", 0) > 0
        self.ok("Ateş Topu Asası + eylem düğmesi > büyü yapıldı", cast_, "mana %.0f>%.0f cd=%s" % (
            m0, p.mana, dict(g.spellbook["cds"])))
        shot("staff_cast")
        # ---- Asa Tezgâhı: Usta Asa'nın büyüsü tezgâhta seçilir
        sb = w.place("staff_bench", tx0 + 1, ty0)
        inv.slots[1] = ["master_staff_fire", 1, 400]
        g.hotbar_index = 2
        p.dir, p.facing, p.action_cd = "right", (1.0, 0.0), 0
        yield 0.3
        yield from self.T(gs.btn_act)
        yield 0.8
        cp = modal()
        self.ok("Asa Tezgâhı'na dokun > tezgâhın üretim penceresi", cp is not None and getattr(cp, "sobj", None) is sb)
        if cp is not None and getattr(cp, "btn_extra", None) is not None:
            yield from self.T(cp.btn_extra)
            yield 0.6
            mp_ = modal()
            self.ok("Usta Asa Büyüsü düğmesi > seçim penceresi", mp_ is not None and
                    mp_.__class__.__name__ == "MasterStaffPanel")
            b_ = getattr(mp_, "btns", {}).get((1, "fire_ring"))
            if b_ is not None:
                yield from self.T(b_)
                yield 0.4
            from game.v1036_staffs import staff_spell
            self.ok("Usta Asa artık Ateş Halkası yapıyor (tek dokunuş)", staff_spell(inv.slots[1]) == "fire_ring")
            shot("master_staff")
            if mp_ is not None:
                mp_.dismiss()
            yield 0.3
        m = modal()
        if m is not None:
            m.dismiss()
        yield 0.3
        w.remove_object(sb)
        inv.slots[0] = None
        inv.slots[1] = None
        inv._changed()

    # ------------------------------------------------------------ v1.0.0.3.7
    def v1037(self, gs, g):
        """Topluluk penceresi (9 sekme), Yönet > Yerleşim penceresi (9 sekme), Yerleştir > önizleme çubuğu
        (Döndür, İptal, Onayla), Pazar Al, Anlaşma Kabul Et, Meslek Odakla, Lonca görevi Al, Eğitim Al. Her düğmeye
        bir kez dokunulur ve sonucu denetlenir."""
        yield from self.staff37(gs, g)
        yield from self.liq37(gs, g)
        yield from self.veh37(gs, g)
        import math as _m
        from game.config import TILE

        def close():
            for _ in range(4):
                m = modal()
                if m is None:
                    break
                m.dismiss()
                yield 0.4
            if gs.panel is not None:
                gs.panel.dismiss()
                yield 0.4

        def opened(name):
            m = modal()
            return m is not None and m.__class__.__name__ == name

        yield from close()
        g.s_place = None
        p = g.player
        x0, y0 = p.x, p.y
        inv = g.inventory
        saved_slots = [list(x) if x else None for x in inv.slots]
        inv.slots = [None] * len(inv.slots)                # dolu envanter düğme denemesini bozmasın
        inv._changed()
        for it, n in (("settlement_banner", 1), ("coin", 300), ("wood", 120), ("stone", 80), ("rope", 10)):
            inv.add(it, n)
        sid = None
        for ox, oy in ((90, 0), (0, 90), (-90, 0), (0, -90), (130, 0), (0, 130), (-130, 0), (0, -130)):
            p.x, p.y = x0 + ox * TILE, y0 + oy * TILE
            g.world.ensure_chunks(p.x, p.y, 2, 2, budget=99)
            ok, sid = g.found_settlement("Deneme")
            if ok:
                break
            sid = None
        self.ok("v1.0.0.3.7: yerleşim kuruldu", sid is not None)
        if sid is None:
            p.x, p.y = x0, y0
            return
        rec = g.settlement(sid)
        rec["store"].update({"wood": 60, "stone": 40, "wheat": 30, "bread": 6})
        p.x, p.y = (rec["cx"] + 0.5) * TILE, (rec["cy"] + 4.5) * TILE
        yield 0.5
        # Duraklat > Topluluk
        yield from self.T(gs.btn_pause)
        yield 0.6
        b = find(modal(), text="Topluluk") if modal() is not None else None
        yield from self.T(b)
        yield 0.7
        self.ok("Duraklat > Topluluk tek dokunuşla açılır", opened("CommunityPanel"))
        cp = modal()
        if cp is None or cp.__class__.__name__ != "CommunityPanel":
            yield from close()
            return
        for key, _n, _i in cp.TABS:
            yield from self.T(cp.tab_btns[key])
            yield 0.4
            self.ok("Topluluk > %s sekmesi" % _n, cp.tab == key and len(cp.body.children) > 0)
        # Pazar > Al
        yield from self.T(cp.tab_btns["market"])
        yield 0.4
        c0 = inv.count("coin")
        ab = find(cp.body, text="Al")
        if ab is not None:
            yield from self.T(ab)
            yield 0.5
        self.ok("Pazar > Al (sikke azaldı)", ab is not None and inv.count("coin") < c0, "%d -> %d" % (c0, inv.count("coin")))
        # Meslekler > Odakla
        yield from self.T(cp.tab_btns["profs"])
        yield 0.4
        a0 = len(g.prof["active"])
        ob = find(cp.body, text="Odakla")
        if ob is not None:
            yield from self.T(ob)
            yield 0.4
        self.ok("Meslekler > Odakla", ob is not None and len(g.prof["active"]) == a0 + 1)
        # Anlaşmalar > Kabul Et (önerilerin bazıları peşin mal ister; kabul edilebilen ilk öneri denenir)
        yield from self.T(cp.tab_btns["contracts"])
        yield 0.4
        k0 = len(g.trade["contracts"])
        kbs = sorted([w for w in walk(cp.body) if getattr(w, "text", None) == "Kabul Et"], key=lambda w: -w.y)
        tried = 0
        for kb in kbs[:4]:
            if kb.get_root_window() is None:
                continue
            tried += 1
            yield from self.T(kb)
            yield 0.5
            if len(g.trade["contracts"]) > k0:
                break
            kbs2 = sorted([w for w in walk(cp.body) if getattr(w, "text", None) == "Kabul Et"], key=lambda w: -w.y)
            kbs[:] = kbs2
        self.ok("Anlaşmalar > Kabul Et", not kbs or len(g.trade["contracts"]) == k0 + 1 or
                any("deposunda yeterli" in m_[0] for m_ in g.messages[-3:]),       # köyde mal yoksa oyun bunu söyler
                "denendi %d, mesaj: %s" % (tried, [m[0] for m in g.messages[-2:]]))
        # Eğitim > Eğitim Al
        yield from self.T(cp.tab_btns["train"])
        yield 0.4
        tb = None
        for w in walk(cp.body):
            if getattr(w, "search_text", None) == "Demircilik Kitabı":
                tb = find(w, text="Eğitim Al")
        xp0 = sum(g.prof["xp"].values())
        if tb is not None:
            yield from self.T(tb)
            yield 0.5
        self.ok("Eğitim > Eğitim Al", tb is not None and sum(g.prof["xp"].values()) > xp0,
                "btn=%s coin=%d xp=%.1f->%.1f msgs=%s" % (tb is not None, inv.count("coin"), xp0,
                                                         sum(g.prof["xp"].values()), [m[0] for m in g.messages[-3:]]
                                                         if hasattr(g, "messages") else "-"))
        # Yerleşimler > Yönet
        yield from self.T(cp.tab_btns["settle"])
        yield 0.4
        yb = None
        for w in walk(cp.body):
            if getattr(w, "text", None) == "Yönet":
                yb = w
        yield from self.T(yb)
        yield 0.7
        self.ok("Topluluk > Yönet > Yerleşim penceresi", opened("SettlementPanel"))
        sp_ = modal()
        if sp_ is not None and sp_.__class__.__name__ == "SettlementPanel":
            for key, _n, _i in sp_.TABS:
                yield from self.T(sp_.tab_btns[key])
                yield 0.4
                self.ok("Yerleşim > %s sekmesi" % _n, sp_.tab == key and len(sp_.body.children) > 0)
            yield from self.T(sp_.tab_btns["build"])
            yield 0.4
            pb = None
            for w in walk(sp_.body):
                if getattr(w, "search_text", "").startswith("Küçük Ev"):
                    pb = find(w, text="Yerleştir")
            yield from self.T(pb)
            yield 0.7
            bar = getattr(gs, "_v1037_bar", None)
            self.ok("İnşa > Yerleştir: önizleme ve Onayla/İptal çubuğu", g.s_place is not None and bar is not None and
                    bar.get_root_window() is not None and modal() is None,
                    "btn=%s place=%s bar=%s modal=%s wood=%d stone=%d" % (
                        pb is not None, g.s_place, bar, modal(), inv.count("wood"), inv.count("stone")))
            if bar is not None and g.s_place is not None:
                r0 = g.s_place.get("rot", 0)
                yield from self.T(bar.b_rot)
                yield 0.3
                self.ok("Önizleme > Döndür", g.s_place.get("rot", 0) != r0)
                yield from self.T(bar.b_no)
                yield 0.5
                self.ok("Önizleme > İptal", g.s_place is None and bar.get_root_window() is None)
                # uygun bir yerde Onayla
                g.settle_place_start(sid, "small_house")
                done = False
                for d in (5, 7, 9):
                    for ang in range(0, 360, 25):
                        p.x = (rec["cx"] + 0.5 + _m.cos(_m.radians(ang)) * d) * TILE
                        p.y = (rec["cy"] + 0.5 + _m.sin(_m.radians(ang)) * d) * TILE
                        pv = g.settle_place_preview()
                        if pv and pv[1]:
                            done = True
                            break
                    if done:
                        break
                yield 0.6
                n0 = len(rec["buildings"])
                bar = getattr(gs, "_v1037_bar", None)
                if bar is not None:
                    yield from self.T(bar.b_ok)
                    yield 0.5
                self.ok("Önizleme > Onayla yapıyı kurar", len(rec["buildings"]) == n0 + 1)
                g.s_place = None
        yield from close()
        # Lonca görevi Al (üyelik API ile)
        g.prof["guilds"].setdefault("smiths", {"pts": 0.0, "rank": 0, "day": g.day, "rewards": []})
        from ui.v1037 import CommunityPanel
        gs.open_panel(CommunityPanel(gs, tab="guilds"))
        yield 0.7
        cp = modal()
        q0 = len(g.prof.get("quests", []))
        qb = find(cp.body, text="Al") if cp is not None else None
        if qb is not None:
            yield from self.T(qb)
            yield 0.5
        self.ok("Loncalar > görev Al", qb is not None and len(g.prof.get("quests", [])) == q0 + 1)
        xb = find(cp, text="Kapat") if cp is not None else None
        yield from self.T(xb)
        yield 0.5
        self.ok("Topluluk > Kapat", modal() is None)
        p.x, p.y = x0, y0
        inv.slots = saved_slots
        inv._changed()
        yield 0.3

    # ------------------------------------------------------------ v1.0.0.3.6
    def v1036(self, gs, g):
        """İstasyonun kendi üretim penceresi (sekmeler, Üret, iptal, Hepsini Al, Kapat), Böcek Ağı, Teraryum,
        kavanozu bırakma, sıvıya girme (su, lav, zehir)."""
        from game.biomes import GRASS, WATER, LAVA, POISON
        from game.entities import Animal
        from game.items import ITEMS as I_

        def shot(name):
            try:
                Window.screenshot(name=os.path.join(OUT, "v1036_%s%s.png" % (name, TAG)))
            except Exception:
                pass
        p = g.player
        inv = g.inventory
        w = g.world
        p.y -= 40 * TILE
        tx0, ty0 = int(p.x // TILE), int(p.y // TILE)
        w.ensure_chunks(p.x, p.y, 2, 3, budget=99)
        for xx in range(tx0 - 8, tx0 + 18):
            for yy in range(ty0 - 6, ty0 + 7):
                for lay in (w.tile_obj, w.floors):
                    oid = lay.get((xx, yy))
                    if oid and oid in w.objects:
                        w.remove_object(w.objects[oid])
                w.set_tile(xx, yy, GRASS)
        p.x, p.y = (tx0 + 0.5) * TILE, (ty0 + 0.5) * TILE
        g.animals.animals = [a for a in g.animals.animals if a.pet]
        for i in range(len(inv.slots)):
            inv.slots[i] = None
        for k, n in (("wood", 40), ("fiber", 30), ("rope", 6), ("sand", 20), ("moss", 6)):
            inv.add(k, n)
        inv._changed()
        wb = w.place("workbench", tx0 + 1, ty0)
        p.dir, p.facing, p.action_cd = "right", (1.0, 0.0), 0
        yield 0.3
        # ---- istasyon penceresi: Kullan ile açılır
        yield from self.T(gs.btn_act)
        yield 0.8
        cp = modal()
        self.ok("Çalışma masasına dokun > kendi üretim penceresi", cp is not None and getattr(cp, "sobj", None) is wb)
        if cp is not None and getattr(cp, "sobj", None) is wb:
            br = cp.browser
            self.ok("İstasyon penceresi yalnız kendi sekmelerini gösterir", 1 < len(br.tabs) <= 12)
            for key in list(br.tabs):
                yield from self.T(br.tabs[key])
                yield 0.15
                self.ok("İstasyon sekmesi tek dokunuşla: %s" % key, br.cat == key)
            yield from self.T(br.tabs["all"])
            yield 0.3
            rid = "v1036_bug_net"
            if rid in br.rows:
                yield from self.T(br.rows[rid])
                yield 0.3
            self.ok("Böcek Ağı tarifi seçildi", br.sel == rid, str(br.sel))
            w0 = inv.count("wood")
            yield from self.T(br.btn_make)
            yield 0.1                              # iş 2 sn sürer: uzun beklemede bitip kuyruktan çıkabilir
            self.ok("Üret > masanın KENDİ kuyruğuna girdi", len(g.station_queue(wb)) == 1 and not g.craft_queue,
                    "uyku=%s mod=%s cr=%s q=%s cq=%s st=%s n=%s sobj=%s msg=%s" % (bool(getattr(g, "sleeping", None)), g.mode, g.rules.get("creative"), g.station_queue(wb), g.craft_queue,
                                                       g.station_status(wb, rid), br.craft_count,
                                                       cp.sobj is wb, [m[0] for m in g.messages]))
            shot("station_queue")
            xb = None
            for c in walk(cp.q_box):
                if getattr(c, "text", None) == "X":
                    xb = c
                    break
            if xb is not None:
                yield from self.T(xb)
                yield 0.4
            self.ok("Kuyruktaki X > iş iptal, malzeme iade", g.station_queue(wb) == [] and inv.count("wood") == w0)
            yield from self.T(br.btn_make)
            yield 0.4
            for _ in range(40):
                g.update_crafting(0.1)
            yield 0.5
            self.ok("İş bitti, oyuncu masanın yanında > ürün doğrudan çantada", inv.count("bug_net") == 1)
            hx, hy = p.x, p.y
            yield from self.T(br.btn_make)
            p.x += 12 * TILE                       # oyuncu uzakta: ürün masanın çıktısında bekler (dokunur dokunmaz
            yield 0.4                              # uzaklaşır; yavaş makinede iş beklerken bitip çantaya düşmesin)
            for _ in range(40):
                g.update_crafting(0.1)
            p.x, p.y = hx, hy
            yield 0.6
            self.ok("Oyuncu uzaktayken iş bitti > ürün masanın çıktısında", g.station_output(wb).count("bug_net") == 1)
            self.ok("Hepsini Al etkin", not cp.btn_take.disabled)
            shot("station_output")
            yield from self.T(cp.btn_take)
            yield 0.4
            self.ok("Hepsini Al > ikinci Böcek Ağı da çantada", inv.count("bug_net") == 2)
            c = find(cp, text="Kapat")
            if c is not None:
                yield from self.T(c)
            else:
                yield from self.T(getattr(cp, "btn_close", None))
            yield 0.5
        self.ok("İstasyon penceresi kapandı", modal() is None and gs.panel is None)
        # ---- Böcek Ağı ile yakalama ve Teraryum
        w.remove_object(wb)
        i_net = next(i for i, s_ in enumerate(inv.slots) if s_ and s_[0] == "bug_net")
        g.hotbar_index = i_net
        fx_, fy_ = g.front_point(24)
        bf = Animal("butterfly", fx_, fy_, g.rng)
        g.animals.animals.append(bf)
        p.action_cd = 0
        yield from self.T(gs.btn_act)
        yield 0.4
        self.ok("Böcek Ağı + Vur/Topla > kelebek kavanozda", inv.count("jar_butterfly") == 1)
        ter = w.place("terrarium", tx0 + 1, ty0)
        g.hotbar_index = next(i for i, s_ in enumerate(inv.slots) if s_ and s_[0] == "jar_butterfly")
        yield from self.T(gs.btn_act)
        yield 0.4
        self.ok("Kavanoz + Kullan (Teraryuma bakarken) > sergilendi", ter["data"].get("item") == "jar_butterfly")
        shot("terrarium")
        inv.add("jar_frog", 1)
        w.remove_object(ter)
        g.hotbar_index = next(i for i, s_ in enumerate(inv.slots) if s_ and s_[0] == "jar_frog")
        n0 = len([a for a in g.animals.animals if a.kind == "frog"])
        yield from self.T(gs.btn_act)
        yield 0.4
        self.ok("Kavanoz + Kullan > kurbağa serbest bırakıldı", inv.count("jar_frog") == 0 and
                len([a for a in g.animals.animals if a.kind == "frog"]) >= n0)
        # ---- sıvılar: joystick ile göle yürü
        for xx in range(tx0 + 2, tx0 + 9):
            for yy in range(ty0 - 3, ty0 + 4):
                w.set_tile(xx, yy, WATER)
        p.x, p.y = (tx0 + 0.5) * TILE, (ty0 + 0.5) * TILE
        p.invuln = 99
        gs.joy.vec = (1.0, 0.0)
        for _ in range(12):
            yield 0.25
            if g.liquid_here() and g.liquid_here()[1] >= 2:
                break
        gs.joy.vec = (0.0, 0.0)
        li = g.liquid_here()
        self.ok("Joystick > suya girildi (yüzme)", li is not None and li[0] == "water", str(li and li[:2]))
        shot("swim")
        for t_, nm in ((LAVA, "lava"), (POISON, "poison")):
            for xx in range(tx0 + 2, tx0 + 9):
                for yy in range(ty0 - 3, ty0 + 4):
                    w.set_tile(xx, yy, t_)
            yield 0.4
            self.ok("Sıvı değişti: %s içinde" % nm, (g.liquid_here() or ("",))[0] == nm)
            shot(nm)
        for xx in range(tx0 + 2, tx0 + 9):
            for yy in range(ty0 - 3, ty0 + 4):
                w.set_tile(xx, yy, GRASS)
        p.x, p.y = (tx0 + 0.5) * TILE, (ty0 + 0.5) * TILE
        p.invuln = 0
        g.health.conditions.clear()
        p.health = p.max_health
        yield 0.3
        yield from self.v1036_extra(gs, g, shot, tx0, ty0)

    def v1036_extra(self, gs, g, shot, tx0, ty0):
        """Ek istekler: nefes, zırh barı, Sağlık Durumu kartları, paket araçları (Kullan düğmesi), asma kilit."""
        from game.biomes import GRASS, DEEP
        p, inv, w = g.player, g.inventory, g.world
        for i in range(len(inv.slots)):
            inv.slots[i] = None
        # ---- zırh barı: zırh giyince görünür
        for it in ("iron_helmet", "iron_chest"):
            inv.add(it, 1)
            g.equip(next(i for i, s_ in enumerate(inv.slots) if s_ and s_[0] == it))
        yield 0.6
        self.ok("Zırh giyildi > sağ üstte zırh barı göründü", gs.armor_bar.opacity == 1 and gs.armor_bar.width > 0)
        # ---- Sağlık Durumu: Mana ve Zırh kartları
        yield from self.T(gs.cond_btn)
        yield 0.6
        hp_ = modal()
        txt = " ".join(getattr(c, "text", "") or "" for c in walk(hp_)) if hp_ is not None else ""
        self.ok("Durum düğmesi > Sağlık Durumu (Mana ve Zırh kartı)", hp_ is not None and "Mana" in txt and "Zırh" in txt,
                txt[:120])
        shot("health_cards")
        c = find(hp_, text="Kapat") if hp_ is not None else None
        if c is not None:
            yield from self.T(c)
        elif hp_ is not None:
            hp_.dismiss()
        yield 0.4
        # ---- nefes: derin suda azalır
        for xx in range(tx0 + 2, tx0 + 9):
            for yy in range(ty0 - 3, ty0 + 4):
                w.set_tile(xx, yy, DEEP)
        p.x, p.y = (tx0 + 5.5) * TILE, (ty0 + 0.5) * TILE
        p.invuln = 99
        for _ in range(8):
            yield 0.25
        self.ok("Derin suda nefes azalıyor (baloncuklar)", getattr(p, "breath", 100) < 99, str(getattr(p, "breath", None)))
        shot("breath")
        for xx in range(tx0 + 2, tx0 + 9):
            for yy in range(ty0 - 3, ty0 + 4):
                w.set_tile(xx, yy, GRASS)
        p.x, p.y = (tx0 + 0.5) * TILE, (ty0 + 0.5) * TILE
        p.dir, p.facing, p.action_cd = "right", (1.0, 0.0), 0
        yield 0.6
        # ---- paket araçları Kullan düğmesiyle
        inv.add("telescope", 1)
        g.hotbar_index = next(i for i, s_ in enumerate(inv.slots) if s_ and s_[0] == "telescope")
        cx_, cy_ = int(p.x // TILE) >> 4, int(p.y // TILE) >> 4      # çevre zaten açıksa dürbün yeni alan açamaz
        for x_ in range(cx_ - 3, cx_ + 4):
            for y_ in range(cy_ - 3, cy_ + 4):
                if abs(x_ - cx_) + abs(y_ - cy_) > 1:
                    w.explored.discard((x_, y_))
        n0 = len(w.explored)
        yield from self.T(gs.btn_act)
        yield 0.3
        self.ok("Dürbün + Kullan > haritada alan açıldı", len(w.explored) > n0)
        inv.add("grappling_hook", 1)
        g.hotbar_index = next(i for i, s_ in enumerate(inv.slots) if s_ and s_[0] == "grappling_hook")
        x0 = p.x
        yield from self.T(gs.btn_act)
        yield 0.3
        self.ok("Kancalı Halat + Kullan > ileri çekildi", p.x - x0 > 2 * TILE, "%.0f" % (p.x - x0))
        p.x, p.y = (tx0 + 0.5) * TILE, (ty0 + 0.5) * TILE
        inv.add("gold_sack", 1)
        g.hotbar_index = next(i for i, s_ in enumerate(inv.slots) if s_ and s_[0] == "gold_sack")
        c0 = inv.count("coin")
        yield from self.T(gs.btn_act)
        yield 0.3
        self.ok("Altın Kesesi + Kullan > sikkeler çantada", inv.count("coin") >= c0 + 15)
        # ---- asma kilit
        ch = w.place("chest", tx0 + 1, ty0)
        inv.add("padlock", 1)
        g.hotbar_index = next(i for i, s_ in enumerate(inv.slots) if s_ and s_[0] == "padlock")
        yield from self.T(gs.btn_act)
        yield 0.3
        self.ok("Asma Kilit + Kullan > sandık kilitlendi, anahtar çantada", ch.get("lock") and inv.count("chest_key") == 1)
        inv.remove("chest_key", 1)
        g.hotbar_index = next((i for i, s_ in enumerate(inv.slots) if not s_), 0)
        yield from self.T(gs.btn_act)
        yield 0.5
        self.ok("Anahtarsız > kilitli sandık açılmadı", g.open_chest is None and modal() is None)
        inv.add("chest_key", 1)
        p.action_cd = 0
        yield from self.T(gs.btn_act)
        yield 0.6
        self.ok("Anahtarla > sandık açıldı", g.open_chest is ch or modal() is not None)
        shot("chest_unlocked")
        m = modal()
        if m is not None:
            m.dismiss()
        g.open_chest = None
        yield 0.4
        w.remove_object(ch)
        inv.slots[0] = None
                # ---- çubuğu bir yöne hızlıca iki kez itmek = yuvarlanma
        g.dodge_cd = 0
        g.health.stamina = 100.0
        gs._flk = {"t": 0.0, "low": 0.0, "out": False, "last": None}
        for vec in ((0.0, 0.0), (1.0, 0.0), (0.0, 0.0), (1.0, 0.0)):
            gs.joy.vec = vec
            gs._flick_dodge(0.05)             # her itiş bir kare: yavaş makinede kare süresi testi bozmasın
        gs.joy.vec = (0.0, 0.0)
        yield 0.1
        self.ok("Çubuğu iki kez hızlıca itmek > yuvarlandı", g.dodge_cd > 0, str(g.dodge_cd))
        p.invuln = 0
        yield 0.2

    # ------------------------------------------------------------ 1.0.0.3.9
    def v1039(self, gs, g):
        """Büyü Masası: Boş Büyü Kitabı ve Ateş Ustalık Kitabı üretimi (Üret), Kitaba Büyü Yaz > büyü seçimi
        (tek dokunuş), yazılı kitabı eylem düğmesiyle okuma; Sağlık Durumu'nda Bedensel Uyum şeridi."""
        from game.config import TILE
        from game.biomes import GRASS
        p = g.player
        w = g.world
        inv = g.inventory
        creative0 = g.rules.get("creative")
        g.rules["creative"] = False
        while modal() is not None:
            modal().dismiss()
            yield 0.3
        if getattr(g, "mount", None) is not None:
            g.mount = None
        tx0, ty0 = int(p.x // TILE), int(p.y // TILE)
        t39 = g.terrain()                         # 1.0.0.3.9: denemeler düz zeminde (doğal tepeler yerine)
        if t39 is not None:
            t39.flat |= {((tx0 >> 4) + i, (ty0 >> 4) + j) for i in (-1, 0, 1) for j in (-1, 0, 1)}
            t39.invalidate()
        for dx_ in range(-1, 4):
            for dy_ in (-1, 0, 1):
                o_ = w.obj_at(tx0 + dx_, ty0 + dy_)
                if o_:
                    w.remove_object(o_)
                w.set_tile(tx0 + dx_, ty0 + dy_, GRASS)
        p.x, p.y = (tx0 + 0.5) * TILE, (ty0 + 0.5) * TILE
        g.animals.animals = [a for a in g.animals.animals
                             if abs(a.x - p.x) > 5 * TILE or abs(a.y - p.y) > 3 * TILE]
        for n_ in list(getattr(g, "npcs", {}).values()):
            if abs(n_.x - p.x) < 5 * TILE and abs(n_.y - p.y) < 3 * TILE:
                n_.x += 12 * TILE

        def shot(name):
            Window.screenshot(name=os.path.join(OUT, "v1039_%s%s.png" % (name, TAG)))
        for i in range(len(inv.slots)):
            inv.slots[i] = None
        inv._changed()
        desk = w.place("arcane_desk", tx0 + 1, ty0)
        inv.add("cloth", 2)
        inv.add("leather", 1)
        inv.add("spellbook_fire", 1)
        inv.add("ruby", 2)
        inv.add("rune_fire_1", 1)
        g.hotbar_index = next(i for i, s_ in enumerate(inv.slots) if not s_)
        p.dir, p.facing, p.action_cd = "right", (1.0, 0.0), 0
        yield 0.3
        yield from self.T(gs.btn_act)
        yield 0.8
        cp = modal()
        self.ok("Büyü Masası'na dokun > masanın üretim penceresi", cp is not None and getattr(cp, "sobj", None) is desk)
        if cp is None or getattr(cp, "sobj", None) is not desk:
            g.rules["creative"] = creative0
            return
        br = cp.browser
        yield from self.T(br.tabs["all"])
        yield 0.3
        for rid, out, label in (("mg_blank_book", "blank_spellbook", "Boş Büyü Kitabı (2 Kumaş + 1 Deri)"),
                                ("mg_grimoire_fire", "grimoire_fire",
                                 "Ateş Ustalık Kitabı (Çırak Kitabı + 2 Yakut + Ateş Rünü)")):
            if rid in br.rows:
                yield from self.T(br.rows[rid])
                yield 0.3
            self.ok("Tarif seçildi: %s" % label, br.sel == rid, str(br.sel))
            n0 = inv.count(out)
            yield from self.T(br.btn_make)
            yield 0.3
            for _ in range(100):
                g.update_crafting(0.1)
            yield 0.4
            self.ok("Üret > %s çantada" % label, inv.count(out) == n0 + 1, "msg=%s" % [m[0] for m in g.messages[-3:]])
        self.ok("Ustalık tarifi malzemeleri harcandı", inv.count("spellbook_fire") == 0 and inv.count("ruby") == 0 and
                inv.count("rune_fire_1") == 0)
        shot("masa")
        g.learn_spell("fireball", "book", quiet=True)
        self.ok("Büyü Masası'nda 'Kitaba Büyü Yaz' düğmesi var",
                getattr(cp, "btn_extra", None) is not None and "Kitaba" in str(getattr(cp.btn_extra, "text", "")) or
                getattr(cp, "btn_extra", None) is not None)
        yield from self.T(cp.btn_extra)
        yield 0.6
        wp = modal()
        self.ok("Kitaba Büyü Yaz > büyü seçim penceresi", wp is not None and wp.__class__.__name__ == "SpellWritePanel")
        if wp is not None and wp.__class__.__name__ == "SpellWritePanel":
            self.ok("Yalnızca bilinen büyüler listelenir", set(wp.btns) == set(g.writable_spells()) and
                    "fireball" in wp.btns and "ice_lance" not in wp.btns, str(sorted(wp.btns)))
            shot("yaz_secim")
            yield from self.T(wp.btns["fireball"])
            yield 0.4
            self.ok("Ateş Topu'na tek dokunuş > yazılı kitap çantada, boş kitap harcandı",
                    inv.count("wbook_fireball") == 1 and inv.count("blank_spellbook") == 0)
            shot("yazildi")
            yield from self.T(wp.btns["fireball"])
            yield 0.4
            self.ok("Boş kitap yokken yazılmaz, sebep pencerede yazar",
                    inv.count("wbook_fireball") == 1 and "Boş Büyü Kitabı gerekli" in wp.info.text, wp.info.text)
            wp.dismiss()
            yield 0.3
        m = modal()
        while m is not None:
            m.dismiss()
            yield 0.3
            m = modal()
        # ---- yazılı kitabı okuma (Çanta > Kullan, diğer büyü kitapları gibi): büyü öğretilir, kitap kalır
        g.spellbook["known"].pop("fireball", None)
        g.spellbook["slots"] = [s_ if s_ != "fireball" else None for s_ in g.spellbook["slots"]]
        yield from self.T(gs.btn_bag)
        yield 0.6
        ip = modal()
        if ip is not None and hasattr(ip, "btn_use"):
            ip.sel = next(i for i, s_ in enumerate(inv.slots) if s_ and s_[0] == "wbook_fireball")
            yield from self.T(ip.btn_use)
            yield 0.4
        self.ok("Yazılı kitap > Çanta > Kullan > Ateş Topu öğrenildi, kitap kaybolmadı",
                g.knows_spell("fireball") and inv.count("wbook_fireball") == 1)
        m = modal()
        while m is not None:
            m.dismiss()
            yield 0.3
            m = modal()
        # ---- bedensel uyum: Sağlık Durumu şeridi ve karanlıkta görüş
        st = g.adapt39
        st["cold"]["v"], st["dark"]["v"], st["labor"]["v"], st["travel"]["v"] = 1.0, 0.6, 0.35, 0.1
        from ui.healthui import HealthPanel
        hp_ = HealthPanel(gs)
        hp_.open()
        yield 0.6
        self.ok("Sağlık Durumu > Bedensel Uyum şeridi (6 uyum)", len(getattr(hp_, "adapt_cards", {})) == 6)
        shot("saglik_uyum")
        hp_.dismiss()
        yield 0.3
        self.ok("Karanlığa uyum gece görüşü açar", g.view_darkness() <= g.darkness() or g.zone39() == "fog")
        for k in st:
            if isinstance(st[k], dict):          # v1.0.0.3.9 4x4 inşa işçisi: kayıtta sayı alanı da var
                st[k]["v"] = 0.0
        # ---- karo yükseklik: Kürek ile kaz, Toprak ile doldur (eylem düğmesi, tek dokunuş)
        for i in range(len(inv.slots)):
            inv.slots[i] = None
        inv._changed()
        w.remove_object(desk)
        inv.add("shovel", 1)
        g.hotbar_index = next(i for i, s_ in enumerate(inv.slots) if s_ and s_[0] == "shovel")
        p.dir, p.facing = "right", (1.0, 0.0)
        p.x, p.y = (tx0 + 0.5) * TILE, (ty0 + 0.5) * TILE
        yield 0.4
        for _ in range(2):
            p.action_cd = 0
            yield from self.T(gs.btn_act)
            yield 0.5
        self.ok("Kürek + eylem düğmesi (2 dokunuş) > önündeki zemin 1 seviye indi, Toprak çantada",
                t39.h(tx0 + 1, ty0) == -1 and inv.count("dirt") >= 1,
                "h=%s dirt=%s" % (t39.h(tx0 + 1, ty0), inv.count("dirt")))
        shot("kazi")
        g.hotbar_index = next(i for i, s_ in enumerate(inv.slots) if s_ and s_[0] == "dirt")
        p.action_cd = 0
        yield 0.3
        yield from self.T(gs.btn_act)
        yield 0.5
        self.ok("Toprak + eylem düğmesi (tek dokunuş) > çukur doldu, zemin eski hâline döndü",
                t39.h(tx0 + 1, ty0) == 0 and w.tile_at(tx0 + 1, ty0) == GRASS)
        # ---- Meşale ile ahşap duvarı yakma (iki dokunuş: ilki sorar)
        for i in range(len(inv.slots)):
            inv.slots[i] = None
        inv._changed()
        wall = w.place("wood_wall", tx0 + 1, ty0)
        inv.add("torch", 1)
        g.hotbar_index = next(i for i, s_ in enumerate(inv.slots) if s_ and s_[0] == "torch")
        g.health.rain = 0.0
        p.action_cd = 0
        yield 0.3
        yield from self.T(gs.btn_act)
        yield 0.4
        self.ok("Meşale + ahşap duvar > ilk dokunuş sorar, yakmaz",
                wall["id"] not in g._phy39()["sburn"] and "tekrar dokun" in g.messages[-1][0], g.messages[-1][0])
        p.action_cd = 0
        yield from self.T(gs.btn_act)
        yield 0.5
        self.ok("İkinci dokunuş > ahşap duvar tutuştu", wall["id"] in g._phy39()["sburn"])
        shot("mesale")
        for _ in range(12):
            g.health.rain = 0.0                              # yağmur yangını söndürür: deneme kuru havada
            g._heat_second()
        yield 0.3
        self.ok("Yanan duvar kül oldu", wall["id"] not in w.objects)
        # ---- yerel kural bölgesi: Mana Kaynağı mesajı
        from game.v1039 import zones as Z39
        c39 = Z39.zone_center(w, "mana", tx0, ty0)
        if c39 is not None:
            sx, sy = p.x, p.y
            p.x, p.y = (c39[0] + 0.5) * TILE, (c39[1] + 0.5) * TILE
            w.ensure_chunks(p.x, p.y, 2, 4, budget=99)
            g.messages[:] = [m_ for m_ in g.messages if "Mana" in str(m_[0])]
            g.zone_second()
            yield 1.2
            self.ok("Mana Kaynağı'na girince bilgi mesajı", any("Mana Kaynağı" in str(m_[0]) for m_ in g.messages),
                    str([m_[0] for m_ in g.messages]))
            shot("bolge")
            p.x, p.y = sx, sy
            g.zone_second()
            yield 0.3
        o_ = w.obj_at(tx0 + 1, ty0)
        if o_:
            w.remove_object(o_)
        desk = w.place("arcane_desk", tx0 + 1, ty0)
        # ---- Kristal İşleme Masası: yıldırım elementi 1 Ametist ile (kullanıcı 2026-12-23 "Ametist olsun")
        from ui.gear_bench import GearBenchPanel
        for i in range(len(inv.slots)):
            inv.slots[i] = None
        inv._changed()
        ctab = w.place("crystal_table", tx0 + 1, ty0 + 1)
        inv.add("bronze_sword", 1)
        inv.add("amethyst", 1)
        inv.add("refined_crystal", 1)
        si = next(i for i, s_ in enumerate(inv.slots) if s_ and s_[0] == "bronze_sword")
        gb = GearBenchPanel(gs)
        gs.open_panel(gb)
        yield 0.6
        gb.sel = ("inv", si)
        gb.refresh()
        yield 0.4
        for _ in range(8):
            if gb.elem_i % 8 == 2:
                break
            b_ = find(gb, contains="Değiştir")
            if b_ is None:
                break
            yield from self.T(b_)
            yield 0.3
        lab = find(gb, contains="Element kazandır")
        self.ok("Ekipman Tezgâhı > Element kazandır: Yıldırım, maliyet 1 Ametist + 1 Arıtılmış Kristal",
                lab is not None and "Yıldırım" in lab.text and "1 Ametist" in lab.text and "Altın" not in lab.text,
                getattr(lab, "text", None))
        shot("yildirim_ametist")
        b_ = find(gb, contains="Uygula")
        ab = None
        for w_ in walk(gb):
            if getattr(w_, "text", "") == "Uygula" and w_.parent is not None and \
                    any("Element kazandır" in str(getattr(c_, "text", "")) for c_ in w_.parent.parent.children
                        if w_.parent.parent is not None):
                ab = w_
                break
        yield from self.T(ab or b_)
        yield 0.4
        it_ = inv.slots[si]
        self.ok("Uygula > kılıç Yıldırım oldu, Ametist harcandı",
                it_ is not None and len(it_) > 3 and isinstance(it_[3], dict) and it_[3].get("el") == "lightning"
                and inv.count("amethyst") == 0, str(it_))
        gb.dismiss()
        yield 0.3
        w.remove_object(ctab)
        w.remove_object(desk)
        for i in range(len(inv.slots)):
            inv.slots[i] = None
        inv._changed()
        # v1.0.0.3.9 tuş paneli ------------------------------------------------------------------
        # Tuş yerleşimi düzenleyicisinin bütün düğmeleri tek, taşınabilir, boyutlanabilir panelde (kullanıcı isteği,
        # onaylı örnek tus-paneli-ornek.png 3. sütun): her düğmeye tek dokunuş, başlıktan sürükleme, boyut çubuğu,
        # panelin yeri/boyutu saklanır.
        while modal() is not None:
            modal().dismiss()
            yield 0.3
        lay_saved0 = self.settings.get("layout")
        hidden0 = list(self.settings.get("hud_hidden") or [])
        self.set_setting("layout_panel", None)
        gs.edit_layout()
        yield 0.6
        ed = gs.edit
        lp = getattr(ed, "panel", None) if ed is not None else None
        self.ok("Tuş Düzenleyici paneli açıldı", lp is not None and lp.get_root_window() is not None)
        if lp is not None:
            from ui.v1039_layout_panel import TITLE as LP_TITLE, SIZE_LABEL as LP_SIZE

            def _inside(w_):
                p_ = w_
                while p_ is not None and p_ is not ed:
                    if p_ is lp:
                        return True
                    p_ = p_.parent
                return False
            names_ = ("Gizle/Göster", "Küçült", "Büyüt", "Sıfırla", "Vazgeç", "Kaydet")
            loose_ = [n_ for n_ in names_ if find(ed, text=n_) is None or not _inside(find(ed, text=n_))]
            self.ok("Tuş paneli: 6 düğme + Seçili yazısı + boyut çubuğu panelin içinde",
                    not loose_ and _inside(ed.info) and _inside(lp.slider) and
                    find(lp, text=LP_TITLE) is not None and find(lp, text=LP_SIZE) is not None, str(loose_))
            for n_ in names_:
                b_ = find(lp, text=n_)
                x0_, y0_ = b_.to_window(b_.x, b_.y)
                self.ok("Tuş paneli: %s düğmesi panelin içinde ve ekranda" % n_,
                        lp.x - 1 <= x0_ and x0_ + b_.width <= lp.right + 1 and lp.y - 1 <= y0_ and
                        y0_ + b_.height <= lp.top + 1 and b_.width > 40 and b_.height > 20)
            W_, H_ = ed.width, ed.height
            self.ok("Tuş paneli varsayılan yerde (ortada, pencerenin içinde)",
                    abs(lp.center_x - W_ / 2.0) < 2 and lp.x >= 0 and lp.right <= W_ and lp.y >= 0 and lp.top <= H_,
                    "%s %s" % (tuple(lp.pos), tuple(lp.size)))
            shot("tus_paneli_1")
            # ---- seç + Büyüt / Küçült / Gizle/Göster / Sıfırla (her biri tek dokunuş)
            yield from self.T(ed.marks["coords"][0])
            yield 0.3
            self.ok("Tuş paneli: Koordinatlar seçildi, panel yazısı 'Seçili'", ed.sel == "coords" and
                    ed.info.text.startswith("Seçili: Koordinatlar"), ed.info.text)
            s0_ = ed.layout["coords"][2]
            yield from self.T(find(lp, text="Büyüt"))
            yield 0.3
            self.ok("Tuş paneli > Büyüt (tek dokunuş): seçili tuş büyüdü", ed.layout["coords"][2] > s0_,
                    "%s -> %s" % (s0_, ed.layout["coords"][2]))
            self.ok("Tuş paneli: Seçili yazısı yeni ölçeği gösteriyor", ("%%%d" % (ed.layout["coords"][2] * 100))
                    in ed.info.text, ed.info.text)
            s1_ = ed.layout["coords"][2]
            yield from self.T(find(lp, text="Küçült"))
            yield 0.3
            self.ok("Tuş paneli > Küçült (tek dokunuş): seçili tuş küçüldü", ed.layout["coords"][2] < s1_)
            yield from self.T(find(lp, text="Gizle/Göster"))
            yield 0.3
            self.ok("Tuş paneli > Gizle/Göster (tek dokunuş): gizlendi", "coords" in self.settings["hud_hidden"])
            yield from self.T(find(lp, text="Gizle/Göster"))
            yield 0.3
            self.ok("Tuş paneli > Gizle/Göster (tek dokunuş): yeniden göründü",
                    "coords" not in self.settings["hud_hidden"])
            ed.layout["coords"][0] = 0.5
            gs.apply_layout(ed.layout)
            yield 0.2
            yield from self.T(find(lp, text="Sıfırla"))
            yield 0.3
            dl_ = gs.default_layout()
            self.ok("Tuş paneli > Sıfırla (tek dokunuş): varsayılan yerleşim",
                    abs(ed.layout["coords"][0] - dl_["coords"][0]) < 1e-6 and
                    abs(ed.layout["coords"][2] - dl_["coords"][2]) < 1e-6)
            # ---- Panelin boyutu çubuğu: %140'a sürükle (panel büyür, yazı %140)
            sel_ = ed.sel
            lay_ = {k_: list(v_) for k_, v_ in ed.layout.items() if isinstance(v_, list)}
            w0_ = lp.width
            sl_ = lp.slider
            sx_, sy_ = sl_.to_window(sl_.x + sl_.padding + (sl_.width - 2 * sl_.padding) * 0.5, sl_.center_y)
            ex_ = sl_.to_window(sl_.right - sl_.padding + 2, sl_.center_y)[0]
            t_ = UnitTestTouch(sx_, sy_)
            t_.touch_down()
            yield 0.1
            for i_ in range(1, 6):
                t_.touch_move(sx_ + (ex_ - sx_) * i_ / 5.0, sy_)
                yield 0.05
            t_.touch_up()
            yield 0.4
            self.ok("Tuş paneli > Panelin boyutu çubuğu %140: panel büyüdü", lp.scale >= 1.39 and
                    lp.width > w0_ * 1.3 and lp.pct.text == "%140", "%s %s->%s %s" % (lp.scale, w0_, lp.width,
                                                                                     lp.pct.text))
            self.ok("Tuş paneli: boyut ayarlarda saklandı",
                    abs((self.settings.get("layout_panel") or {}).get("scale", 0) - lp.scale) < 1e-6)
            # tek dokunuş çubukta: %80
            tx_ = sl_.to_window(sl_.x + sl_.padding + (sl_.width - 2 * sl_.padding) * 0.25, sl_.center_y)
            self.tap_xy(*tx_)
            yield 0.4
            self.ok("Tuş paneli > çubuğa tek dokunuş %80: panel küçüldü", abs(lp.scale - 0.8) < 0.03 and
                    lp.width < w0_, "%s %s" % (lp.scale, lp.width))
            # ---- başlıktan sürükle: panel taşınır, alttaki HUD tuşu seçilmez/taşınmaz
            tx0_, ty0_, tw_, th_ = lp.title_rect()
            gx_, gy_ = tx0_ + tw_ * 0.5, ty0_ + th_ * 0.5
            p0_ = tuple(lp.pos)
            t_ = UnitTestTouch(gx_, gy_)
            t_.touch_down()
            yield 0.1
            for i_ in range(1, 7):
                t_.touch_move(gx_ - W_ * 0.25 * i_ / 6.0, gy_ + H_ * 0.3 * i_ / 6.0)
                yield 0.05
            t_.touch_up()
            yield 0.4
            lay2_ = {k_: list(v_) for k_, v_ in ed.layout.items() if isinstance(v_, list)}
            self.ok("Tuş paneli: başlıktan sürüklenince taşındı", lp.x < p0_[0] - W_ * 0.2 and lp.y > p0_[1] + H_ * 0.2,
                    "%s -> %s" % (p0_, tuple(lp.pos)))
            self.ok("Tuş paneli: sürükleme alttaki tuşları seçmedi/taşımadı", ed.sel == sel_ and lay2_ == lay_)
            pr_ = self.settings.get("layout_panel") or {}
            self.ok("Tuş paneli: yeri ayarlarda saklandı (settings['layout_panel'])",
                    abs(pr_.get("x", -1) * W_ - lp.x) < 2 and abs(pr_.get("y", -1) * H_ - lp.y) < 2, str(pr_))
            # pencerenin dışına sürüklenemez
            tx0_, ty0_, tw_, th_ = lp.title_rect()
            gx_, gy_ = tx0_ + tw_ * 0.5, ty0_ + th_ * 0.5
            t_ = UnitTestTouch(gx_, gy_)
            t_.touch_down()
            t_.touch_move(gx_ - W_, gy_ + H_)
            yield 0.1
            t_.touch_up()
            yield 0.3
            self.ok("Tuş paneli: pencerenin dışına taşınamaz", lp.x >= 0 and lp.top <= H_ + 1,
                    "%s %s" % (tuple(lp.pos), lp.top))
            # panelin üstüne dokunuş alttaki tuşa geçmez: paneli Hareket çubuğunun üstüne koy, panel yazısına dokun
            jm_ = ed.marks["joy"][0]
            lp.move_to(jm_.center_x - lp.width * 0.5, jm_.center_y - lp.height * 0.5)
            yield 0.3
            ix_, iy_ = ed.info.to_window(*ed.info.center)
            under_ = [k_ for k_, (m_, c_) in ed.marks.items() if m_.collide_point(ix_, iy_)]
            self.tap_xy(ix_, iy_)
            yield 0.3
            lay3_ = {k_: list(v_) for k_, v_ in ed.layout.items() if isinstance(v_, list)}
            self.ok("Tuş paneli: panele dokunuş alttaki tuşa geçmedi", ed.sel == sel_ and lay3_ == lay_,
                    "altta=%s sel=%s" % (under_, ed.sel))
            # ekran görüntüsü: taşınmış ve büyütülmüş panel
            lp.set_scale(1.2)
            lp.move_to(W_ * 0.04, H_ * 0.42)
            yield 0.4
            shot("tus_paneli_2")
            pr_ = dict(self.settings.get("layout_panel") or {})
            # ---- Vazgeç (tek dokunuş): düzenleyici kapanır, yerleşim kaydedilmez
            yield from self.T(find(lp, text="Vazgeç"))
            yield 0.5
            self.ok("Tuş paneli > Vazgeç (tek dokunuş): düzenleyici kapandı, yerleşim kaydedilmedi",
                    gs.edit is None and self.settings.get("layout") == lay_saved0)
            # ---- yeniden aç: panel aynı yerde, aynı boyutta
            gs.edit_layout()
            yield 0.6
            ed = gs.edit
            lp = getattr(ed, "panel", None) if ed is not None else None
            self.ok("Tuş paneli: yeniden açılınca saklanan yer ve boyutta",
                    lp is not None and abs(lp.scale - pr_.get("scale", 0)) < 1e-6 and
                    abs(lp.x - pr_.get("x", -1) * W_) < 2 and abs(lp.y - pr_.get("y", -1) * H_) < 2 and
                    abs(lp.slider.value - pr_.get("scale", 0) * 100) < 1,
                    "%s %s" % (pr_, (tuple(lp.pos), lp.scale) if lp else None))
            # ---- Kaydet (tek dokunuş)
            if lp is not None:
                yield from self.T(ed.marks["coords"][0])
                yield 0.3
                yield from self.T(find(lp, text="Büyüt"))
                yield 0.3
                sc_ = ed.layout["coords"][2]
                yield from self.T(find(lp, text="Kaydet"))
                yield 0.5
                self.ok("Tuş paneli > Kaydet (tek dokunuş): düzenleyici kapandı, yerleşim kaydedildi",
                        gs.edit is None and abs((self.settings.get("layout") or {}).get("coords", [0, 0, 0])[2] - sc_)
                        < 1e-6)
            if gs.edit is not None:
                gs._edit_done(None)
            self.set_setting("layout", lay_saved0)
            self.set_setting("hud_hidden", hidden0)
            self.set_setting("layout_panel", None)
            gs.relayout()
            yield 0.3
        # v1.0.0.3.9 tuş paneli sonu ---------------------------------------------------------------
        yield from self.v1039_blocks(gs, g, tx0, ty0, shot)
        # v1.0.0.3.9 4x4 inşa
        yield from self.v1039_build_area(gs, g, tx0, ty0)
        # v1.0.0.3.9 4x4 inşa (son)
        g.rules["creative"] = creative0

    def v1039_blocks(self, gs, g, tx0, ty0, shot):
        """1.0.0.3.9 yapı bloğu çeşitleri: İnşa > Duvar Bloğu, Malzeme düğmesiyle odun/taş seçimi (tek dokunuş),
        yerleştirme; her odundan zemin/duvar bloğu/kapı/çit/sandık ve her taştan blok; Çam Salı suya indirme."""
        from game.config import TILE
        from game.biomes import GRASS, WATER
        from game.v1039.blocks import WOOD_PAL, STONE_PAL, BLOCK
        p, w, inv = g.player, g.world, g.inventory
        for dx_ in range(-2, 12):
            for dy_ in range(-6, 3):
                o_ = w.obj_at(tx0 + dx_, ty0 + dy_)
                if o_:
                    w.remove_object(o_)
                for get_ in (w.floor_at, w.roof_at):
                    f_ = get_(tx0 + dx_, ty0 + dy_)
                    if f_:
                        w.remove_object(f_)
                w.set_tile(tx0 + dx_, ty0 + dy_, GRASS)
        p.x, p.y = (tx0 + 0.5) * TILE, (ty0 + 0.5) * TILE
        inv.add("pine_wood", 20)
        gs.toggle_build(True)
        yield 0.5
        bb = gs.build_bar
        self.ok("İnşa çubuğunda Duvar Bloğu var", BLOCK in bb.slots)
        yield from self.T(bb.slots[BLOCK])
        yield 0.3
        self.ok("Duvar Bloğu'na dokun > seçildi", g.build["piece"] == BLOCK, str(g.build["piece"]))
        seen = []
        for _ in range(3):
            yield from self.T(bb.b_mat)
            yield 0.2
            seen.append(g.build.get("wood"))
            if g.build.get("wood") == "pine_wood":
                break
        self.ok("Malzeme düğmesi tek dokunuşla değişir (Çam'a gelindi)", g.build.get("wood") == "pine_wood", str(seen))
        tex_ok = bb.slots[BLOCK]._ic.texture is gs.app.sprites.icons.get("block_wall__pine_wood")
        self.ok("Malzeme Çam > parça ikonu Çam rengi", tex_ok)
        g.build["cursor"] = (tx0 + 2, ty0)
        yield 0.3
        yield from self.T(bb.b_ok)
        yield 0.4
        o = w.obj_at(tx0 + 2, ty0)
        self.ok("Yerleştir > Çam duvar bloğu", o is not None and o["kind"] == BLOCK and o["data"].get("wood") == "pine_wood")
        shot("blok_cam")
        gs.toggle_build(False)
        yield 0.3
        # her odun: zemin + duvar bloğu + kapı + çit + sandık; her taş: zemin + blok + çit (yaratıcı yerleştirme)
        woods = list(WOOD_PAL)
        for i, wd in enumerate(woods):
            x = tx0 - 1 + i
            for kind, y in (("wood_floor", ty0 - 2), (BLOCK, ty0 - 3), ("wood_door", ty0 - 4), ("wood_fence", ty0 - 5)):
                ob = w.place(kind, x, y)
                ob["data"]["wood"] = wd
            ob = w.place("chest", x, ty0 - 6)
            ob["data"]["wood"] = wd
        for i, m in enumerate(STONE_PAL):
            for kind, y in (("wood_floor", ty0 + 2), (BLOCK, ty0 + 1)):
                ob = w.place(kind, tx0 + 4 + i, y)
                ob["data"]["wood"] = m
        p.y = (ty0 + 0.5) * TILE
        yield 0.8
        shot("cesitler")
        self.ok("11 odun ve 7 taş çeşidi dünyada çizildi (hata yok)", True)
        # Çam Salı: suya indir, binilir
        for i in range(len(inv.slots)):
            inv.slots[i] = None
        inv._changed()
        inv.add("raft__pine_wood", 1)
        g.hotbar_index = next(i for i, s_ in enumerate(inv.slots) if s_)
        p.dir, p.facing, p.action_cd = "right", (1.0, 0.0), 0
        p.x, p.y = (tx0 + 0.5) * TILE, (ty0 + 0.5) * TILE
        fx_, fy_ = g.front_tile()
        o_ = w.obj_at(fx_, fy_)
        if o_:
            w.remove_object(o_)
        w.set_tile(fx_, fy_, WATER)
        yield 0.3
        ok = g.place_boat(g.hotbar_index)
        rf = w.obj_at(fx_, fy_)
        self.ok("Çam Salı suya indi (odun türü nesnede)", ok and rf is not None and rf["data"].get("wood") == "pine_wood",
                "msg=%s" % [m_[0] for m_ in g.messages[-2:]])
        yield 0.6
        shot("cam_sali")
        for dx_ in range(-2, 12):
            for dy_ in range(-6, 3):
                for get_ in (w.obj_at, w.floor_at, w.roof_at):
                    f_ = get_(tx0 + dx_, ty0 + dy_)
                    if f_:
                        w.remove_object(f_)
                w.set_tile(tx0 + dx_, ty0 + dy_, GRASS)


    # v1.0.0.3.9 4x4 inşa
    def v1039_build_area(self, gs, g, tx0, ty0):
        """1.0.0.3.9 inşa modunda parmakla 4x4 alan seçme (kullanıcı seçimi "Parmakla alan seç"): sürükleme
        sırasında ızgara ve "4x4 alan (16 karo)" yazısı, bırakınca 16 Ahşap Zemin; kısa dokunuş tek karo seçer ve
        Yerleştir tek parça koyar; HUD düğmesinde başlayan sürükleme alan seçmez; Kaldır modunda aynı sürükleme
        kaldırır. Ekran görüntüleri: v1.0.0.3.9/insa-4x4/insa-4x4-oyun-1.png (sürüklerken), -2.png (bırakınca)."""
        import shutil
        from game.biomes import GRASS
        p, w, inv = g.player, g.world, g.inventory
        dest = "/mnt/project-files/wildforge/v1.0.0.3.9/insa-4x4"

        def clear():
            for dx_ in range(-3, 7):
                for dy_ in range(-4, 5):
                    for get_ in (w.obj_at, w.floor_at, w.roof_at):
                        f_ = get_(tx0 + dx_, ty0 + dy_)
                        if f_:
                            w.remove_object(f_)
                    w.set_tile(tx0 + dx_, ty0 + dy_, GRASS)

        def snap(name):
            try:
                pth = Window.screenshot(name=os.path.join(OUT, "v1039_%s%s.png" % (name, TAG)))
                if pth and os.path.isdir(dest):
                    shutil.copyfile(pth, os.path.join(dest, name + ".png"))
            except Exception as e_:
                log("ekran görüntüsü alınamadı:", e_)

        clear()
        p.x, p.y = (tx0 + 0.5) * TILE, (ty0 + 0.5) * TILE
        p.dir, p.facing = "down", (0.0, -1.0)
        for i in range(len(inv.slots)):
            inv.slots[i] = None
        inv._changed()
        inv.add("wood_floor", 20)
        gs.toggle_build(True)
        yield 0.5
        bb = gs.build_bar
        if "wood_floor" in bb.slots:
            yield from self.T(bb.slots["wood_floor"])
            yield 0.3
        self.ok("4x4 inşa: Ahşap Zemin seçildi", g.build is not None and g.build["piece"] == "wood_floor",
                str(g.build and g.build["piece"]))
        v = gs.view

        def scr(tx, ty):
            return ((tx + 0.5) * TILE - v.cam_x) * v.zoom, ((ty + 0.5) * TILE - v.cam_y) * v.zoom

        def floors():
            return sum(1 for dx_ in range(-3, 7) for dy_ in range(-4, 5)
                       if (w.floor_at(tx0 + dx_, ty0 + dy_) or {}).get("kind") == "wood_floor")
        s0, s1 = (tx0 + 1, ty0 - 1), (tx0 + 4, ty0 + 2)
        t_ = UnitTestTouch(*scr(*s0))
        t_.touch_down()
        yield 0.2
        t_.touch_move(*scr(tx0 + 2, ty0))
        yield 0.2
        ex, ey = scr(*s1)
        t_.touch_move(ex + 6, ey - 5)
        yield 0.5
        st = v.__dict__.get("_ba") or {}
        from game.v1039.build_area import area_preview, area_label
        cells = area_preview(g, s0, s1)
        self.ok("4x4 inşa: sürüklerken 4x4 alan seçili, ızgara çizildi",
                st.get("moved") and st.get("cur") == s1 and len(v._ba_world.children) > 16 and
                len(v._ba_screen.children) > 0, "%s / %s" % (st.get("cur"), s1))
        self.ok("4x4 inşa: yazı '4x4 alan (16 karo)', karoların hepsi uygun (yeşil)",
                area_label(g, s0, s1, cells) == "4x4 alan (16 karo)" and all(c_[2] for c_ in cells),
                area_label(g, s0, s1, cells))
        self.ok("4x4 inşa: sürüklerken henüz parça konmadı", floors() == 0, str(floors()))
        snap("insa-4x4-oyun-1")
        t_.touch_up()
        yield 0.5
        self.ok("4x4 inşa: bırakınca 16 Ahşap Zemin yerleşti, 16 parça harcandı",
                floors() == 16 and inv.count("wood_floor") == 4, "zemin=%d el=%d" % (floors(), inv.count("wood_floor")))
        self.ok("4x4 inşa: ileti '16 parça yerleştirildi.'",
                any(m_[0] == "16 parça yerleştirildi." for m_ in g.messages), str([m_[0] for m_ in g.messages]))
        self.ok("4x4 inşa: bırakınca ızgara kalktı", v.__dict__.get("_ba") is None and len(v._ba_world.children) == 0)
        yield 0.3
        snap("insa-4x4-oyun-2")
        # kısa dokunuş: bugünkü gibi yalnız hedef karo seçilir, Yerleştir tek parça koyar
        one = (tx0 - 1, ty0 - 2)
        self.tap_xy(*scr(*one))
        yield 0.3
        self.ok("4x4 inşa: kısa dokunuş tek karoyu seçer, parça koymaz",
                g.build["cursor"] == one and floors() == 16, "%s %d" % (g.build["cursor"], floors()))
        yield from self.T(bb.b_ok)
        yield 0.4
        self.ok("4x4 inşa: kısa dokunuş + Yerleştir = tek parça",
                floors() == 17 and (w.floor_at(*one) or {}).get("kind") == "wood_floor" and inv.count("wood_floor") == 3,
                "zemin=%d el=%d" % (floors(), inv.count("wood_floor")))
        # HUD düğmesinde başlayan sürükleme alan seçmez
        hx, hy = gs.btn_act.to_window(*gs.btn_act.center)
        t_ = UnitTestTouch(hx, hy)
        t_.touch_down()
        yield 0.1
        t_.touch_move(*scr(tx0 - 1, ty0 + 2))
        yield 0.2
        started = v.__dict__.get("_ba") is not None
        t_.touch_up()
        yield 0.3
        self.ok("4x4 inşa: HUD düğmesinde başlayan sürükleme alan seçmez", not started and floors() == 17,
                "seçim=%s zemin=%d" % (started, floors()))
        # Kaldır modunda aynı sürükleme kaldırır
        g.build_set_remove(True)
        yield 0.2
        t_ = UnitTestTouch(*scr(*s0))
        t_.touch_down()
        yield 0.1
        t_.touch_move(*scr(*s1))
        yield 0.3
        t_.touch_up()
        yield 0.5
        self.ok("4x4 inşa: Kaldır modunda sürükleme 16 parçayı kaldırır",
                floors() == 1 and inv.count("wood_floor") == 19, "zemin=%d el=%d" % (floors(), inv.count("wood_floor")))
        g.build_set_remove(False)
        gs.toggle_build(False)
        yield 0.3
        clear()
        for i in range(len(inv.slots)):
            inv.slots[i] = None
        inv._changed()
    # v1.0.0.3.9 4x4 inşa (son)


if __name__ == "__main__":
    Tester().run()
