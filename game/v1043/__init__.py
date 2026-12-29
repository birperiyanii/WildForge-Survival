"""1.0.0.4.3 "Dişli ve Yol". Her sistem kendi dosyasında; install(Game) bunları oyuna bağlar."""


def install(Game):
    from . import metals, fight43, enchant
    metals.install(Game)
    fight43.install(Game)
    enchant.install(Game)
