"""1.0.0.4.3 "Dişli ve Yol". Her sistem kendi dosyasında; install(Game) bunları oyuna bağlar."""


def install(Game):
    from . import metals, fight43, enchant, woods43, blocks43, travel43, plans43, slots43, quick43, chests43, calendar43, farm43, moon43, mech43, maps43, walls43, ruins43, piles43, dyes43, easy43, bigrocks43, look43, ever_hooks, ooze43
    from ..net import sync43
    sync43.install(Game)
    metals.install(Game)
    fight43.install(Game)
    enchant.install(Game)
    woods43.install(Game)
    blocks43.install(Game)
    travel43.install(Game)
    plans43.install(Game)
    chests43.install(Game)
    calendar43.install(Game)
    farm43.install(Game)
    moon43.install(Game)
    mech43.install(Game)
    maps43.install(Game)
    walls43.install(Game)
    ruins43.install(Game)
    piles43.install(Game)
    dyes43.install(Game)
    from ..v1044 import handcraft
    handcraft.register()
    easy43.install(Game)
    bigrocks43.install(Game)
    ever_hooks.install(Game)
    ooze43.install(Game)
