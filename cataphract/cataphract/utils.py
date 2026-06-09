from copy import copy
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
    print("from", a, "  to  ", b)
    open = set()
    closed = set()
    hexes = {a.id: a, b.id: b}

    for n in a.get_adjacent:
        n.parent = a
        n.distance = 1
        n.hereusement = abs(b.x - n.x) + abs(b.y - n.y)
        hexes[n.id] = n
        open.add(n.id)
    
    goal = None

    while open:
        print(open)
        sorted_open = list(open)
        sorted_open.sort(key=lambda x: hexes[x].hereusement, reverse=False)
        o = hexes[sorted_open[0]]
        print(f"o.o at [{o.x},{o.y}]", o.hereusement, o.distance)
        open.remove(o.id)
        closed.add(o.id)
        if o.x == b.x and o.y == b.y:
            goal = o
            break
        else:
            for n in o.get_adjacent:
                if n.id in hexes:
                    n = hexes[n.id]
                else:
                    hexes[n.id] = n

                if n.id in closed:
                    print("N in closed!", f"[{n.x}, {n.y}]")
                    print("N in closed!", f"[{n.x}, {n.y}]", n.distance)
                    if n.distance > (o.distance + 1):
                        n.distance = o.distance + 1
                        n.parent = o
                        print("N updated!", f"[{n.x}, {n.y}]", n.distance)
                    continue
                if n.id in open:
                    print("N in open!", n.id, f"[{n.x}, {n.y}]")
                    print("N in open!", n.distance)
                    continue
                n.distance = o.distance + 1
                n.parent = o
                n.hereusement = abs(b.x - n.x) + abs(b.y - n.y)
                open.add(n.id)
    
    distance = 0
    while goal.x != a.x and goal.y != a.y:
        distance += 1
        goal = goal.parent
    print("done", distance)
    return distance
        
    # # return (abs(a.x - b.x) + abs(a.y - b.y)) / 2
    # dX = abs(a.x - b.x) * 0.75
    # dY = abs(a.y - b.y)
    # print(a, b, dX, dY)
    # if dX > 0 and dY > 0:
    #     print("  dY - 1")
    #     dY -= 1
    # return dX + dY
    #     # for a in hex.get_adjacent():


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
    tileset_path = Path(settings.MEDIA_ROOT)/'tilesets'/tileset_name

    for key, name in hextypes.items():
        tileset[key] = []
        try:
            for p in glob_re(rf"{re.escape(name)}\d*\.png", tileset_path):
                tileset[key].append(f"tilesets/{tileset_name}/{p}")
        except Exception as e:
            pass
    return tileset
