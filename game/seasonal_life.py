"""v0.5.0 (PDF §12–§15) mevsimlerin canlılara, NPC rutinlerine, suya ve dünya etkinliklerine gerçek etkisi.

Kivy'ye bağlı değildir; Game ve AnimalManager'daki küçük kancalardan çağrılır. Biyomların doğası korunur:
etkiler iklim sınıfına bağlıdır (çöl kışın donmaz, tropikal orman soğuk biyom gibi davranmaz).

1) Canlılar
   - Kış uykusu: ayı, yılan, kurbağa, kertenkele, kirpi, arı, kelebek, sivrisinek ılıman/soğuk iklimde kışın
     neredeyse hiç doğmaz; var olanlar uykuya çekilir.
   - Göç: geyik, at, keçi ve kartal kışın soğuk bölgeden daha ılık komşu bölgeye; kar tavşanı ve kar tilkisi
     yazın soğuğa yönelir. Göç yalnızca oyuncu çevresindeki canlıları etkiler; dünyayı bozmaz.
   - Beslenme: kışın otçullar daha çabuk acıkır (az besin). Üreme ilkbaharda artar, kışın azalır.
   - Göç Dönemi etkinliği sürü türlerini iki kat sık doğurur; Nadir Canlı Gözlemi varyant olasılığını artırır.
2) NPC rutini: kışın geç kalkar, erken eve döner; çiftçi kışın tarlada çalışmaz; yazın akşam sohbeti uzar.
3) Donan su: kışın ılıman ve soğuk bölgelerde sığ su (soğukta derin su da) buza döner: görünür (buz dokusu)
   ve üzerinde yürünür (buzda kayma). İlkbaharda çözülür; oyuncunun yakınındaki buz oyuncu uzaklaşınca çözülür
   (suyun içinde kalmaz). Kayda yazılmaz: yüklemede mevsime göre yeniden uygulanır.
4) Dünya etkinliklerinin gerçek etkileri (seasons.EVENTS): çiçeklenme (iki kat toplama), hasat şenliği (ürünleri
   iki kat fiyata satma, görev ödülü ×1.5), kış şenliği (tanıdık köylüden günde bir hediye), göç dönemi (sürüler),
   nadir canlı gözlemi (varyantlar), kristal filizlenmesi (yakına kristal kümeleri çıkar, haritada işaretlenir).
5) Mevsim ortam sesleri: amb_spring, amb_summer_heat, amb_autumn_leaves, amb_wind_cold."""

from .config import TILE

# --------------------------------------------------------------------------------- canlılar
HIBERNATE = {"bear": 0.08, "snake": 0.05, "frog": 0.1, "lizard": 0.1, "hedgehog": 0.1, "bee": 0.0,
             "butterfly": 0.0, "mosquito": 0.0, "crocodile": 0.5, "spore_toad": 0.5}
WARM_SEEKERS = {"deer", "horse", "mountain_goat", "eagle", "songbird", "heron"}
COLD_SEEKERS = {"snow_hare", "arctic_fox"}
HERD = {"deer", "horse", "mountain_goat", "sheep", "cow", "camel", "boar"}
HERBIVORE_DIETS = ("herb", "omni")
SEASON_BREED = {"spring": 1.0, "summer": 0.7, "autumn": 0.45, "winter": 0.15}
CLIMATE_RANK = {"cold": 0, "temperate": 1, "hot": 2, "tropical": 2}


def season_pref(kind, season):
    """Mevsimsel yaşam alanı tercihi: 'warm' / 'cold' / None."""
    if season == "winter" and kind in WARM_SEEKERS:
        return "warm"
    if season == "summer" and kind in COLD_SEEKERS:
        return "cold"
    return None


def _season(g):
    try:
        return g.season
    except Exception:
        return "summer"


def spawn_factor(g, kind, climate):
    """Doğma ağırlığı çarpanı (mevsim + iklim + etkinlik)."""
    s = _season(g)
    f = 1.0
    if s == "winter" and climate in ("cold", "temperate"):
        if kind in HIBERNATE:
            f *= HIBERNATE[kind]
        if kind in WARM_SEEKERS:
            f *= 0.55 if climate == "cold" else 0.8
    if s == "summer" and kind in COLD_SEEKERS and climate == "temperate":
        f *= 0.5
    if s == "spring" and kind in ("bee", "butterfly", "songbird"):
        f *= 1.4
    if kind in HERD:
        try:
            f *= g.event_mult("herd")
        except Exception:
            pass
    return f


def variant_mult(g):
    try:
        return g.event_mult("variant")
    except Exception:
        return 1.0


def hibernating(g, kind, climate):
    return _season(g) == "winter" and climate in ("cold", "temperate") and kind in HIBERNATE


def hunger_mult(g, diet, climate):
    s = _season(g)
    if s == "winter" and climate in ("cold", "temperate") and diet in HERBIVORE_DIETS:
        return 1.25
    if s == "autumn" and diet in HERBIVORE_DIETS:
        return 0.9                       # sonbahar bolluğu: meyve, palamut
    return 1.0


def breed_chance(g):
    return SEASON_BREED.get(_season(g), 0.6)


def season_migration(am, a):
    """Mevsimsel göç yönü (dx, dy) ya da None. Canlı başına günde bir hesaplanır."""
    g = am.game
    pref = season_pref(a.kind, _season(g))
    if pref is None or getattr(a, "pet", None):
        return None
    cache = getattr(a, "_smig", None)
    if cache and cache[0] == g.day:
        return cache[1]
    here = am._climate_at(a.x, a.y)
    rank = CLIMATE_RANK.get(here, 1)
    best, bv = None, rank
    step = TILE * 48
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        c = am._climate_at(a.x + dx * step, a.y + dy * step)
        r = CLIMATE_RANK.get(c, 1)
        if (pref == "warm" and r > bv) or (pref == "cold" and r < bv):
            best, bv = (dx, dy), r
    a._smig = (g.day, best)
    return best


# --------------------------------------------------------------------------------- NPC rutini
def npc_season_routine(g, n, hour, state, tile, lay, home):
    s = _season(g)
    if state in ("ko", "patrol"):
        return state, tile
    if s == "winter":
        if hour < 7 and state == "morning":
            return "sleep", home                   # kışın geç kalkar
        if hour >= 20 and state in ("social", "home"):
            return "home", home                    # erken eve döner
        if n.prof == "farmer" and state == "work" and lay is not None:
            work = lay["work"].get("farmer") or lay["plaza"]
            return "work", work if tile != work else lay["plaza"]   # kışın tarla yok: ambar/meydan
    elif s == "summer":
        if 21 <= hour < 22.5 and state == "home":
            return "social", lay["plaza"] if lay else tile   # uzun yaz akşamları
    return state, tile


# --------------------------------------------------------------------------------- donan su
def freeze_active(g, climate):
    """Bu iklimde su şu an donuk mu? (kışın ılıman ve soğuk bölgeler)"""
    return _season(g) == "winter" and climate in ("cold", "temperate")


def _ice_state(g):
    st = g.__dict__.get("_season_ice")
    if st is None:
        st = g._season_ice = {"chunks": {}, "t": 0.0}
    return st


def ice_tick(g):
    """Saniyede bir: yüklü chunk'larda mevsimsel buzu uygular / çözer."""
    from .biomes import WATER, DEEP, ICE
    from .world import CHUNK
    w = g.world
    if getattr(g, "depth", 0) or not hasattr(w, "chunks"):
        return
    st = _ice_state(g)
    rec = st["chunks"]
    p = g.player
    ptx, pty = int(p.x // TILE), int(p.y // TILE)
    near_player = lambda tx, ty: abs(tx - ptx) <= 2 and abs(ty - pty) <= 2       # noqa: E731
    boat = getattr(g, "boat", None) is not None
    dirty = w.__dict__.setdefault("dirty_chunks", set())
    over = w.tile_over
    for key in list(rec):                              # boşaltılan veya yeniden üretilen chunk kaydı düşer
        tiles = w.chunks.get(key)
        if tiles is None or id(tiles) != rec[key][0]:
            del rec[key]
    for key, tiles in list(w.chunks.items()):
        cx, cy = key
        clim = st.setdefault("clim", {})
        climate = clim.get(key)
        if climate is None:
            try:
                climate = clim[key] = _climate_of_chunk(w, cx, cy)
            except Exception:
                continue
            if len(clim) > 400:
                clim.clear()
        want = freeze_active(g, climate)
        r = rec.get(key)
        if want and r is None:
            changed = []
            for i, t in enumerate(tiles):
                if t == WATER or (t == DEEP and climate == "cold"):
                    tx, ty = cx * CHUNK + (i % CHUNK), cy * CHUNK + (i // CHUNK)
                    if (tx, ty) in over or (boat and abs(tx - ptx) <= 4 and abs(ty - pty) <= 4):
                        continue
                    if w.obj_at(tx, ty) is not None:
                        continue
                    changed.append((i, t))
                    tiles[i] = ICE
            rec[key] = (id(tiles), changed)
            if changed:
                dirty.add(key)
                if abs(cx - (ptx >> 4)) <= 1 and abs(cy - (pty >> 4)) <= 1 and st.get("said") != ("f", g.day // 20):
                    st["said"] = ("f", g.day // 20)
                    g.msg("Göller ve dereler dondu: buzun üzerinde yürüyebilirsin.", 4)
                    g.sound("sfx_ice_crack")
        elif not want and r is not None:
            keep = []
            for i, t in r[1]:
                tx, ty = cx * CHUNK + (i % CHUNK), cy * CHUNK + (i // CHUNK)
                if tiles[i] != ICE or (tx, ty) in over:
                    continue
                if near_player(tx, ty):
                    keep.append((i, t))             # oyuncu buzdayken altı çözülmez
                    continue
                tiles[i] = t
            if keep:
                rec[key] = (id(tiles), keep)
            else:
                del rec[key]
            dirty.add(key)
            if st.get("said") and st["said"][0] == "f":
                st["said"] = ("t", g.day)
                g.msg("Buzlar çözülüyor: göller yeniden su oldu.", 4)
                g.sound("sfx_ice_crack")
    if p.moving and w.tile_at(ptx, pty) == ICE and g.rng.random() < 0.5:
        g.sound("sfx_ice_step")


def _climate_of_chunk(w, cx, cy):
    from .seasons import climate_of
    from .world import CHUNK
    return climate_of(w.biome_at(cx * CHUNK + CHUNK // 2, cy * CHUNK + CHUNK // 2))


# --------------------------------------------------------------------------------- etkinlikler
def gather_amount(g, n):
    """Çiçeklenme: toplanan meyve/çiçek iki kat."""
    try:
        m = g.event_mult("gather")
    except Exception:
        m = 1.0
    if m > 1.0:
        try:
            g.event_participate("gather")
        except Exception:
            pass
    return int(round(n * m))


def quest_reward_mult(g):
    try:
        return g.event_mult("quest_reward")
    except Exception:
        return 1.0


WINTER_GIFTS = ("berry", "cooked_meat", "bread", "coin", "honey", "torch", "wool")


def winter_fest_gift(g, npc):
    """Kış Şenliği: tanıdık her köylü şenlik günü bir kez hediye verir. Metin ya da None döner."""
    try:
        if g.event_id() != "winter_fest":
            return None
    except Exception:
        return None
    d = npc.d
    if not d.get("met") or d.get("wfest") == g.day:
        return None
    from .items import ITEMS
    pool = [it for it in WINTER_GIFTS if it in ITEMS]
    if not pool:
        return None
    import zlib
    it = pool[(zlib.crc32(npc.id.encode()) + g.day) % len(pool)]
    n = 5 if it == "coin" else 1
    d["wfest"] = g.day
    g.give({it: n})
    g.event_participate("gift")
    return "Kış şenliğin kutlu olsun! Sana küçük bir hediyem var: %s ×%d" % (ITEMS[it]["name"], n)


def event_day_tick(g):
    """Günün etkinliğinin dünyaya etkisi (saniyede bir çağrılır; her etkinlik günde bir kez uygular)."""
    try:
        e = g.event_id()
    except Exception:
        return
    from . import npcs as _npcs
    from .farming import CROPS
    if e == "harvest_fest":
        _npcs.EVENT_SELL["mult"] = g.event_mult("sell_crops")
        _npcs.EVENT_SELL["items"] = frozenset(c["yield"][0] for c in CROPS.values() if c.get("yield"))
    else:
        from .quests_v100 import event_sell                 # v1.0.0.3.5: köylerin diğer etkinliklere katılımı
        _npcs.EVENT_SELL["mult"], _npcs.EVENT_SELL["items"] = event_sell(e)
    if not e or getattr(g, "depth", 0):
        return
    done = g.__dict__.setdefault("_ev_applied", {})
    key = "%d:%s" % (g.day, e)
    if done.get(key):
        return
    if e == "crystal_bloom":
        if _crystal_bloom(g):
            done[key] = True
    else:
        done[key] = True
        g.sound("sfx_event_start")
    if len(done) > 20:
        for k in list(done)[:-10]:
            del done[k]


def _crystal_bloom(g):
    """Kristal Filizlenmesi: oyuncunun çevresindeki kayalık/dağlık yerlere 2–3 kristal kümesi çıkar."""
    from .biomes import ROCKY, MOUNTAIN, SNOW
    import math
    w = g.world
    p = g.player
    ok_tiles = {ROCKY, SNOW}
    placed = 0
    for _ in range(60):
        a = g.rng.uniform(0, math.tau)
        r = g.rng.uniform(8, 22)
        tx, ty = int(p.x // TILE + math.cos(a) * r), int(p.y // TILE + math.sin(a) * r)
        if (tx >> 4, ty >> 4) not in w.chunks:
            continue
        t = w.tile_at(tx, ty)
        near_mtn = t in ok_tiles or any(w.tile_at(tx + dx, ty + dy) == MOUNTAIN
                                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if not near_mtn or w.tile_blocked(tx, ty) or not w.can_place("crystal_rock", tx, ty):
            continue
        w.place("crystal_rock", tx, ty)
        placed += 1
        if placed == 1:
            g.map_markers.append({"tx": tx, "ty": ty, "layer": 0, "kind": "custom", "label": "Kristal"})
            g.msg("Kristal filizlenmesi: yakında kristal kümeleri yüzeye çıktı! Haritada işaretlendi.", 4)
            g.sound("crystal")
        if placed >= 3:
            break
    return placed > 0


# --------------------------------------------------------------------------------- mevsim sesleri
SEASON_AMB = {"spring": ("amb_spring", "day"), "summer": ("amb_summer_heat", "noon"),
              "autumn": ("amb_autumn_leaves", "any"), "winter": ("amb_wind_cold", "any")}


def season_sound_tick(g, dt):
    if getattr(g, "depth", 0) or g.__dict__.get("ambient_muted"):
        return None
    t = g.__dict__.get("_ssnd_t", 20.0) - dt
    g._ssnd_t = t
    if t > 0:
        return None
    g._ssnd_t = g.rng.uniform(25, 45)
    s = _season(g)
    name, cond = SEASON_AMB.get(s, (None, None))
    if not name:
        return None
    cl = g.climate() if hasattr(g, "climate") else "temperate"
    if s == "winter" and cl not in ("cold", "temperate"):
        return None
    if s == "autumn" and cl not in ("temperate",):
        return None
    hour = (g.time * 24) % 24
    if cond == "day" and g.is_night() or cond == "noon" and not (11 <= hour < 17):
        return None
    g.sound(name)
    return name
