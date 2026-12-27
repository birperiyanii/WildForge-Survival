"""1.0.0.4.2 "Kayıp Tapınaklar". Her sistem kendi dosyasında; install(Game) bunları oyuna bağlar."""


def install(Game):
    from . import sites
    sites.install(Game)
