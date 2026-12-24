"""1.0.0.4 "Yirmi Dört Diyar". Her sistem kendi dosyasında; install(Game) bunları oyuna bağlar."""


def install(Game):
    from . import caveheight
    caveheight.install(Game)
    from . import speeds
    speeds.install(Game)
    from . import oldmines
    oldmines.install(Game)
    from . import digloot
    digloot.install(Game)
    from . import kitparity
    kitparity.install(Game)
    from . import feedback
    feedback.install(Game)
