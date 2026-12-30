"""1.0.0.4.4 hata yalıtımı (kullanıcı 30 Aralık 2026: "Oyun sürekli ya donuyor ya siyah ekran veriyor").

Bir karedeki tek hata oyunu durdurmasın: her bölüm kendi içinde yakalanır, öbürleri çalışmayı sürdürür. Aynı hata bir
kez kayda geçer (crash.log), sayısı tutulur. Testlerde WF_STRICT=1 ile hata gizlenmez."""

import os
import sys
import time
import traceback

STRICT = bool(os.environ.get("WF_STRICT"))
SINK = [None]                                          # uygulama açılınca log_crash bağlanır
SEEN = {}                                              # hata anahtarı -> [sayı, ilk an, bölüm]


def oops(where):
    """Yakalanan hatayı kaydeder. except bloğunun içinde çağrılır."""
    if STRICT:
        raise
    et, ev, tb = sys.exc_info()
    last = traceback.extract_tb(tb)[-1] if tb is not None else None
    key = (where, et.__name__ if et else "", last.filename if last else "", last.lineno if last else 0)
    r = SEEN.get(key)
    if r is not None:
        r[0] += 1
        return r[0]
    SEEN[key] = [1, time.time(), where]
    text = "[%s]\n%s" % (where, traceback.format_exc())
    if SINK[0] is not None:
        try:
            SINK[0](text)
        except Exception:
            pass
    else:
        sys.stderr.write(text)
    return 1


def safe(where, fn, *a, **kw):
    """fn'i çalıştırır; hata olursa kaydeder ve None döner."""
    try:
        return fn(*a, **kw)
    except Exception:
        oops(where)
        return None
