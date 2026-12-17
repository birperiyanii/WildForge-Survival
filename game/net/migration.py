"""v1.1.1 Host devri (Beta) — kullanıcı kararı 2026-12-17: Host ayrılınca misafir Host olur.

Host, misafir bağlıyken her MIG_INTERVAL saniyede bir dünyanın TAM kaydını ("mig" mesajı, şifreli bağlantıdan)
misafire gönderir. Host beklenmedik şekilde düşer ya da kapanırsa misafir "Devral" der:
- Son tam kayıttan dünya kurulur (yalnız görünen bölge değil: köyler, hayvanlar, katmanlar, bosslar, görevler).
- Misafirin karakteri ana oyuncu olur (konum, çanta, ekipman, sağlık; tam kayıttan sonra değişen konum,
  çanta ve sağlık misafirin canlı durumundan alınır).
- Eski Host'un karakteri yeni dünyada "kayıtlı misafir" olarak saklanır: yeni Host onu davet edince
  eski Host kaldığı yerden misafir olarak devam eder.
Kayıp: son tam kayıttan sonraki dünya değişiklikleri (en fazla MIG_INTERVAL sn) misafirin gördüğü kadarıyla gelir;
tam kayıt hiç gelmediyse eski yönteme (misafirin elindeki görünür kopya) düşülür."""
import copy

MIG_INTERVAL = 45.0
MAIN_KEYS = ("player", "inventory", "hotbar_index", "combat", "health", "craft_queue")


def swap_roles(save, guest_name, host_name, live=None):
    """Host'un tam kaydını misafir merkezli kayda çevirir. live: misafirin canlı durumu (ClientGame'den)."""
    d = copy.deepcopy(save)
    guests = dict(d.get("guests") or {})
    me = guests.pop(guest_name, None)
    if me is None:
        return None
    v050 = d.setdefault("v050", {})
    old_host = {"name": host_name, "token": "", "player": d.get("player", {}),
                "inventory": d.get("inventory", []), "hotbar_index": d.get("hotbar_index", 0),
                "combat": d.get("combat", {}), "health": d.get("health", {}),
                "craft_queue": d.get("craft_queue", []), "deep_sleep": v050.get("deep_sleep") or {},
                "look": dict((v050.get("transport") or {}).get("look") or {})}
    for k in MAIN_KEYS:
        if k in me:
            d[k] = me[k]
    if isinstance(me.get("deep_sleep"), dict):
        v050["deep_sleep"] = me["deep_sleep"]
    if isinstance(me.get("look"), dict):
        v050.setdefault("transport", {})["look"] = me["look"]
    if live:
        for k in ("player", "inventory", "health"):
            if live.get(k):
                d[k] = live[k]
    d.pop("spawn_bed", None)                      # Host'un yatağı yeni Host'un doğma noktası değildir
    guests[host_name] = old_host
    d["guests"] = guests
    d["world_name"] = (d.get("world_name") or "Dünya") + " (devralındı)"
    return d
