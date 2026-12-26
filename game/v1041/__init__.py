"""1.0.0.4.1 "Karanlık Derinlikler". Her sistem kendi dosyasında; install(Game) bunları oyuna bağlar."""


def install(Game):
    from . import living
    living.install(Game)
    from . import hotzone
    hotzone.install(Game)
    from . import cargo
    cargo.install(Game)
    from . import npcwin
    npcwin.install(Game)
    from ..net import sync41
    sync41.install(Game)
