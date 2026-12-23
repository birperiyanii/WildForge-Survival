"""1.0.0.3.9 canlı davranışı (kullanıcı kararları 2026-12-23; yeni canlıların kendisi 1.0.0.4.4'e gitti, 20:02
"Sadece canlılar"):

* Gece avcıları (19:20 "Böyle olsun"): bugünkü yırtıcılar (kurt, büyük kediler, ayı vb.) yeryüzünde gece görünce
  saldırır; gündüz yalnız sen vurursan (kızgınken) saldırır. Yeraltında gece/gündüz yok, davranış bugünkü gibi.
* Saldırgansız biyomlar (19:25 "Orman ve Mağaralar"): Mantar Ormanı, Mantar Mağaraları, Şelale Vadisi,
  Yeraltı Bahçesi, Sessiz Göl'de saldırgan canlı doğmaz.
* Yaratık çıkma sıklığı bugünkü gibi kalır (19:20 "Yaratık çıkması normal seviyede kalsın")."""

NO_AGGRO = {"mushroom_forest", "mushroom_caverns", "waterfall_valley", "underground_garden", "silent_lake"}


def _surface(g):
    return not getattr(getattr(g, "world", None), "depth", 0)


def install(Game):
    from .. import entities as E
    AM = E.AnimalManager
    if getattr(AM, "_v1039_creatures", False):
        return
    AM._v1039_creatures = True
    _weights = AM._weights

    def weights(self, biome, air):
        out = _weights(self, biome, air)
        if biome in NO_AGGRO:
            out = [(k, w) for k, w in out if E.SPECS.get(k, {}).get("ai") != "predator"]
        return out
    AM._weights = weights

    _pred = AM._ai_predator
    calm_specs = {}

    def ai_predator(self, a, dt):
        g = self.game
        if _surface(g) and not g.is_night() and a.angry <= 0:
            base = a.spec
            c = calm_specs.get(id(base))
            if c is None:
                c = calm_specs[id(base)] = dict(base, aggro_r=0)
            a.spec = c
            try:
                return _pred(self, a, dt)
            finally:
                a.spec = base
        return _pred(self, a, dt)
    AM._ai_predator = ai_predator
