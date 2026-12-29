"""v1.0.0.3.4 yetenek ağacı. Deneyim (XP) üretim, toplama, avlanma ve keşiften gelir; her seviye 1 yetenek
puanı verir. Üç dal, her yetenek en çok 3 kademe. Etkiler oyunun mevcut çarpanlarına eklenir."""
import math

from . import config as C

BRANCHES = (("survival", "Hayatta Kalma", "heart"), ("gather", "Toplama", "pickaxe"), ("combat", "Savaş", "sword"))
SKILLS = {
    "hardy": {"b": "survival", "name": "Dayanıklı Beden", "desc": "Her kademe +10 en yüksek can."},
    "frugal": {"b": "survival", "name": "Tutumlu", "desc": "Her kademe açlık ve susuzluk %8 daha yavaş."},
    "arcane": {"b": "survival", "name": "Büyü Kabı", "desc": "Her kademe +30 en yüksek mana."},
    "lumber": {"b": "gather", "name": "Oduncu", "desc": "Her kademe baltayla +1 kesme gücü."},
    "miner": {"b": "gather", "name": "Madenci", "desc": "Her kademe kazmayla +1 kazma gücü."},
    "forager": {"b": "gather", "name": "Toplayıcı", "desc": "Her kademe %10 fazladan ürün şansı."},
    "strength": {"b": "combat", "name": "Güç", "desc": "Her kademe %8 daha çok hasar."},
    "agility": {"b": "combat", "name": "Çeviklik", "desc": "Her kademe %5 daha hızlı hareket."},
    "tough": {"b": "combat", "name": "Zırhlı Ten", "desc": "Her kademe +1 savunma."},
}
MAX_RANK = 3
RANKS = {"arcane": 10}                  # 1.0.0.4.3 (kullanıcı): Büyü Kabı 10 kademe, tamamı 500 mana


def max_rank(sid):
    return RANKS.get(sid, MAX_RANK)

XP_FROM = {"crafted": 2, "kills": 4, "gathered": 1, "mined": 2, "dishes": 2, "fish": 3}


def level_of(xp):
    return int(math.sqrt(max(0.0, xp) / 12.0))


def xp_for(level):
    return level * level * 12


class SkillMixin:
    def _skills(self):
        d = self.__dict__.get("skills_state")
        if d is None:
            d = self.__dict__["skills_state"] = {"xp": 0.0, "ranks": {}}
        return d

    def skill_rank(self, sid):
        return int(self._skills()["ranks"].get(sid, 0))

    def skill_level(self):
        return level_of(self._skills()["xp"])

    def skill_points(self):
        return self.skill_level() - sum(self._skills()["ranks"].values())

    def add_xp(self, n):
        d = self._skills()
        before = level_of(d["xp"])
        d["xp"] += n
        if level_of(d["xp"]) > before:
            self.msg("Seviye %d! Yetenek puanı kazandın (Duraklat > Yetenekler)." % level_of(d["xp"]), 3.5)
            p = self.player
            if p is not None and hasattr(self, "fx"):          # v1.0.0.3.6 kanat efekti
                self.fx("wings", p.x, p.y + 6, 1.8)

    def learn_skill(self, sid):
        if sid not in SKILLS or self.skill_rank(sid) >= max_rank(sid) or self.skill_points() <= 0:
            return False
        d = self._skills()
        d["ranks"][sid] = self.skill_rank(sid) + 1
        self.apply_skills()
        self.msg("%s öğrenildi (%d/%d)." % (SKILLS[sid]["name"], self.skill_rank(sid), max_rank(sid)), 2)
        return True

    def mana_base(self):
        """1.0.0.4.3: 200 + Büyü Kabı (10 x 30)."""
        return C.MANA_BASE + C.MANA_RANK * self.skill_rank("arcane")

    def mana_cap(self):
        """En yüksek mananın tek hesabı: temel, ekipman, rün ve içinde durulan mor sıvı."""
        n = self.mana_base()
        if hasattr(self, "equipment"):
            try:
                n += self.stat("max_mana") + self.stat("mana_max")
            except AttributeError:                           # kurulum sürüyor
                pass
        for k in ("_fl", "_lq37"):
            if (self.__dict__.get(k) or {}).get("mana_base") is not None:
                n += 50.0
        return n

    def mana_rate(self):
        """Saniyede dolan mana: temel mana 45 saniyede dolar."""
        return self.mana_base() / C.MANA_FILL

    def apply_skills(self):
        p = self.player
        if p is None:
            return
        gear = hasattr(self, "equipment")                    # v1.0.0.3.6 ekipman katkısı (kurulum bitince)
        p.max_health = 100.0 + 10.0 * self.skill_rank("hardy") + (self.stat("max_health") if gear else 0.0)
        p.max_mana = self.mana_cap()
        p.health = min(p.health, p.max_health)
        p.mana = min(getattr(p, "mana", p.max_mana), p.max_mana)

    def skill_stat(self, key):
        """stat() toplamına eklenir: dmg (oran), move (oran), def (puan)."""
        return {"dmg": 0.08 * self.skill_rank("strength"), "move": 0.05 * self.skill_rank("agility"),
                "def": 1.0 * self.skill_rank("tough")}.get(key, 0.0)

    def needs_skill_mult(self):
        return max(0.5, 1.0 - 0.08 * self.skill_rank("frugal"))

    def skills_save(self):
        d = self._skills()
        return {"xp": round(d["xp"], 1), "ranks": dict(d["ranks"])}

    def skills_load(self, data):
        data = data or {}
        self.skills_state = {"xp": float(data.get("xp", 0.0)),
                             "ranks": {k: max(0, min(max_rank(k), int(v))) for k, v in (data.get("ranks") or {}).items()
                                       if k in SKILLS}}
        self.apply_skills()
