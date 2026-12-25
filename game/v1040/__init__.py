"""1.0.0.4 "Yirmi Dört Diyar". Her sistem kendi dosyasında; install(Game) bunları oyuna bağlar."""


def install(Game):
    from . import powder
    powder.install()
    from . import caveheight
    caveheight.install(Game)
    from . import speeds
    speeds.install(Game)
    from . import temper
    temper.install(Game)
    from . import oldmines
    oldmines.install(Game)
    from . import digloot
    digloot.install(Game)
    from . import kitparity
    kitparity.install(Game)
    from . import feedback
    feedback.install(Game)
    from . import meteor
    meteor.install(Game)
    from . import teleport
    teleport.install(Game)
    from . import storms
    storms.install(Game)
    from . import gear_fx
    gear_fx.install(Game)
    from . import groupsleep
    groupsleep.install(Game)
    from ..net import sync40
    sync40.install(Game)
