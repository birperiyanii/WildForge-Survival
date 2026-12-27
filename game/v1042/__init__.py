"""1.0.0.4.2 "Kayıp Tapınaklar". Her sistem kendi dosyasında; install(Game) bunları oyuna bağlar."""


def install(Game):
    from . import dive
    from . import temples  # noqa: F401  (üreticileri kaydeder: tapınak ve devasa yapılar önceliklidir)
    from . import sites
    sites.install(Game)
    from . import mechanics
    mechanics.install(Game)
    from . import uniq
    uniq.install(Game)
    dive.install(Game)
    from . import persona
    persona.register()
    persona.install(Game)
    from . import toggles
    toggles.install(Game)
    from . import sefer
    sefer.install(Game)
