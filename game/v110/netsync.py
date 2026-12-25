"""v1.1.0 çok oyunculu savaş uyumluluğu (Host yetkili).

Misafirin bütün savaş işlemleri (büyü, güçlü saldırı, blok zamanlaması, savuşturma, kalkan darbesi, yuvarlanma,
özel saldırı, hedef seçimi, mühimmat, öğrenme, ağaç, rün ve geliştirme) Host'a RPC olarak gider ve Host'ta aynı
kurallarla, misafirin aktör durumu içinde çalışır. Hasar, ödül ve ganimet yalnızca Host'ta hesaplanır: iki oyuncu
aynı vuruşu ya da ödülü iki kez alamaz. Yeniden gönderilen istekler sıra numarasıyla (seq) elenir.
Durum: mana, durum etkileri, büyü beklemeleri, kalkan/blok durumu, büyü kitabı (değişince) Host'tan gelir.
Mevcut mod kısıtları (Brutal Survival / Apocalypse çok oyunculu kuralları) bu dosyada değiştirilmez."""

V110_RPC = {
    "v_cast": (int, int), "v_cast_id": (str, int), "v_hold": (), "v_release": (int, int), "v_special": (int,),
    "v_parry": (), "v_bash": (), "v_roll": (float, float), "v_sidestep": (float, float), "v_target": (int,),
    "v_ammo": (str,), "v_read": (int,), "v_slot": (str, int), "v_select": (int,), "v_tree": (str, int, int),
    "v_perk": (str, int, int), "v_rune_add": (list, int), "v_rune_del": (list, int), "v_rune_mix": (str, int),
    "v_gear": (list, str, str), "v_research": (str,), "v_reset_tree": (str,), "v_block": (int,),
    "v_write39": (str,),                                  # 1.0.0.3.9: Büyü Masası'nda kitaba büyü yazma
}
SEQ_RPC = ("v_cast", "v_cast_id", "v_release", "v_special")


def host_rpc(g, sess, name, conv, where_fn):
    """Host tarafı. g.acting(misafir) içinde çağrılır. where_fn: Host oturumunun ('inv'/'eq') doğrulayıcısı."""
    seqs = sess.guest.__dict__.setdefault("v110_seq", {})      # aktörde: acting sırasında state yeniden kurulur
    if name in SEQ_RPC:
        seq = conv[-1]
        last = seqs.get(name, -1)
        if seq <= last:
            return                                      # tekrar gelen istek: ikinci kez uygulanmaz
        seqs[name] = seq
    if name == "v_cast":
        g.cast_spell(slot=conv[0])
    elif name == "v_cast_id":
        g.cast_spell(sid=conv[0])
    elif name == "v_hold":
        g.attack_hold_start()
    elif name == "v_release":
        g.attack_release(max(0, min(3000, conv[0])) / 1000.0)
    elif name == "v_special":
        g.special_attack()
    elif name == "v_parry":
        g.parry()
    elif name == "v_bash":
        g.shield_bash()
    elif name == "v_roll":
        g.roll(*conv)
    elif name == "v_sidestep":
        g.sidestep(*conv)
    elif name == "v_block":
        g.set_blocking(bool(conv[0]))
    elif name == "v_target":
        g.target_cycle(1 if conv[0] >= 0 else -1)
    elif name == "v_ammo":
        g.set_ammo(conv[0])
    elif name == "v_read":
        i = conv[0]
        if 0 <= i < g.inventory.size and g.inventory.slots[i]:
            g.read_magic_item(i)
    elif name == "v_slot":
        g.set_spell_slot(conv[0] or None, conv[1])
    elif name == "v_select":
        g.select_spell(conv[0])
    elif name == "v_tree":
        g.learn_tree_node(conv[0], conv[1], conv[2])
    elif name == "v_perk":
        g.learn_perk(conv[0], conv[1], conv[2])
    elif name == "v_research":
        g.start_research(conv[0])
    elif name == "v_reset_tree":
        g.reset_school_tree(conv[0])
    elif name == "v_write39":
        g.write_spell_book(conv[0])
    elif name == "v_rune_mix":
        g.rune_combine(conv[0], conv[1])
    elif name in ("v_rune_add", "v_rune_del", "v_gear"):
        where = where_fn(conv[0])
        if not where:
            return
        if name == "v_rune_add":
            i = conv[1]
            if 0 <= i < g.inventory.size and g.inventory.slots[i]:
                r = g.rune_socket(where, i)
                if r != "ok":
                    from .runes import REASONS
                    g.msg(REASONS.get(r, "Rün takılamadı."), 2)
        elif name == "v_rune_del":
            g.rune_remove(where, conv[1])
        else:
            op, arg = conv[1], conv[2]
            if op == "material":
                g.gear_material_upgrade(where)
            elif op == "infuse":
                g.gear_infuse(where, arg)
            elif op == "socket":
                g.gear_add_socket(where)
            elif op == "special":
                g.gear_unlock_special(where, arg)
            elif op == "quality":
                g.gear_quality_up(where)
            elif op == "pick":
                g.gear_pick_trait(where, arg)


def state_for(g, st, last):
    """Misafire gönderilen v1.1.0 alanları. last: oturumun önceki gönderimi (büyü kitabı yalnızca değişince)."""
    p = st["player"]
    out = {"mp": round(getattr(p, "mana", 100.0), 1), "mmp": round(getattr(p, "max_mana", 100.0), 1),
           "st": st["st110"].compact() if st.get("st110") is not None else [],
           "cd": {k: round(v, 1) for k, v in st["spellbook"]["cds"].items()} if st.get("spellbook") else {},
           "gd": round(st["def110"]["guard"], 1) if st.get("def110") else 0,
           "bt": round(st["def110"]["broken_t"], 1) if st.get("def110") else 0,
           "fx": sorted(st.get("spellfx", {}).keys()), "lk": (st.get("atk110") or {}).get("lock")}
    sb = st.get("spellbook")
    if sb is not None:
        key = (tuple(sorted((k, int(v)) for k, v in sb["known"].items())), tuple(sb["slots"]), sb["active"],
               tuple(sorted(sb["school_xp"].items())), tuple(sb["research"] or ()))
        if key != last.get("sb"):
            last["sb"] = key
            out["sb"] = {"known": sb["known"], "slots": sb["slots"], "active": sb["active"],
                         "school_xp": sb["school_xp"], "research": sb["research"], "collection": sb["collection"]}
    a39 = st.get("adapt39")                                # 1.0.0.3.9 bedensel uyarlanma (değişince, %1 adımla)
    if isinstance(a39, dict):
        ent = {k: e for k, e in a39.items() if isinstance(e, dict) and "v" in e}   # "_auto" gibi sayı alanları atlanır
        ak = tuple((k, int(e["v"] * 100)) for k, e in sorted(ent.items()))
        if ak != last.get("a39"):
            last["a39"] = ak
            out["a39"] = {k: round(e["v"], 3) for k, e in ent.items()}
    ms = st.get("mastery")
    if ms is not None:
        mk = tuple(sorted((k, int(v)) for k, v in ms.items()))
        if mk != last.get("ms"):
            last["ms"] = mk
            out["ms"] = dict(ms)
    return out


class ClientV110Mixin:
    """Misafir oyununda arayüzün çağırdığı v1.1.0 yöntemleri Host'a gider; Host durumu buraya uygulanır."""
    _v110_seq = 0

    def _seq(self):
        self._v110_seq += 1
        return self._v110_seq

    def cast_spell(self, slot=None, sid=None):
        if sid is not None:
            return self._rpc("v_cast_id", str(sid), self._seq())
        return self._rpc("v_cast", int(self.spellbook["active"] if slot is None else slot), self._seq())

    def attack_hold_start(self):
        self.atk110["hold"] = self.play_time
        return True

    def attack_release(self, held=None):
        if held is None:
            h = self.atk110.get("hold")
            held = (self.play_time - h) if h is not None else 0.0
        self.atk110["hold"] = None
        self.attack_anim = 0.18
        return self._rpc("v_release", int(max(0.0, min(3.0, held)) * 1000), self._seq())

    def special_attack(self):
        return self._rpc("v_special", self._seq())

    def parry(self):
        return self._rpc("v_parry")

    def shield_bash(self):
        return self._rpc("v_bash")

    def roll(self, mx=0.0, my=0.0):
        self.sound("dodge")
        return self._rpc("v_roll", max(-1.0, min(1.0, float(mx))), max(-1.0, min(1.0, float(my))))

    def sidestep(self, mx=0.0, my=0.0):
        self.sound("dodge")
        return self._rpc("v_sidestep", max(-1.0, min(1.0, float(mx))), max(-1.0, min(1.0, float(my))))

    def set_blocking(self, on):
        self.blocking = bool(on)
        return self._rpc("v_block", 1 if on else 0)

    def target_cycle(self, step=1):
        return self._rpc("v_target", int(step))

    def set_ammo(self, ammo_id):
        return self._rpc("v_ammo", str(ammo_id))

    def read_magic_item(self, slot_idx):
        return self._rpc("v_read", int(slot_idx))

    def write_spell_book(self, sid):
        return self._rpc("v_write39", str(sid))

    def set_spell_slot(self, sid, slot):
        return self._rpc("v_slot", str(sid or ""), int(slot))

    def select_spell(self, slot):
        self.spellbook["active"] = int(slot)
        return self._rpc("v_select", int(slot))

    def learn_tree_node(self, school, tier, opt):
        return self._rpc("v_tree", str(school), int(tier), int(opt))

    def learn_perk(self, b, tier, opt):
        return self._rpc("v_perk", str(b), int(tier), int(opt))

    def start_research(self, sid):
        return self._rpc("v_research", str(sid))

    def reset_school_tree(self, school):
        return self._rpc("v_reset_tree", str(school))

    def rune_socket(self, where, inv_idx):
        self._rpc("v_rune_add", list(where), int(inv_idx))
        return "ok"

    def rune_remove(self, where, k):
        return self._rpc("v_rune_del", list(where), int(k))

    def rune_combine(self, rtype, tier):
        return self._rpc("v_rune_mix", str(rtype), int(tier))

    def _gear_rpc(self, where, op, arg=""):
        return self._rpc("v_gear", list(where), op, str(arg))

    def gear_material_upgrade(self, where):
        return self._gear_rpc(where, "material")

    def gear_infuse(self, where, elem):
        return self._gear_rpc(where, "infuse", elem)

    def gear_add_socket(self, where):
        return self._gear_rpc(where, "socket")

    def gear_unlock_special(self, where, sp_id):
        return self._gear_rpc(where, "special", sp_id)

    def gear_quality_up(self, where):
        return self._gear_rpc(where, "quality")

    def gear_pick_trait(self, where, trait):
        return self._gear_rpc(where, "pick", trait)

    def _v110_apply(self, me):
        v = me.get("v110")
        if not isinstance(v, dict):
            return
        p = self.player
        p.mana = float(v.get("mp", getattr(p, "mana", 100.0)))
        p.max_mana = float(v.get("mmp", getattr(p, "max_mana", 100.0)))
        from .status import STATUS
        self.st110.s = {r[0]: [float(r[1]), 1.0, int(r[2])] for r in v.get("st", []) if isinstance(r, list) and
                        len(r) == 3 and r[0] in STATUS}
        if isinstance(v.get("cd"), dict):
            self.spellbook["cds"] = {k: float(t) for k, t in v["cd"].items()}
        self.def110["guard"] = float(v.get("gd", 0))
        self.def110["broken_t"] = float(v.get("bt", 0))
        self.spellfx = {k: {"t": 1.0} for k in v.get("fx", []) if isinstance(k, str)}
        self.atk110["lock"] = v.get("lk")
        sb = v.get("sb")
        if isinstance(sb, dict):
            self._init_magic(dict(sb, cds=self.spellbook["cds"]))
        if isinstance(v.get("ms"), dict):
            self._init_mastery(v["ms"])
        if isinstance(v.get("a39"), dict) and hasattr(self, "_a39"):
            st = self._a39()
            for k, val in v["a39"].items():
                if k in st and isinstance(st[k], dict) and isinstance(val, (int, float)):
                    st[k]["v"] = max(0.0, min(1.0, float(val)))
