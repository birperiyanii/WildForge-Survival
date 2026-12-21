"""v0.6.0 (PDF §7) Kıyamet modunun ses tasarımı.

Kıyamet dünyasında bölgeye göre ortam sesleri çalar (tools/make_pdf_sounds.py üretir):
- Güvenli bölge: seyrek, uzak rüzgâr (amb_apoc_wind).
- Riskli bölge: rüzgâr, gıcırdayan terk edilmiş yapılar (amb_apoc_creak), alçak uğultu (amb_apoc_drone).
- Ölümcül bölge: uğultu, uzak siren (amb_apoc_siren) ve gece sürü inlemeleri (amb_apoc_horde).
- Riskli/ölümcül bölgeye girince kısa uyarı sesi (sfx_apoc_danger).
Ses adları amb_* olduğu için ses ayarlarında 'Ortam' kanalına bağlanır; g.ambient_muted ise susar."""

ZONE_SOUNDS = {
    0: (("amb_apoc_wind", "any"),),
    1: (("amb_apoc_wind", "any"), ("amb_apoc_creak", "any"), ("amb_apoc_drone", "any")),
    2: (("amb_apoc_drone", "any"), ("amb_apoc_siren", "any"), ("amb_apoc_horde", "night"),
        ("amb_apoc_creak", "any")),
}
GAP = {0: (40.0, 70.0), 1: (18.0, 32.0), 2: (10.0, 20.0)}


def on_zone_change(g, old, new):
    if new > old and new >= 1:
        g.sound("sfx_apoc_danger")


def tick(g, dt):
    w = g.world
    if not getattr(w, "apocalypse", False) or getattr(g, "depth", 0) or g.__dict__.get("ambient_muted"):
        return None
    t = g.__dict__.get("_apoc_snd_t", 6.0) - dt
    g._apoc_snd_t = t
    if t > 0:
        return None
    z = int(getattr(g, "zone", 0) or 0)
    lo, hi = GAP.get(z, GAP[0])
    g._apoc_snd_t = g.rng.uniform(lo, hi)
    opts = [n for n, cond in ZONE_SOUNDS.get(z, ()) if cond == "any" or (cond == "night" and g.is_night())]
    if not opts:
        return None
    name = opts[int(g.rng.random() * len(opts)) % len(opts)]
    g.sound(name)
    return name
