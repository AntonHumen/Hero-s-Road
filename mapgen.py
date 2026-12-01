import random
from collections import deque
from dataclasses import dataclass, field

from level import (CORNER_ES, CORNER_NE, CORNER_NW, CORNER_WS, FOREST_TILES, ROAD_H,
                   ROAD_V, T_NO_E, T_NO_N, T_NO_S, T_NO_W, TILE_CHEST, TILE_HOUSE)

DEFAULT_WIDTH, DEFAULT_HEIGHT = 61, 51
FILL_RANGE = (0.40, 0.55)
LOOP_RATIO = 0.12
DFS_BIAS = 0.75
ENEMY_RANGE = (14, 18)
CHEST_RANGE = (12, 16)
SAFE_DISTANCE = 5
OBJECT_SPACING = 3

N, E, S, W = 1, 2, 4, 8
ROAD_BY_MASK = {
    N | S: ROAD_V, E | W: ROAD_H,
    E | S: CORNER_ES, W | S: CORNER_WS, N | E: CORNER_NE, N | W: CORNER_NW,
    E | W | S: T_NO_N, E | W | N: T_NO_S, N | S | E: T_NO_W, N | S | W: T_NO_E,
    N: ROAD_V, S: ROAD_V, E: ROAD_H, W: ROAD_H,
}
DIRS = ((0, -1, N), (1, 0, E), (0, 1, S), (-1, 0, W))


@dataclass
class Level:
    grid: list
    under: dict
    spawn: tuple
    house: tuple
    width: int
    height: int
    seed: object = None
    enemies: list = field(default_factory=list)
    chests: list = field(default_factory=list)


def _odd(value, minimum):
    value = max(value, minimum)
    return value if value % 2 == 1 else value + 1


def _ring_nodes(width, height):
    top = [(x, 0) for x in range(0, width, 2)]
    right = [(width - 1, y) for y in range(2, height, 2)]
    bottom = [(x, height - 1) for x in range(width - 3, -1, -2)]
    left = [(0, y) for y in range(height - 3, 1, -2)]
    return top + right + bottom + left


def _connector(a, b):
    return (a[0] + b[0]) // 2, (a[1] + b[1]) // 2


def generate_level(enemy_tiles, width=DEFAULT_WIDTH, height=DEFAULT_HEIGHT, seed=None,
                   enemy_count=None, chest_count=None):
    if not enemy_tiles:
        raise ValueError("enemy_tiles не може бути порожнім")
    rng = random.Random(seed)
    width, height = _odd(width, 15), _odd(height, 15)

    ring = _ring_nodes(width, height)
    interior = {(x, y) for x in range(2, width - 2, 2) for y in range(2, height - 2, 2)}
    included = set(ring)
    deg = {n: 0 for n in ring}
    edges = set()

    def neighbors(node):
        x, y = node
        for dx, dy, _ in DIRS:
            nx, ny = x + 2 * dx, y + 2 * dy
            if 0 <= nx < width and 0 <= ny < height:
                yield (nx, ny)

    def connect(a, b):
        edges.add(frozenset((a, b)))
        deg[a] = deg.get(a, 0) + 1
        deg[b] = deg.get(b, 0) + 1

    for i, node in enumerate(ring):
        connect(node, ring[(i + 1) % len(ring)])

    target = int(len(interior) * rng.uniform(*FILL_RANGE))
    active, added = list(ring), 0
    while active and added < target:
        i = len(active) - 1 if rng.random() < DFS_BIAS else rng.randrange(len(active))
        a = active[i]
        options = [b for b in neighbors(a) if b in interior and b not in included]
        if deg[a] >= 3 or not options:
            active.pop(i)
            continue
        b = rng.choice(options)
        connect(a, b)
        included.add(b)
        added += 1
        active.append(b)

    inner = [n for n in included if n in interior]
    attempts = int(len(inner) * LOOP_RATIO) * 12
    loops = int(len(inner) * LOOP_RATIO)
    while attempts > 0 and loops > 0:
        attempts -= 1
        a = rng.choice(inner)
        b = rng.choice(list(neighbors(a)))
        if b not in included or frozenset((a, b)) in edges or deg[a] >= 3 or deg[b] >= 3:
            continue
        connect(a, b)
        loops -= 1

    road = set(included)
    for edge in edges:
        a, b = tuple(edge)
        road.add(_connector(a, b))

    def mask(cell):
        x, y = cell
        return sum(bit for dx, dy, bit in DIRS if (x + dx, y + dy) in road)

    road_tile = {cell: ROAD_BY_MASK[mask(cell)] for cell in road}

    leaves = [n for n in included if deg[n] == 1]
    if not leaves:
        leaves = [n for n in included if n in interior] or list(included)
    house = rng.choice(sorted(leaves))
    spawn = next((house[0] + dx, house[1] + dy) for dx, dy, _ in DIRS
                 if (house[0] + dx, house[1] + dy) in road)

    def distances(start):
        dist, queue = {start: 0}, deque([start])
        while queue:
            x, y = queue.popleft()
            for dx, dy, _ in DIRS:
                nxt = (x + dx, y + dy)
                if nxt in road and nxt not in dist:
                    dist[nxt] = dist[(x, y)] + 1
                    queue.append(nxt)
        return dist

    dist = distances(spawn)
    far = max(dist.values()) or 1

    taken = {house, spawn}
    objects = []

    def far_enough(cell, spacing):
        return all(abs(cell[0] - o[0]) + abs(cell[1] - o[1]) >= spacing for o in objects)

    def pick(cells, spacing_options=(OBJECT_SPACING, 2, 1)):
        rng.shuffle(cells)
        for spacing in spacing_options:
            for cell in cells:
                if cell not in taken and far_enough(cell, spacing):
                    return cell
        return None

    n_chests = chest_count if chest_count is not None else rng.randint(*CHEST_RANGE)
    n_enemies = enemy_count if enemy_count is not None else rng.randint(*ENEMY_RANGE)

    safe = [c for c in road if dist.get(c, 0) > SAFE_DISTANCE]
    chests, enemies = [], []
    count = len(enemy_tiles)

    def add_chest(cell):
        chests.append(cell)
        taken.add(cell)
        objects.append(cell)

    def add_enemy(cell):
        level_ratio = min(0.999, max(0.0, dist[cell] / far + rng.uniform(-0.3, 0.3)))
        enemies.append((cell[0], cell[1], enemy_tiles[int(level_ratio * count)]))
        taken.add(cell)
        objects.append(cell)

    n_chests = chest_count if chest_count is not None else rng.randint(*CHEST_RANGE)
    n_enemies = enemy_count if enemy_count is not None else rng.randint(*ENEMY_RANGE)

    dead_ends = sorted(n for n in leaves if n != house)
    rng.shuffle(dead_ends)
    for cell in dead_ends:
        near_start = dist.get(cell, 0) <= SAFE_DISTANCE
        chests_full = chest_count is not None and len(chests) >= chest_count
        enemies_full = enemy_count is not None and len(enemies) >= enemy_count
        if chests_full and enemies_full:
            break
        if near_start or enemies_full:
            if chests_full:
                continue
            add_chest(cell)
        elif chests_full:
            add_enemy(cell)
        elif len(chests) < n_chests and rng.random() < 0.5:
            add_chest(cell)
        else:
            add_enemy(cell)

    while len(chests) < n_chests:
        cell = pick([c for c in safe if c not in taken])
        if cell is None:
            break
        add_chest(cell)

    while len(enemies) < n_enemies:
        cell = pick([c for c in safe if c not in taken])
        if cell is None:
            break
        add_enemy(cell)

    grid = [[rng.choice(FOREST_TILES) for _ in range(width)] for _ in range(height)]
    for (x, y), tile in road_tile.items():
        grid[y][x] = tile
    under = {}
    for x, y in chests:
        under[(x, y)] = road_tile[(x, y)]
        grid[y][x] = TILE_CHEST
    for x, y, tile in enemies:
        under[(x, y)] = road_tile[(x, y)]
        grid[y][x] = tile
    under[house] = road_tile[house]
    grid[house[1]][house[0]] = TILE_HOUSE

    return Level(grid=grid, under=under, spawn=spawn, house=house, width=width, height=height,
                 seed=seed, enemies=enemies, chests=chests)
