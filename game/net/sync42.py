"""1.0.0.4.2 çok oyunculu eşitlemesi: tapınak bulmacalarının ışıkları ve Sefer Modu.

* "t42": misafirin yanındaki tapınakların durumu (çözüldü, güvenli yol, çalan ezgi).
* "sfr" haritanın kaydı, "sf" pencerelerin durumu, "sfl" süre ve hedef, "sfm" harita işaretleri. Hepsi yalnız değişince
  gider. Misafirin düğmeleri "sf_do" isteğidir; bütün denetimler Host'ta, game/v1042/sefer.do içindedir.
Hiçbiri Kivy kullanmaz."""
from ..config import TILE

X42_RPC = {"sf_do": (str, str, int)}
DO = ("start", "join", "put", "take", "putall", "auto", "open", "refresh", "home", "giveup")
TABS = ("gorev", "ekipman", "hazirlik", "harita", "odul", "donus", "sonuc")


# ====================================================================== Host
def open_window(g, a, kind, arg):
    return kind == "sefer" and arg in TABS and g.sefer is not None


def state_for(g, sess, a, last, put, out):
    """"x40" alanlarına ekler (g.acting(misafir) içinde)."""
    from ..v1042 import mechanics as MC
    from ..v1042 import sites as S
    w = g.world
    tx, ty = int(g.player.x // TILE), int(g.player.y // TILE)
    row = {}
    for p in S.plans_in(w, tx - 14, ty - 12, tx + 14, ty + 12):
        if p["kind"] == "temple":
            t = MC.tst(g, p)
            row["%d/%s" % (g.depth, p["id"])] = {k: t[k] for k in ("solved", "show", "play", "i", "guard") if k in t}
    if row or last.get("t42") not in (None, "{}"):
        put("t42", row)
    if g.sefer is None:
        return
    from ..v1042 import sefer as X
    before = last.get("sfr")
    put("sfr", [g.surface.sf_rec])
    if last.get("sfr") != before:
        sess.sent_chunks = {}                                    # misafir haritayı baştan kurar: farklar yeniden gider
    v = X.view(g)
    if not v["hub"]:
        v["depo"] = []
    put("sf", v)
    put("sfl", X.live(g))
    put("sfm", [[m["label"], m["layer"], m["tx"], m["ty"]] for m in g.map_markers if m["kind"] == "sefer"])


def host_rpc(g, sess, name, conv):
    if g.sefer is not None and conv[0] in DO and len(conv[1]) < 60:
        g.sefer_do(conv[0], conv[1], conv[2])


# ====================================================================== misafir
class Client42Mixin:
    def _x42_apply(self, x):
        if isinstance(x.get("t42"), dict):
            st = self.__dict__.setdefault("temples42", {})
            for k, v in x["t42"].items():
                if isinstance(v, dict):
                    keep = st.get(k, {}).get("_pi")
                    st[k] = dict(v)
                    if keep is not None and "play" in v:
                        st[k]["_pi"] = keep
        if self.sefer is None:
            return
        if isinstance(x.get("sfr"), list):
            self._sf_record(x["sfr"][0])
        if isinstance(x.get("sf"), dict):
            self._sfv = x["sf"]
            self.sefer["act"] = x["sf"].get("act")               # bölgede miyim, kamp yakın mı soruları için
        if "sfl" in x:
            self._sfl = x["sfl"] if isinstance(x["sfl"], dict) else None
        if isinstance(x.get("sfm"), list):
            self.map_markers[:] = [m for m in self.map_markers if m["kind"] != "sefer"] + [
                {"label": str(r[0])[:40], "layer": int(r[1]), "tx": int(r[2]), "ty": int(r[3]), "kind": "sefer"} for r in x["sfm"][:60]]

    def _sf_record(self, rec):
        from ..v1042 import sefer_map as M
        s = self.surface
        if rec is not None and not (isinstance(rec, dict) and {"n", "seed", "b", "d", "s"} <= set(rec)):
            return
        if rec == s.sf_rec:
            return
        M.set_record(s, rec)
        for w in [s] + [q for d, q in self.layers.items() if d]:
            M.forget(w)
        from .. import config as C
        self.world.ensure_chunks(self.player.x, self.player.y, C.CHUNK_LOAD_R, C.CHUNK_KEEP_R, budget=99)

    def sefer_view(self):
        v = self.__dict__.get("_sfv")
        if v is None:
            from ..v1042 import sefer as X
            v = self._sfv = X.view(self)
        return v

    def sefer_live(self):
        return self.__dict__.get("_sfl")

    def sefer_do(self, what, arg="", n=0):
        self._rpc("sf_do", str(what), str(arg), int(n))
        return ""
