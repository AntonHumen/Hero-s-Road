import unittest
from collections import deque

import level
from mapgen import (CHEST_RANGE, DEFAULT_HEIGHT, DEFAULT_WIDTH, DIRS, ENEMY_RANGE, ROAD_BY_MASK,
                    SAFE_DISTANCE, generate_level)

ENEMIES = [21, 16, 20, 17, 22]


def walkable_cells(lv):
    return {(x, y) for y, row in enumerate(lv.grid) for x, t in enumerate(row)
            if t not in level.FOREST_TILES}


def bfs(lv, start):
    cells = walkable_cells(lv)
    dist, queue = {start: 0}, deque([start])
    while queue:
        x, y = queue.popleft()
        for dx, dy, _ in DIRS:
            nxt = (x + dx, y + dy)
            if nxt in cells and nxt not in dist:
                dist[nxt] = dist[(x, y)] + 1
                queue.append(nxt)
    return dist


class MapGenTests(unittest.TestCase):
    def levels(self, count=60):
        return [generate_level(ENEMIES, seed=s) for s in range(count)]

    def test_default_map_is_big(self):
        lv = generate_level(ENEMIES, seed=1)
        self.assertEqual((lv.width, lv.height), (DEFAULT_WIDTH, DEFAULT_HEIGHT))
        self.assertGreaterEqual(DEFAULT_WIDTH * DEFAULT_HEIGHT, 3000)

    def test_dimensions(self):
        lv = generate_level(ENEMIES, width=31, height=27, seed=1)
        self.assertEqual((len(lv.grid), len(lv.grid[0])), (27, 31))
        even = generate_level(ENEMIES, width=30, height=26, seed=1)
        self.assertEqual((len(even.grid), len(even.grid[0])), (27, 31))

    def test_same_seed_same_map_and_different_seeds_differ(self):
        a, b = generate_level(ENEMIES, seed=7), generate_level(ENEMIES, seed=7)
        self.assertEqual(a.grid, b.grid)
        self.assertNotEqual(a.grid, generate_level(ENEMIES, seed=8).grid)

    def test_everything_walkable_is_reachable_from_spawn(self):
        for lv in self.levels():
            self.assertEqual(set(bfs(lv, lv.spawn)), walkable_cells(lv), f"seed {lv.seed}")

    def test_no_four_way_junctions(self):
        for lv in self.levels():
            cells = walkable_cells(lv)
            for x, y in cells:
                n = sum((x + dx, y + dy) in cells for dx, dy, _ in DIRS)
                self.assertLessEqual(n, 3, f"seed {lv.seed} cell {(x, y)}")

    def test_road_images_match_neighbors(self):
        for lv in self.levels(60):
            cells = walkable_cells(lv)
            for (x, y) in cells:
                bits = sum(bit for dx, dy, bit in DIRS if (x + dx, y + dy) in cells)
                expected = ROAD_BY_MASK[bits]
                tile = lv.grid[y][x]
                if (x, y) in lv.under:
                    self.assertEqual(lv.under[(x, y)], expected)
                else:
                    self.assertEqual(tile, expected, f"seed {lv.seed} {(x, y)}")

    def test_single_house_next_to_spawn(self):
        for lv in self.levels(60):
            houses = [(x, y) for y, row in enumerate(lv.grid) for x, t in enumerate(row) if t == level.TILE_HOUSE]
            self.assertEqual(houses, [lv.house])
            self.assertEqual(abs(lv.spawn[0] - lv.house[0]) + abs(lv.spawn[1] - lv.house[1]), 1)
            self.assertNotIn(lv.grid[lv.spawn[1]][lv.spawn[0]], level.FOREST_TILES)

    def test_object_counts_and_tiles(self):
        for lv in self.levels(60):
            self.assertTrue(CHEST_RANGE[0] - 2 <= len(lv.chests), f"seed {lv.seed}: {len(lv.chests)}")
            self.assertTrue(ENEMY_RANGE[0] - 2 <= len(lv.enemies), f"seed {lv.seed}: {len(lv.enemies)}")
            for x, y, tile in lv.enemies:
                self.assertIn(tile, ENEMIES)
                self.assertEqual(lv.grid[y][x], tile)
                self.assertIn((x, y), lv.under)
            for x, y in lv.chests:
                self.assertEqual(lv.grid[y][x], level.TILE_CHEST)

    def test_no_enemies_near_start(self):
        for lv in self.levels(60):
            dist = bfs(lv, lv.spawn)
            for x, y, _ in lv.enemies:
                self.assertGreater(dist[(x, y)], SAFE_DISTANCE)

    def test_harder_enemies_are_farther_on_average(self):
        near, far = [], []
        for lv in self.levels(100):
            dist = bfs(lv, lv.spawn)
            for x, y, tile in lv.enemies:
                (near if tile == ENEMIES[0] else far if tile == ENEMIES[-1] else []).append(dist[(x, y)])
        self.assertGreater(sum(far) / len(far), sum(near) / len(near))

    def test_custom_counts_and_validation(self):
        lv = generate_level(ENEMIES, seed=3, enemy_count=4, chest_count=2)
        self.assertEqual((len(lv.enemies), len(lv.chests)), (4, 2))
        with self.assertRaises(ValueError):
            generate_level([])

    def test_every_dead_end_has_enemy_or_chest(self):
        for lv in self.levels(60):
            cells = walkable_cells(lv)
            occupied = {(x, y) for x, y, _ in lv.enemies} | set(lv.chests) | {lv.house}
            for x, y in cells:
                n = sum((x + dx, y + dy) in cells for dx, dy, _ in DIRS)
                if n == 1:
                    self.assertIn((x, y), occupied, f"seed {lv.seed} dead end {(x, y)}")

    def test_ring_road_exists(self):
        lv = generate_level(ENEMIES, seed=5)
        cells = walkable_cells(lv)
        for x in range(lv.width):
            self.assertIn((x, 0), cells)
            self.assertIn((x, lv.height - 1), cells)
        for y in range(lv.height):
            self.assertIn((0, y), cells)
            self.assertIn((lv.width - 1, y), cells)


if __name__ == "__main__":
    unittest.main()
