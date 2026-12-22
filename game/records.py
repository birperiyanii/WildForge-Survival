"""v1.0.0.3.5 (v1.0.1 PDF §5 Ana menü: Başarımlar, İstatistikler): bütün kayıtlı dünyalardan özet.

Başarımlar ve istatistikler her dünyada ayrı tutulur (çok oyunculu dünyada kişisel). Ana menüdeki pencere bunları
toplar: bir başarım herhangi bir dünyada açıldıysa açık sayılır (ilk açıldığı dünya ve gün gösterilir);
istatistikler dünyalar boyunca toplanır, 'en uzun yaşam' gibi rekorlar en yüksek değeri alır."""

from .progress import ACH, STAT_NAMES

MAX_STATS = {"best_life", "biomes", "village_levels", "special_caves", "cave_creatures"}


def _progress_of(data):
    return ((data or {}).get("v050") or {}).get("progress") or {}


def collect(store):
    """{'worlds': [...], 'ach': {kimlik: (dünya adı, gün)}, 'stats': {anahtar: değer}, 'per_world': {...}}"""
    worlds = store.list()
    ach, stats, per = {}, {}, {}
    for w in worlds:
        data = store.load(w["id"])
        pr = _progress_of(data)
        st = pr.get("stats") or {}
        per[w["id"]] = {"name": w["name"], "stats": dict(st), "ach": dict(pr.get("ach") or {})}
        for k, v in st.items():
            try:
                v = float(v)
            except (TypeError, ValueError):
                continue
            stats[k] = max(stats.get(k, 0.0), v) if k in MAX_STATS else stats.get(k, 0.0) + v
        for aid, day in (pr.get("ach") or {}).items():
            if aid not in ach:
                ach[aid] = (w["name"], day)
    return {"worlds": worlds, "ach": ach, "stats": stats, "per_world": per}


def achievement_rows(summary):
    """[(kategori, ad, açıklama, açık mı, nerede)] kategori sırasıyla."""
    rows = []
    for a in ACH:
        aid, cat, name, desc = a[0], a[1], a[2], a[3]
        got = summary["ach"].get(aid)
        rows.append((cat, name, desc, got is not None, ("%s · gün %s" % got) if got else ""))
    rows.sort(key=lambda r: (r[0], not r[3], r[1]))
    return rows


def stat_rows(summary):
    rows = []
    for k, (name, unit) in STAT_NAMES.items():
        v = summary["stats"].get(k, 0.0)
        if unit:
            txt = "%d %s" % (int(v), unit)
        else:
            txt = "%d" % int(v)
        rows.append((name, txt))
    return rows
