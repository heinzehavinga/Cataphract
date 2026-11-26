from copy import copy
import math
from pathlib import Path
import random
import re

from django.conf import settings

hextypes = {
    0: "grassland",
    1: "forest",
    2: "woodlands",
    3: "hills",
    4: "hillforest",
    5: "mountain",
    6: "sea",
    7: "ocean",
    8: "town",
    9: "city",
    10: "castle",
    11: "fields",
    12: "swamp",
    13: "bog",
    14: "floodplane",
    15: "marsh",
    16: "snow",
    17: "snowforest",
    18: "snowwoodlands",
    19: "snowhills",
    20: "snowhillforest",
    21: "snowsea",
    22: "snowtown",
    23: "snowcastle",
    24: "desert",
    25: "deserthill",
    26: "desertdunes",
    27: "desertmesa",
    28: "desertoasis",
    29: "deserttribe",
    30: "deserttown",
    31: "desertcastle",
    32: "rainforest",
    36: "coasttowneast",
    37: "coasttownwest",
    38: "lighthouse",
    39: "lair",
    40: "farm",
}

weights = {
    # type: (weight, weight-on-road), # type name
    0: (2,1), # grassland
    1: (3,1), # forest
    2: (3,1), # woodlands
    3: (3,2), # hills
    4: (4,2), # hillforest
    5: (6,3), # mountain
    6: (0,0), # sea
    7: (0,0), # ocean
    8: (1,1), # town
    9: (1,1), # city
    10: (1,1), # castle
    11: (2,1), # fields
    12: (6,2), # swamp
    13: (6,2), # bog
    14: (2,1), # floodplane
    15: (6,2), # marsh
    16: (4,3), # snow
    17: (5,3), # snowforest
    18: (5,3), # snowwoodlands
    19: (5,4), # snowhills
    20: (5,4), # snowhillforest
    21: (0,0), # snowsea
    22: (1,1), # snowtown
    23: (1,1), # snowcastle
    24: (4,1), # desert
    25: (6,2), # deserthill
    26: (6,2), # desertdunes
    27: (4,1), # desertmesa
    28: (4,1), # desertoasis
    29: (3,1), # deserttribe
    30: (2,1), # deserttown
    31: (2,1), # desertcastle
    32: (6,2), # rainforest
    36: (1,1), # coasttowneast
    37: (1,1), # coasttownwest
    38: (1,1), # lighthouse
    39: (1,1), # lair
    40: (1,1), # farm
}

city_types = [9]
town_types = [8, 22, 30, 36, 37]
castle_types = [10, 23, 31]
fort_types = []
fort_types.extend(city_types)
fort_types.extend(town_types)
fort_types.extend(castle_types)

def is_fort(hex):
    return hex.type in fort_types

def hextype_to_weight(Hex):
    r = weights.get(Hex.type, None)
    if not r:
        raise ValueError(f"Unknown hex type: {Hex.type} for hex {Hex.x}, {Hex.y}: {Hex.type}")

    return r

def hex_distance(a, b):
    dX = abs(a.x - b.x) * .75
    aY = a.y
    bY = b.y
    if a.x%2 == 1:
        aY += .5
    if b.x%2 == 1:
        bY += .5
    dY = abs(aY - bY)
    distance = math.hypot(dX, dY)
    # return math.ceil(distance)
    return distance

def hextype_to_name(Hex):
    r = hextypes.get(Hex.type, None)
    if not r:
        raise ValueError(f"Unknown hex type: {Hex.type} for hex {Hex.x}, {Hex.y}: {Hex.type}")

    return r

def glob_re(pattern, path):
    all_files = [x.name for x in path.iterdir()]
    return list(filter(re.compile(pattern).match, all_files))

def get_tileset(tileset_name="wesnoth"):
    tileset = {}
    tileset_path = Path(settings.MEDIA_ROOT)/"tilesets"/tileset_name

    for key, name in hextypes.items():
        tileset[key] = []
        try:
            for p in glob_re(rf"{re.escape(name)}\d*\.png", tileset_path):
                tileset[key].append(f"tilesets/{tileset_name}/{p}")
        except Exception as e:
            pass
    return tileset


class PathResult:
    path = []
    weights = []
    length = None
    weight = None
    open = []
    closed = []
    map = None

    def __init__(self, path):
        self.path = path
        self.map = path[0].map
        self.length = len(path)
        self.weight = sum([x.w for x in path])

def get_path(a, b, roads_only=False):
    """
    Provide a starting hex A and a target hex B.
    The result is a list of hexes that lead from A to B.
    The result will be an Path object:
        Path.path: list of hexes that make up the path
        Path.weights: list of weight per hex transition
        Path.length: length of the path in hexes
        Path.weight: length of the path in weights.
    """

    if not a.map == b.map:
        raise ValueError(f"Cannot path hexes that are not on the same map: {a.Map} vs {b.Map}")

    h_factor = 2
    off_road_penalty = 0
    print("from:", a)
    print("to:", b)
    open = []
    closed = []
    a.w = 0
    a.h = hex_distance(a, b)

    print("==", a, "w:", 0, "h:", a.h, "==")
    for x, w in a.get_neighbours.items():
        x.w = w
        x.cw = w
        x.h = x.cw + (hex_distance(x, b) * h_factor)
        if w > 1:
            x.h += off_road_penalty
        x.p = a
        open.append(x)
        print("--", x, "w:", x.w, "h:", x.h, "--")

    open.sort(key=lambda x: x.h)

    while True:
        if not open:
            break

        c = open.pop(0)
        if c == b:
            print("found")
            break
        print("==", c, "w:", c.w, "h:", c.h, "==")
        closed.append(c)
        for x, w in c.get_neighbours.items():
            if x in open or x in closed:
                # If the considered hex is already known, check if the weight is lower if our current hex would be the parent
                if x in open:
                    x = open[open.index(x)]
                if x in closed:
                    x = closed[closed.index(x)]
                if (c.cw + w) < x.cw:
                    x.w = w
                    x.cw = c.cw + w
                    x.h = x.cw + (hex_distance(x, b) * h_factor)
                    x.p = c
                continue
            x.w = w
            x.cw = c.cw + w
            x.h = x.cw + (hex_distance(x, b) * h_factor)
            if w > 1:
                x.h += off_road_penalty
            x.p = c
            open.append(x)
            print("--", x, "w:", x.w, "cw:", x.cw, "h:", x.h, "--")
        open.sort(key=lambda x: x.h)

    path = []
    while c != a:
        print("path:", c, c.p, c.w)
        path.append(c)
        c = c.p
    path.append(a)
    path.reverse()

    r =  PathResult(path)
    r.open = open
    r.closed = closed
    print("!! total path weight:", r.weight)
    print("!! total path length:", r.length)
    return r
