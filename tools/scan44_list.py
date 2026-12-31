"""tools/scan44.py'nin açtığı pencereler: (ad, açan, sekme sayısı)."""
import importlib


def M(mod, cls):
    return getattr(importlib.import_module(mod), cls)


def windows(s, st, what):
    gs = s.game_screen
    G = lambda: gs.game

    def place(kind, dx=2, data=None):
        g = G()
        tx, ty = int(g.player.x // 32) + dx, int(g.player.y // 32)
        for ax in range(-2, 3):
            for ay in range(-2, 3):
                o = g.world.obj_at(tx + ax, ty + ay)
                if o:
                    g.world.remove_object(o)
        return g.world.place(kind, tx, ty, data) if data is not None else g.world.place(kind, tx, ty)

    def npc(prof="merchant"):
        g = G()
        from game.npcs import restock
        import random as _r
        n = next((q for q in g.npcs.values() if q.prof == prof), None) or g.creative_spawn_npc(prof, g.player.x, g.player.y)
        n.d["stock"] = None
        restock(n.d, g.day, 1, _r.Random(3))
        return n

    def pets():
        g = G()
        from game.entities import Animal, SPECS
        from game.ecosystem import eco
        if not g.all_pets():
            for i, k in enumerate([k for k in SPECS if eco(k).get("cmds")][:14]):
                q = Animal(k, g.player.x - 200 + i * 9, g.player.y + 90, g.rng)
                g.animals.eco_new(q)
                q.age = "adult"
                g.make_pet(q)
                g.animals.animals.append(q)
        return M("ui.v1043_pets", "PetsWindow")(gs)

    def over(c):
        def f():
            w = pets()
            gs.open_panel(w)
            q = M("ui.v1043_pets", c)(gs, w.sel)
            gs.open_over(q)
            return q
        return f

    def village():
        g = G()
        vid = g._nearest_vid(g.player.x, g.player.y)
        if vid not in g.vstates:
            g._scan_villages()
        return M("ui.panels4", "VillagePanel")(gs, vid)

    def bag_then(f):
        def h():
            gs._open_bag()
            return f(gs.panel)
        return h

    def card():
        g = G()
        sl = [q for q in g.inventory.slots if q]
        return M("ui.itemcard", "ItemDetailPanel")(gs, sl[0], sl[1])

    def panel(mod, cls, *a, **k):
        return lambda: M(mod, cls)(gs, *a, **k)

    def loot(kind):
        def f():
            o = place(kind)
            G().open_chest = o
            return M("ui.v1043_inv", "ChestPanel")(gs, o)
        return f

    def code():
        o = place("lock_chest")
        return M("ui.v1043_lock", "CodePanel")(gs, o["id"], "set")

    if what == "menu":
        def goto(n, f=None):
            def h():
                s.goto(n)
                if f:
                    f(s.sm.get_screen(n))
                return s.sm.get_screen(n)
            return h
        yield "m_menu", goto("menu"), 0
        yield "m_yeni", goto("enter", lambda e: e.set_only("new")), 0
        yield "m_devam", goto("enter", lambda e: e.set_only("saved")), 0
        yield "m_hakkinda", goto("about"), 0
        yield "m_cok", goto("mp"), 0
        yield "m_ayarlar", lambda: (s.goto("menu"), s.open_settings_panel(None))[0], 9
        yield "m_kayitlar", lambda: M("ui.records", "RecordsPanel")(s, "ach"), 3
        yield "m_surum", lambda: M("ui.v1040_history", "HistoryPanel")(s), 3
        yield "m_modlar", lambda: s.open_mods() if hasattr(s, "open_mods") else M("ui.mod_manager", "ModManagerPanel")(s), 5
        yield "m_dunya_ayar", lambda: M("ui.panels6", "WorldOptionsPanel")({}, lambda: None, mode="infinite", seed_tools=s.sm.get_screen("enter")), 12
        yield "m_ozel_dunya", lambda: M("ui.panels6", "WorldOptionsPanel")({}, lambda: None, mode="custom", seed_tools=s.sm.get_screen("enter")), 12
        yield "m_ad", lambda: M("ui.v1040_nameask", "NameAsk")("Dünyanın adı", "Yeni Dünya", lambda *a: None), 0
        return
    if what == "yaratici":
        for t in ("inv", "tools"):
            yield "y_" + t, panel("ui.v1044_creative", "CreativePanel44", tab=t), 0
        yield "y_duraklat", lambda: M("ui.pause", "PauseMenu")(gs), 0
        yield "y_canta", lambda: (gs._open_bag(), gs.panel)[1], 0
        yield "y_gercek", panel("ui.reality", "RealityPanel"), 6
        yield "y_hile", panel("ui.cheats38", "CheatsPanel"), 9
        yield "y_onay", panel("ui.creative", "ConfirmBox", "Bu alandaki bütün nesneler silinecek (yarıçap 8). Emin misin?", lambda: None), 0
        return
    if what == "istasyon":
        for k in ("workbench", "furnace", "anvil", "weapon_bench", "armor_bench", "leather_bench", "loom", "jewelry", "staff_bench", "arcane_desk",
                  "alchemy", "kitchen_bench", "cooking_pot", "oven", "stove", "smoker", "ember_grill", "drying_rack", "dye_vat", "stonecutter",
                  "carpenter", "mechanic", "compost_bin", "crystal_table", "water_filter43"):
            yield "i_" + k, panel("ui.craftpanel", "CraftPanel", k), 0
        return
    yield "o_oyun", lambda: None, 0
    yield "o_canta", lambda: (gs._open_bag(), gs.panel)[1], 0
    yield "o_kit", panel("ui.v1043_inv", "KitWindow"), 0
    yield "o_ekipman", panel("ui.equip38", "EquipmentWindow"), 0
    yield "o_kart", card, 0
    yield "o_ayrinti", bag_then(lambda p: M("ui.v1043_inv", "DetailCard")(gs, (setattr(p, "sel", 0), p)[1])), 0
    yield "o_uretim", panel("ui.craftpanel", "CraftPanel"), 0
    yield "o_duraklat", lambda: M("ui.pause", "PauseMenu")(gs), 0
    yield "o_ayarlar", lambda: s.open_settings_panel(gs), 9
    yield "o_saglik", panel("ui.healthui", "HealthPanel"), 0
    yield "o_gunluk", panel("ui.journal", "JournalPanel"), 10
    yield "o_harita", panel("ui.panels2", "MapPanel"), 0
    yield "o_takvim", panel("ui.v1043_calendar", "CalendarPanel"), 0
    yield "o_hayvan", pets, 0
    for c in ("PetName", "PetRelease", "PetGear", "PetBag"):
        yield "o_" + c, over(c), 0
    yield "o_market", lambda: gs.open_market(), 4
    yield "o_yetenek", panel("ui.skills", "SkillPanel"), 8
    yield "o_buyu", panel("ui.spellbook", "SpellBookPanel"), 10
    yield "o_ustalik", panel("ui.mastery_panel", "MasteryPanel"), 10
    yield "o_gelistir", panel("ui.gear_bench", "GearBenchPanel"), 6
    yield "o_ustaasa", panel("ui.staffui", "MasterStaffPanel"), 0
    yield "o_dovme", panel("ui.panels3", "ForgePanel", "anvil"), 0
    yield "o_efsun", panel("ui.v1043_ench", "EnchantPanel"), 0
    yield "o_buyuyaz", panel("ui.v1039_books", "SpellWritePanel"), 0
    yield "o_topluluk", panel("ui.v1037", "CommunityPanel"), 6
    yield "o_kur", panel("ui.v1037", "FoundPanel"), 1
    yield "o_koy", village, 0
    yield "o_konus", lambda: M("ui.panels4", "DialoguePanel")(gs, npc("farmer")), 0
    yield "o_ticaret", lambda: M("ui.panels4", "TradePanel")(gs, npc()), 0
    for k in ("chest", "shelf", "lock_chest", "icebox43", "safe43", "saddle_chest"):
        yield "o_depo_" + k, loot(k), 0
    yield "o_kilit", code, 0
    yield "o_ates", lambda: M("ui.panels", "CampfirePanel")(gs, place("campfire")), 0
    yield "o_asansor", lambda: M("ui.pause", "ElevatorPanel")(gs, place("elevator")), 0
    yield "o_vinc", lambda: M("ui.pause", "CranePanel")(gs, place("crane")), 0
    yield "o_isinlan", lambda: M("ui.v1040_teleport", "TeleportPanel")(gs, place("tp_station")), 0
    yield "o_yuk", lambda: M("ui.v1041_cargo", "CargoPanel")(gs, place("cargo_platform")), 0
    yield "o_yukkaldir", lambda: M("ui.v1041_cargo", "CargoLiftPanel")(gs, place("cargo_platform")), 0
    yield "o_plan", panel("ui.v1043_mats", "PlanPanel"), 0
    yield "o_malzeme", panel("ui.v1043_mats", "MaterialPanel", "wood_wall", lambda *a: None), 0
    yield "o_sohbet", panel("ui.multiplayer", "ChatPanel"), 0
    yield "o_evsahibi", panel("ui.multiplayer", "HostPanel"), 0
    yield "o_insa", lambda: gs.toggle_build(True), 0
    from game.game_state import Game as _G

    def dev():
        g = G()
        a = place("beam_sensor", 2, {"d": 0})
        for i, k in enumerate(("timer43", "latch43", "gate_and")):
            b = g.world.place(k, a["tx"], a["ty"] + 1 + i)
            g.do43("dev_link", a["id"], b["id"])
        return M("ui.v1044_dev", "DevPanel")(gs, a["id"])

    def kese():
        from game.items import ITEMS
        bag = max((k for k in ITEMS if ITEMS[k].get("bag_slots")), key=lambda k: ITEMS[k]["bag_slots"])
        G().equipment["bag"] = [bag, 1]
        return M("ui.v1043_inv", "KesePanel")(gs, -1)
    def bolum():
        from game.v1044 import chapters44 as C
        g = G()
        old = g.mode
        g.mode = "normal"
        try:
            w = M("ui.v1044_modes", "ChapterPanel")(gs)
        finally:
            pass
        return w
    yield "o_bolum", bolum, 0
    yield "o_modkart", panel("ui.v1044_modes", "ModeCard", "normal"), 0
    yield "o_devre", dev, 0
    yield "o_kese", kese, 0
    yield "o_karakter", panel("ui.panels5", "CharacterPanel"), 0
    yield "o_renk", lambda: M("ui.colorpicker", "RenklerPanel")(), 0
    yield "o_yigin", panel("ui.v1040_mp", "AccessPanel"), 0
    yield "o_olum", lambda: M("ui.panels", "DeathPanel")(gs), 0
