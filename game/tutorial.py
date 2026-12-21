"""v1.0.0.3.4 öğretici mod (Ayarlar > Genel). Yeni oyuncuya sırayla kısa görevler gösterir; her adım oyuncu
onu yapınca kendiliğinden geçer. İlerleme dünya kaydında tutulur."""

STEPS = (
    ("move", "Hareket etmek için sol alttaki kontrolcüyü sürükle."),
    ("wood", "Bir ağaca yaklaş ve Vur / Topla'ya basılı tut: 5 odun topla."),
    ("bag", "Alt barın sağındaki Çanta'ya dokunup çantanı aç."),
    ("axe", "Çantanın sağındaki Üretim bölümünden Basit Balta üret."),
    ("build", "Alt barın solundaki İnşa ile inşa moduna geç."),
    ("fire", "Geceler soğuk: Kamp Ateşi üretip yerleştir ve yanında ısın."),
)


class Tutorial:
    def __init__(self, data=None):
        data = data or {}
        self.step = int(data.get("step", 0))
        self.flags = set(data.get("flags", []))
        self.start = data.get("start")

    def to_save(self):
        return {"step": self.step, "flags": sorted(self.flags), "start": self.start}

    @property
    def done(self):
        return self.step >= len(STEPS)

    def text(self):
        if self.done:
            return ""
        return "Öğretici %d/%d: %s" % (self.step + 1, len(STEPS), STEPS[self.step][1])

    def flag(self, name):
        self.flags.add(name)

    def update(self, g):
        """Geçerli adım tamamlandıysa bir sonrakine geçer. True: adım değişti."""
        if self.done:
            return False
        p = g.player
        if self.start is None:
            self.start = [p.x, p.y]
        key = STEPS[self.step][0]
        ok = False
        if key == "move":
            ok = (p.x - self.start[0]) ** 2 + (p.y - self.start[1]) ** 2 > (32 * 3) ** 2
        elif key == "wood":
            ok = g.inventory.count("wood") >= 5
        elif key == "bag":
            ok = "bag" in self.flags
        elif key == "axe":
            ok = g.inventory.count("axe") > 0 or any(v and v[0] == "axe" for v in getattr(g, "equipment", {}).values())
        elif key == "build":
            ok = "build" in self.flags or g.build is not None
        elif key == "fire":
            ok = "fire" in self.flags
        if ok:
            self.step += 1
            return True
        return False
