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

city_types = [9]
town_types = [8, 22, 30, 36, 37]
castle_types = [10, 23, 31]
fort_types = []
fort_types.extend(city_types)
fort_types.extend(town_types)
fort_types.extend(castle_types)

def is_fort(hex):
    return hex.type in fort_types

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

def get_path(a, b):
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
    
    print("from:", a)
    print("to:", b)
    open = []
    closed = []

    # open = {x: 1 for x in a.get_adjacent.all()}
    open = list(a.get_adjacent.all())
    for x in open:
        x.h = hex_distance(x, b)
        x.p = a
    open.sort(key=lambda x: x.h)

    end = None
    while True:
        if not open:
            break

        c = open.pop(0)
        if c == b:
            print("found")
            end = c
            break
        print("c:", c, c.h)
        closed.append(c)
        for x in c.get_adjacent.all():
            if x in open or x in closed:
                continue
            x.h = hex_distance(x, b)
            x.p = c
            open.append(x)
        open.sort(key=lambda x: x.h)

    path = []
    while c != a:
        print("path:", c, c.p)
        path.append(c)
        c = c.p
    path.append(a)
    path.reverse()

    r =  PathResult(path)
    r.open = open
    r.closed = closed
    return r
