"""1.0.0.3.9: Büyü Masası'nda kitaba büyü yazma ve Ustalık Kitabı tarifleri.

Kullanıcı kararları (2026-12-23):
* Büyü Masası'nda boş kitaba hangi büyünün yazılacağını oyuncu seçer ("Evet, seçebilsin").
* Seçenekler yalnızca oyuncunun öğrendiği ya da araştırıp öğrendiği büyülerdir ("Bildikleri").
* Boş Büyü Kitabı Büyü Masası'nda 2 Kumaş + 1 Deri ile üretilir ("Kumaş + Deri").
* 7 kaynaksız Ustalık Kitabı Büyü Masası'nda: aynı okulun Çırak Kitabı + 2 okul taşı + okulun rünü.
  Taşlar: Ateş yakut, Buz elmas, Su safir, Doğa zümrüt, Yıldırım altın, Işık yıldız taşı, Karanlık obsidyen.
  Kristal Ustalık Kitabı bosstan düşmeye devam eder, tarifi yoktur.

Yazılı kitap okununca içindeki büyüyü öğretir; oyundaki diğer büyü kitapları gibi kaybolmaz, koleksiyona eklenir.
Böylece öğrenilen büyü başka oyunculara verilebilir, satılabilir ya da sandıkta saklanabilir."""

from ..items import ITEMS
from ..v110 import spells as SP

BLANK = "blank_spellbook"
BLANK_RECIPE = {"cloth": 2, "leather": 1}
WRITE_STATION = "arcane_desk"
MASTER_STONES = {"fire": "ruby", "ice": "diamond", "water": "sapphire", "nature": "emerald",
                 "lightning": "gold_ingot", "light": "starstone", "dark": "obsidian"}
MASTER_TIME = 8.0


def written_id(sid):
    return "wbook_" + sid


def master_recipe(school):
    from ..v110.magic import book_id
    from ..v110.runes import rune_item
    return {book_id(school): 1, MASTER_STONES[school]: 2, rune_item(school, 1): 1}


def register():
    from .. import equipment as EQ
    from ..v110.magic import book_id
    if BLANK in ITEMS:
        return
    EQ._reg_item(BLANK, {"name": "Boş Büyü Kitabı", "cat": "magic", "stack": 5, "sub": "blank_book", "rarity": 1,
                         "value": 12, "desc": "Büyü Masası'nda içine bildiğin bir büyüyü yazabilirsin. Yazılan kitap "
                                              "okununca o büyüyü öğretir."})
    EQ._reg_recipe("mg_blank_book", BLANK, BLANK_RECIPE, WRITE_STATION, 4.0)
    for sid, d in SP.SPELLS.items():
        sc = SP.SCHOOLS[d["school"]]
        EQ._reg_item(written_id(sid), {
            "name": "Kitap: %s" % d["name"], "cat": "magic", "stack": 1, "sub": "book", "written_spell": sid,
            "rarity": d["tier"], "value": 20 + 15 * d["tier"],
            "desc": "Büyü Masası'nda yazıldı: %s (%s, %d. kademe). Okununca bu büyüyü öğretir. Kitap kaybolmaz, "
                    "koleksiyonuna eklenir." % (d["name"], sc["name"], d["tier"])})
    for school in MASTER_STONES:
        out = book_id(school, True)
        if out in ITEMS:
            EQ._reg_recipe("mg_grimoire_" + school, out, master_recipe(school), WRITE_STATION, MASTER_TIME)


class BookMixin:
    def writable_spells(self, school=None):
        """Kitaba yazılabilecek büyüler: yalnız bilinenler (öğrenilmiş ya da araştırılıp öğrenilmiş)."""
        out = [sid for sid in SP.SPELLS if self.knows_spell(sid) and (school is None or
                                                                       SP.SPELLS[sid]["school"] == school)]
        out.sort(key=lambda s: (list(SP.SCHOOLS).index(SP.SPELLS[s]["school"]), SP.SPELLS[s]["tier"], s))
        return out

    def write_spell_book(self, sid):
        """Büyü Masası'nda bir Boş Büyü Kitabı'na seçilen büyüyü yazar. Dönüş: True/False."""
        if sid not in SP.SPELLS:
            return False
        name = SP.SPELLS[sid]["name"]
        if not self.knows_spell(sid):
            self.msg("Yalnızca bildiğin büyüleri yazabilirsin.", 2.5)
            return False
        creative = self.rules.get("creative")
        if not creative and not self.near_station(WRITE_STATION):
            self.msg("Büyü Masası yakınında olmalısın.", 2)
            return False
        if not creative and self.inventory.count(BLANK) <= 0:
            self.msg("Boş Büyü Kitabı gerekli (Büyü Masası: 2 Kumaş + 1 Deri).", 2.5)
            return False
        out = written_id(sid)
        if not creative:
            self.inventory.remove(BLANK, 1)
        if not self.inventory.can_add_all({out: 1}):
            p = self.player
            self.world.spawn_drop([out, 1], p.x, p.y)
            self.msg("Çanta dolu: %s yere bırakıldı." % ITEMS[out]["name"], 2.5)
        else:
            self.inventory.add(out, 1)
            self.msg("Kitaba yazıldı: %s" % name, 2.5)
        self.sound("pickup")
        if hasattr(self, "journal_event"):
            self.journal_event("Kitaba büyü yazıldı: %s" % name)
        return True

    def read_written_book(self, slot_idx):
        s = self.inventory.slots[slot_idx]
        sid = ITEMS[s[0]]["written_spell"]
        b = self.spellbook
        if s[0] not in b["collection"]:
            b["collection"].append(s[0])
        return self.learn_spell(sid, "book")


def install(Game):
    for k, v in BookMixin.__dict__.items():
        if not k.startswith("__"):
            setattr(Game, k, v)
    orig_read = Game.read_magic_item

    def read_magic_item(self, slot_idx):
        s = self.inventory.slots[slot_idx] if 0 <= slot_idx < len(self.inventory.slots) else None
        if s and ITEMS.get(s[0], {}).get("written_spell"):
            return self.read_written_book(slot_idx)
        if s and s[0] == BLANK:
            self.msg("Boş kitap: Büyü Masası'nda içine bildiğin bir büyüyü yaz.", 2.5)
            return False
        return orig_read(self, slot_idx)

    Game.read_magic_item = read_magic_item
