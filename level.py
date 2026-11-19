
TILE_HOUSE = 3
TILE_CHEST = 18
TILE_CHEST_OPEN = 19
TILE_HOUSE_FINAL = 23

ROAD_V = 1
ROAD_H = 5
CORNER_ES = 8
CORNER_WS = 9
CORNER_NE = 6
CORNER_NW = 10
T_NO_N = 14
T_NO_S = 11
T_NO_W = 13
T_NO_E = 15

FOREST_TILES = (2, 12, 4, 7)

WALKABLE_TILES = {ROAD_V, ROAD_H, CORNER_ES, CORNER_WS, CORNER_NE, CORNER_NW,
                  T_NO_N, T_NO_S, T_NO_W, T_NO_E,
                  TILE_HOUSE, TILE_CHEST, TILE_CHEST_OPEN, TILE_HOUSE_FINAL}

TILE_IMAGES = {
    0: "photo/tiles/grass.png",
    1: "photo/tiles/road.png",
    2: "photo/tiles/forest.png",
    3: "photo/tiles/house.png",
    4: "photo/tiles/stone.png",
    5: "photo/tiles/road_vert.png",
    6: "photo/tiles/road_turn1.png",
    7: "photo/tiles/weed.png",
    8: "photo/tiles/road_turn2.png",
    9: "photo/tiles/road_turn3.png",
    10: "photo/tiles/road_turn4.png",
    11: "photo/tiles/road_up.png",
    12: "photo/tiles/forest2.png",
    13: "photo/tiles/road_right.png",
    14: "photo/tiles/road_down.png",
    15: "photo/tiles/road_left.png",
    18: "photo/tiles/case.png",
    19: "photo/tiles/case2.png",
    23: "photo/tiles/house2.png",
}
