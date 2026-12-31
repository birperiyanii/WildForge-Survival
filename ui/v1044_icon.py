"""1.0.0.4.4 değiştirilebilir uygulama simgesi (kullanıcı 2026-12-31: "10 ekstra seçenek olsun ve değiştirilebilsin mevcut olan
birinci olsun"). Android'de her simge bir activity-alias'tır (tools/p4a_hook.py, android/src/org/wildera). Seçim hemen saklanır,
simge oyundan çıkarken değişir: Android bazı telefonlarda simge değişince uygulamayı kapatır."""
import json
import os

DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "simge")
KEY = "app_icon"


def options():
    try:
        with open(os.path.join(DIR, "simgeler.json"), encoding="utf-8") as f:
            return [(d["id"], d["ad"]) for d in json.load(f)]
    except (OSError, ValueError, KeyError):
        return []


def chosen(settings):
    ids = [k for k, _n in options()]
    v = (settings or {}).get(KEY)
    return v if v in ids else (ids[0] if ids else None)


def _java():
    from kivy.utils import platform
    if platform != "android":
        return None
    from jnius import autoclass
    return autoclass("org.wildera.WilderaActivity"), autoclass("org.kivy.android.PythonActivity").mActivity


def apply(settings, log=None):
    """Seçili simge telefonda da geçerli değilse değiştirir. Masaüstünde bir şey yapmaz."""
    try:
        j = _java()
        k = chosen(settings)
        if j is None or k is None:
            return False
        cls, act = j
        return cls.simge(act) == k or bool(cls.simgeYap(act, k))
    except Exception:
        if log:
            import traceback
            log(traceback.format_exc())
        return False


def picker(panel, add):
    from ui.v1044_pick import grid
    ops = [(k, n, [os.path.join(DIR, k + ".png")]) for k, n in options()]
    if ops:
        panel.icon_tiles = grid(panel, add, "Uygulama simgesi", "layout", "uygulama simgesi logo ikon", ops, chosen(panel.app.settings), KEY,
                                cols=5, h=104, square=True,
                                info="Simge, oyundan çıkınca değişir. Ana ekrandaki kısayolun kaybolursa uygulama listesinden yeniden ekleyebilirsin.")
