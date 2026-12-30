"""1.0.0.4.4 devre penceresi (kullanıcı 2026-12-30: "Eklensin", örnek 7 için "Böyle olsun"): kurallar ve istekler.

Parçaya dokununca pencere açılır; Kol, Düğme, Ray Makası ve Yürüyen Bant tek dokunuşta hemen çalışır, onların penceresi yanlarındaki
Ayar düğmesinden açılır. Bütün işler do43 ile Host'ta yapılır, misafirde de aynı çalışır."""
from ..config import TILE
from ..items import ITEMS, tool_base
from ..net import sync43
from ..v1043 import mech43 as M

INSTANT = ("lever43", "button43", "rail_switch", "conveyor43")
TIMED = ("timer43", "delay43")
WHAT = {
    "lever43": "Çekince bağlı parçaları çalıştırır, yeniden çekince durdurur.",
    "button43": "Basınca bağlı parçaları 2 saniye çalıştırır.",
    "pressure_plate": "Üstüne basılınca bağlı parçaları çalıştırır.",
    "beam_sensor": "Önünden biri geçince bağlı parçaları çalıştırır.",
    "wall_mirror": "Işın Sensörü'nün ışınını yana çevirir.",
    "day_sensor": "Gece olunca bağlı parçaları çalıştırır.",
    "battery43": "Bağlı parçaları hiç durmadan çalıştırır.",
    "gate_and": "Ona bağlı girişlerin hepsi açıksa çıkışını çalıştırır.",
    "gate_or": "Ona bağlı girişlerden biri açıksa çıkışını çalıştırır.",
    "gate_not": "Girişi kapalıyken çıkışını çalıştırır.",
    "latch43": "Her tetiklenişte açılır ya da kapanır, öyle kalır.",
    "timer43": "Seçtiğin aralıkla bağlı parçaları açıp kapatır.",
    "delay43": "Gelen gücü seçtiğin süre sonra iletir.",
    "arrow_launcher": "Önünde düşman görünce ya da güç gelince ok atar.",
    "electric_fence": "Güç gelince dokunan düşmanı çarpar.",
    "poison_trap": "Üstüne basan düşmanı zehirler.",
    "ember_mine": "Düşman basınca ya da güç gelince patlar.",
    "silver_bell": "Geceleri düşmanı uzak tutar, güç gelince çalar.",
    "conveyor43": "Üstündeki her şeyi baktığı yöne taşır.",
    "mover_arm": "Arkasından aldığı eşyayı önüne koyar.",
    "harvester43": "Çevresindeki olgun ekini biçer, yeniden eker.",
    "launch_pad": "Üstüne basanı baktığı yöne fırlatır.",
    "rail_boost": "Üstünden geçen arabayı hızlandırır.",
    "rail_switch": "Arabayı gösterdiği yöne saptırır.",
    "water_pump": "Yanındaki sudan borulara su verir.",
    "sprinkler43": "Çevresindeki tarlaları kendiliğinden sular.",
    "ruby_stove": "Kapalı odayı yakıtsız ısıtır.",
    "cooler43": "Kapalı odayı serinletir.",
    "blast_door": "Yaklaşınca açılır, patlamadan etkilenmez.",
    "mech_door": "Yalnız sen yaklaşınca açılır, canlılar açamaz.",
}
EXTRA = {                                               # eşya ayrıntısında cümlenin devamı
    "pressure_plate": "2 karo içindeki tuzakları da kurar ve seni uyarır.",
    "beam_sensor": "Işını baktığı yöne 8 kare gider.",
    "day_sensor": "Penceresinden gündüze de çevrilir.",
    "arrow_launcher": "Eline ok alıp dokununca dolar, 64 ok alır.",
    "electric_fence": "Pil ya da Kol bağla.",
    "silver_bell": "9 kare çevresini korur.",
    "conveyor43": "Ucundaki sandığa eşya koyar. Güç bağlarsan yalnız güç varken döner. Dokununca yön değiştirir.",
    "mover_arm": "Sandık, istasyon ve bant arasında çalışır.",
    "harvester43": "3 kare çevresinde çalışır, ürünü yanındaki sandığa koyar.",
    "launch_pad": "6 kare, suyun ve duvarın üstünden geçirir.",
    "rail_switch": "Kavşağa koy. Dokununca ya da güç gelince yön değiştirir.",
    "water_pump": "Suyun yanına koy.",
    "sprinkler43": "2 kare çevresinde çalışır. Boruyla susuz kalmaz, borusuzsa kaseyle doldur.",
    "ruby_stove": "7x7 kareye yeter.", "cooler43": "7x7 kareye yeter.",
    "blast_door": "Güç bağlarsan yalnız güçle açılır.",
    "mech_door": "Güç bağlarsan yalnız güçle açılır.",
}
PANEL = set(WHAT) - set(INSTANT)


def reach(g, o, tiles):
    p = g.player
    return max(abs((o["tx"] + .5) * TILE - p.x), abs((o["ty"] + .5) * TILE - p.y)) <= tiles * TILE


def turnable(k):
    from ..v1043.mech_data import DEV
    return k in DEV and bool(DEV[k][5].get("dir"))


def serves(g, o):
    """Eldeki eşya bu parçaya konacaksa (ok, su) pencere açılmaz, eşya konur."""
    k, it = o["kind"], g.selected_item()
    return k == "arrow_launcher" and it and tool_base(it) == "arrow" or k == "sprinkler43" and it in ("bowl_water", "boiled_water", "watering_can")


def opens(g, o):
    return o["kind"] in PANEL and not serves(g, o)


def has_gear(g):
    """Öndeki parça tek dokunuşta çalışan, ayrıca penceresi olan türden mi."""
    if g is None or g.build is not None or g.dead:
        return None
    o = g.find_target_object()
    return o if o is not None and o["kind"] in INSTANT else None


def _get(g, oid, tiles, perm="build"):
    o = g.world.objects.get(oid)
    if o is None or o["kind"] not in M.KINDS and o["kind"] not in WHAT or not reach(g, o, tiles):
        return None
    if not sync43.allowed(g, perm):
        g.msg("Host inşa iznini kapattı.", 2)
        return None
    return o


@sync43.command("dev_link")
def dev_link(g, aid, bid):
    a, b = _get(g, aid, 16), _get(g, bid, 16)
    if a is None or b is None:
        return False
    if a["id"] in (b["data"].get("ln") or ()):          # b zaten a'yı çalıştırıyor: aynı bağ çözülür
        a, b = b, a
    g.msg(M.link(g, a, b), 2.4)
    _fresh(g)
    g.sound("click")
    return True


def _fresh(g):
    c = g.__dict__.get("_mech43")
    if c is not None:
        c["t"] = -9.0


@sync43.command("dev_set")
def dev_set(g, oid, what):
    o = _get(g, oid, 4)
    if o is None:
        return False
    k, d = o["kind"], o["data"]
    if what == "turn" and turnable(k):
        d["d"] = M.NEXT[d.get("d", "right")]
    elif what == "time" and k in TIMED:
        d["s"] = (d.get("s", 1) + 1) % len(M.TIMES)
    elif what == "day" and k == "day_sensor":
        d["inv"] = not d.get("inv")
    else:
        return False
    g.world.mark_changed(o)
    g.sound("click")
    return True


@sync43.command("dev_off")
def dev_off(g, oid):
    o = _get(g, oid, 4, "break")
    return bool(o is not None and g._demolish(o))


sync43.window("dev44", lambda g, arg: isinstance(arg, str) and arg in g.world.objects)


def install(Game):
    for k, t in WHAT.items():                            # eşya ayrıntısında da önce ne işe yaradığı
        if k in ITEMS:
            ITEMS[k]["desc"] = t + (" " + EXTRA[k] if k in EXTRA else "")
    _io = Game._interact_object

    def _interact_object(self, obj):
        if obj["kind"] in PANEL and self._demolish_tool() is None and opens(self, obj):
            self.interact_held = False
            self.ui_request = ("dev44", obj["id"])
            return None
        return _io(self, obj)
    Game._interact_object = _interact_object
