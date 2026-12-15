"""v0.5.1 yol bulma: karo ızgarasında sınırlı A* (evcil hayvanlar ve köylüler).

Doğrudan yürüyüş engele takıldığında kullanılır. Arama alanı ve düğüm sayısı sınırlıdır (telefonda bir karede
birkaç milisaniye). Sonuç, karo merkezlerinden oluşan ara noktalar listesidir; hiç yol yoksa None."""

import heapq

from .config import TILE

DIRS = ((1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
        (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414))


def find_path(world, sx, sy, gx, gy, max_nodes=900, radius=28):
    """(sx, sy) → (gx, gy) piksel. Dönen: [(px, py), ...] ara noktalar (başlangıç hariç) ya da None."""
    s = (int(sx // TILE), int(sy // TILE))
    g = (int(gx // TILE), int(gy // TILE))
    if s == g:
        return [(gx, gy)]
    if abs(s[0] - g[0]) > radius or abs(s[1] - g[1]) > radius:
        return None
    blocked = world.tile_blocked
    if blocked(*g):                          # hedef karo doluysa en yakın boş komşuya git
        for dx, dy, _ in DIRS:
            if not blocked(g[0] + dx, g[1] + dy):
                g = (g[0] + dx, g[1] + dy)
                break
        else:
            return None

    def h(n):
        dx, dy = abs(n[0] - g[0]), abs(n[1] - g[1])
        return max(dx, dy) + 0.414 * min(dx, dy)
    openq = [(h(s), 0.0, s)]
    came = {s: None}
    cost = {s: 0.0}
    n = 0
    x0, x1 = min(s[0], g[0]) - radius // 2, max(s[0], g[0]) + radius // 2
    y0, y1 = min(s[1], g[1]) - radius // 2, max(s[1], g[1]) + radius // 2
    while openq:
        _, c, cur = heapq.heappop(openq)
        if cur == g:
            break
        if c > cost.get(cur, 1e18):
            continue
        n += 1
        if n > max_nodes:
            return None
        for dx, dy, w in DIRS:
            nx, ny = cur[0] + dx, cur[1] + dy
            if not (x0 <= nx <= x1 and y0 <= ny <= y1) or blocked(nx, ny):
                continue
            if dx and dy and (blocked(cur[0] + dx, cur[1]) or blocked(cur[0], cur[1] + dy)):
                continue                     # köşeden kesme yok (engele sürtünmesin)
            nc = c + w
            nb = (nx, ny)
            if nc < cost.get(nb, 1e18):
                cost[nb] = nc
                came[nb] = cur
                heapq.heappush(openq, (nc + h(nb), nc, nb))
    if g not in came:
        return None
    path = []
    cur = g
    while cur is not None and cur != s:
        path.append(((cur[0] + 0.5) * TILE, (cur[1] + 0.5) * TILE))
        cur = came[cur]
    path.reverse()
    return _smooth(world, (sx, sy), path)


def _smooth(world, start, path):
    """Görüş hattı açık olan ara noktaları atlar (daha doğal yürüyüş)."""
    if len(path) < 3:
        return path
    out = []
    cur = start
    i = 0
    while i < len(path):
        j = len(path) - 1
        while j > i and not line_clear(world, cur, path[j]):
            j -= 1
        out.append(path[j])
        cur = path[j]
        i = j + 1
    return out


def line_clear(world, a, b):
    ax, ay = a
    bx, by = b
    d = max(abs(bx - ax), abs(by - ay)) / (TILE * 0.5)
    steps = max(1, int(d))
    for k in range(1, steps + 1):
        x = ax + (bx - ax) * k / steps
        y = ay + (by - ay) * k / steps
        if world.tile_blocked(int(x // TILE), int(y // TILE)):
            return False
    return True


def waypoint(world, ent, tx, ty, now, radius=28):
    """Varlık (evcil hayvan, köylü) için bir sonraki ara nokta. Hedef görünüyorsa doğrudan hedef; değilse
    A* yolu (saniyede en çok bir kez yeniden hesaplanır, hedef 2 karodan fazla kaymışsa da)."""
    if line_clear(world, (ent.x, ent.y), (tx, ty)):
        ent._path = None
        return tx, ty
    path = getattr(ent, "_path", None)
    goal = getattr(ent, "_path_goal", None)
    moved = goal is None or abs(goal[0] - tx) + abs(goal[1] - ty) > 2 * TILE
    if path is None or moved or now - getattr(ent, "_path_at", -9) > 1.0 and not path:
        if now - getattr(ent, "_path_at", -9) < 0.35 and not moved:
            return tx, ty
        ent._path = path = find_path(world, ent.x, ent.y, tx, ty, radius=radius) or []
        ent._path_at = now
        ent._path_goal = (tx, ty)
    while path and (path[0][0] - ent.x) ** 2 + (path[0][1] - ent.y) ** 2 < (TILE * 0.35) ** 2:
        path.pop(0)
    if path:
        return path[0]
    return tx, ty
