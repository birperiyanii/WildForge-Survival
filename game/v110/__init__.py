"""WildForge Survival v1.1.0 — gelişmiş silah, savaş, savunma, zırh, büyü, element ve uzmanlaşma sistemi.

Bu paket v1.0.0.3.4 üstüne kurulur ve yalnızca birkaç bağlantı noktasından oyuna takılır (bkz. README):
  * game_state.Game sınıf listesinde CombatV110 (CombatMixin'den ÖNCE): eski kurallar super() ile korunur.
  * actors.PER_PLAYER: oyuncuya özgü v1.1.0 alanları (çok oyunculu aktör değişimi).
  * net/session.py ve net/client_game.py: RPC tablosu ve durum alanları (netsync.py).
install() bir kez çalışır: eşyaları, tarifleri, yeni düşmanları, bossu ve yapay zekâ sarmalayıcılarını kaydeder."""

from . import arms, potions, gear, magic, mastery, enemies, runes
from .fight import CombatV110Mixin as _Fight
from .magic import MagicMixin
from .mastery import MasteryMixin

PER_PLAYER_V110 = ("st110", "def110", "atk110", "ammo_pref", "tox110", "_v110_cache", "spellbook", "spellfx",
                   "mastery", "_mastery_cache", "_incoming")
_DONE = [False]


def _register_runes():
    from ..items import ITEMS
    from .. import equipment as EQ
    if "blank_rune" in ITEMS:
        return
    EQ._reg_item("blank_rune", {"name": "Boş Rün Taşı", "cat": "material", "stack": 20, "sub": "rune", "value": 6,
                                "desc": "Rün oymak için kesilmiş kristalli taş."})
    EQ._reg_recipe("rn_blank", "blank_rune", {"stone_brick": 1, "crystal_shard": 1}, "crystal_table", 3.0, n=2)
    for rtype, rd in runes.RUNES.items():
        for tier in (1, 2, 3):
            iid = runes.rune_item(rtype, tier)
            EQ._reg_item(iid, {"name": "%s %s" % (rd["name"], runes.TIER_NAMES[tier - 1]), "cat": "material",
                               "stack": 10, "sub": "rune", "rune": rtype, "rune_tier": tier, "rarity": tier,
                               "value": 20 * tier * tier,
                               "desc": "%s Takılır: %s." % (rd["desc"], ", ".join(
                                   {"weapon": "silah", "armor": "zırh", "shield": "kalkan"}[f] for f in rd["fits"]))})
        needs = {"blank_rune": 1}
        needs.update(rd["mat"])
        EQ._reg_recipe("rn_" + rtype, runes.rune_item(rtype, 1), needs, "crystal_table", 5.0)


def install():
    if _DONE[0]:
        return
    _DONE[0] = True
    gear.register()
    arms.register()
    potions.register()
    _register_runes()
    magic.register()
    mastery.register()
    enemies.register()
    from .. import actors
    actors.PER_PLAYER = tuple(actors.PER_PLAYER) + tuple(k for k in PER_PLAYER_V110 if k not in actors.PER_PLAYER)


class CombatV110(_Fight, MagicMixin, MasteryMixin):
    """Game'e eklenen tek karışım. Sırası: [..., CombatV110, CombatMixin, ...]."""

    def apply_skills(self):
        super().apply_skills()
        p = self.player
        if p is None or not hasattr(self, "equipment"):
            return
        try:
            extra = self.stat("mana_max")
        except AttributeError:
            return
        p.max_mana += extra
        p.mana = min(getattr(p, "mana", p.max_mana), p.max_mana)

    def _v110_new_guest(self, actor, saved=None):
        with self.acting(actor):
            self._v110_reset_actor(((saved or {}).get("combat") or {}).get("v110"))


from .magic import TEACHERS  # noqa: E402


def post_install(Game):
    """game_state.py sonunda çağrılır: Game'in kendi yöntemlerine (karışımlardan önce gelenlere) v1.1.0 eklemeleri."""
    if getattr(Game, "_v110_post", False):
        return
    Game._v110_post = True
    from ..items import ITEMS
    enemies.wrap_magic_sites(Game)
    orig_use = Game.use_selected
    orig_slot = Game.use_slot

    def use_selected(self):
        it = self.selected_item()
        if it and ITEMS.get(it, {}).get("cat") == "magic" and not getattr(self, "ghost", False):
            return self.read_magic_item(self.hotbar_index)
        return orig_use(self)

    def use_slot(self, idx):
        s = self.inventory.slots[idx] if 0 <= idx < len(self.inventory.slots) else None
        if s and ITEMS.get(s[0], {}).get("cat") == "magic":
            return self.read_magic_item(idx)
        return orig_slot(self, idx)

    Game.use_selected = use_selected
    Game.use_slot = use_slot

    # NPC öğretmen: köy diyaloğuna "Büyü öğret" konusu eklenir (village_life.py değişmeden).
    if hasattr(Game, "talk"):
        orig_talk = Game.talk

        def talk(self, npc, topic="greet"):
            from .spells import SPELLS
            if topic == "teach" or topic.startswith("teach:"):
                if topic.startswith("teach:"):
                    sid = topic[6:]
                    ok = self.learn_from_teacher(npc, sid)
                    text = ("%s öğrenildi." % SPELLS[sid]["name"]) if ok else "Bunu şimdi öğretemem."
                else:
                    text = "Sana şunları öğretebilirim:"
                offer = self.teacher_spells(npc)
                if not offer:
                    text += "\nŞu an öğretebileceğim bir büyü yok."
                opts = [("%s (%d sikke)" % (SPELLS[sid]["name"], c), "teach:" + sid) for sid, c in offer[:6]]
                return text, opts + [("Geri", "greet")]
            text, opts = orig_talk(self, npc, topic)
            if opts and getattr(npc, "prof", None) in TEACHERS and not (getattr(npc, "state", "") == "sleep"):
                pos = max(0, len(opts) - 1)
                opts = list(opts[:pos]) + [("Büyü öğret", "teach")] + list(opts[pos:])
            return text, opts

        Game.talk = talk


install()
