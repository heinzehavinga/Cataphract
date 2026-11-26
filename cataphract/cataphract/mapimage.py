#Make this generate the maps for Commander (+world map)

#Drawn all hexes in scout range using current hex information.
# All know hexes outside scout range through ObservedHex.
# Make more transparant/grey based on time since last seen?

from cataphract.models import Commander, Map, Faction, Region
from django.conf import settings
from .utils import PathResult, hex_distance, hextypes
from PIL import Image, ImageDraw
import math
import random
from pathlib import Path

def get_tileset(tileset_name="wesnoth"):
    tileset = {}
    tileset_path = Path(settings.MEDIA_ROOT)/'tilesets'/tileset_name

    for key, name in hextypes.items():
        try:
            # print(key, name)
            files = list(tileset_path.glob(f'{name}*.png'))
            for p in files:
                tileset[f"tilesets/{tileset_name}/{p.name}"] = Image.open(p).convert("RGBA")
                # print("  ", p.name)
        except Exception as e:
            # print("  ", name, "missing")
            # print(e)
            pass
    return tileset

def create_hexagon(size=72, color=(128, 0, 128)):
    # Create a blank image with transparent background
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Calculate hexagon points (flat top)
    half = size // 2
    quarter = size // 4
    points = [
        (quarter, 0),
        (quarter + half, 0),
        (size, half),
        (quarter + half, size),
        (quarter, size), 
        (0, half),
    ]

    # Draw the hexagon
    draw.polygon(points, fill=color)
    return img

def create_text(txt, color=(255, 255, 255, 255), size=72):
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    draw.text([size/4 + 2, size-12], txt, fill=color)
    return img

def create_hex_border(size=72, colors=None):
    # Create a blank image with transparent background
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Calculate hexagon points (flat top)
    half = size // 2
    quarter = size // 4
    points = [
        (quarter+1, 0),
        (quarter + half -2, 0),
        (size -2, half),
        (quarter + half -2, size -1),
        (quarter+1, size -1), 
        (1, half),
        (quarter, 0),  # Same as the first.
    ]

    # Draw the hexagon
    for i in range(0, 6):
        draw.line((points[i], points[i+1]), fill=colors[i], width=2)
    return img

def create_hex_cross(size=72, colors=None):
    # Create a blank image with transparent background
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    half = size // 2
    quarter = size // 4
    
    # Draw six lines from center to middle of edge
    draw.line(((half+1, half-1), (half+1, 0)), fill=colors[0], width=2)
    draw.line(((half, half), (size*.88, quarter)), fill=colors[1], width=2)
    draw.line(((half, half), (size*.88, half+quarter)), fill=colors[2], width=2)
    draw.line(((half, half), (half, size)), fill=colors[3], width=2)
    draw.line(((half, half), (size*.12, half+quarter)), fill=colors[4], width=2)
    draw.line(((half, half), (size*.12, quarter)), fill=colors[5], width=2)

    return img

def render_map(map: Map) -> Image:
    size = 72
    tileset = get_tileset()

    # Make bitmap at correct size
    target = Image.new("RGB", (math.ceil(map.width*(size*.75)+size*.25), math.ceil((map.height+.5)*size)), (255, 255, 255))
    for hex in map.hexes.all():
        x = hex.x * (size*.75)
        y = hex.y * size
        if hex.x%2==1:
            y += size/2
        if hex.tile in tileset.keys():
            img = tileset[hex.tile]
            y -= math.floor((img.size[1] - size)/2)
            x -= math.floor((img.size[0] - size)/2)
            target.paste(img, (math.ceil(x), math.ceil(y)), img)
    return target

def render_region_layer(map: Map) -> Image:
    size = 72
    region_colors = {}

    # Make bitmap at correct size
    target = Image.new("RGBA", (math.ceil(map.width*(size*.75)+size*.25), math.ceil((map.height+.5)*size)), (255, 255, 255, 0))
    for hex in map.hexes.all():
        x = hex.x * (size*.75)
        y = hex.y * size
        if hex.x%2==1:
            y += size/2
        
        if not hex.region in region_colors:
            region_colors[hex.region] = (random.randrange(0, 255), random.randrange(0, 255), random.randrange(0, 255))
        img = create_hexagon(size=size, color=region_colors[hex.region])
        y -= math.floor((img.size[1] - size)/2)
        x -= math.floor((img.size[0] - size)/2)
        target.paste(img, (math.ceil(x), math.ceil(y)), img)
    return target

def render_region_bounds_layer(map: Map) -> Image:
    size = 72

    # Make bitmap at correct size
    target = Image.new("RGBA", (math.ceil(map.width*(size*.75)+size*.25), math.ceil((map.height+.5)*size)), (255, 255, 255, 0))
    for hex in map.hexes.all():
        x = hex.x * (size*.75)
        y = hex.y * size
        if hex.x%2==1:
            y += size/2

        colors = [(0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0)]
        for i, n in hex.get_sorted_adjacent.items():
            if n.region != hex.region:
                colors[i] = (64, 64, 64, 255)
        img = create_hex_border(size=size, colors=colors)
        y -= math.floor((img.size[1] - size)/2)
        x -= math.floor((img.size[0] - size)/2)
        target.paste(img, (math.ceil(x), math.ceil(y)), img)
    return target

def render_faction_layer(map: Map) -> Image:
    size = 72
    faction_colors = {}

    # Make bitmap at correct size
    target = Image.new("RGBA", (math.ceil(map.width*(size*.75)+size*.25), math.ceil((map.height+.5)*size)), (255, 255, 255, 0))
    for hex in map.hexes.all():
        x = hex.x * (size*.75)
        y = hex.y * size
        if hex.x%2==1:
            y += size/2
        
        if not hex.region.faction in faction_colors:
            faction_colors[hex.region.faction] = (random.randrange(0, 255), random.randrange(0, 255), random.randrange(0, 255))
        img = create_hexagon(size=size, color=faction_colors[hex.region.faction])
        y -= math.floor((img.size[1] - size)/2)
        x -= math.floor((img.size[0] - size)/2)
        target.paste(img, (math.ceil(x), math.ceil(y)), img)
    return target

def render_faction_bounds_layer(map: Map) -> Image:
    size = 72
    faction_colors = {}

    # Make bitmap at correct size
    target = Image.new("RGBA", (math.ceil(map.width*(size*.75)+size*.25), math.ceil((map.height+.5)*size)), (255, 255, 255, 0))
    for hex in map.hexes.all():
        x = hex.x * (size*.75)
        y = hex.y * size
        if hex.x%2==1:
            y += size/2

        colors = [(0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0)]
        for i, n in hex.get_sorted_adjacent.items():
            if n.region.faction != hex.region.faction:
                if not hex.region.faction in faction_colors:
                    faction_colors[hex.region.faction] = (random.randrange(0, 255), random.randrange(0, 255), random.randrange(0, 255))
                colors[i] = faction_colors[hex.region.faction]
        img = create_hex_border(size=size, colors=colors)
        y -= math.floor((img.size[1] - size)/2)
        x -= math.floor((img.size[0] - size)/2)
        target.paste(img, (math.ceil(x), math.ceil(y)), img)
    return target

def render_roads_layer(map: Map) -> Image:
    size = 72

    # Make bitmap at correct size
    target = Image.new("RGBA", (math.ceil(map.width*(size*.75)+size*.25), math.ceil((map.height+.5)*size)), (255, 255, 255, 0))
    for hex in map.hexes.all():
        if not hex.road:
            continue

        x = hex.x * (size*.75)
        y = hex.y * size
        if hex.x%2==1:
            y += size/2

        colors = [(0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0)]
        roads = str(hex.road)
        for n, i in enumerate(["1", "2", "3", "4", "5", "6"]):
            if i in roads:
                colors[n] = (255, 0, 0, 255)
        img = create_hex_cross(size=size, colors=colors)
        y -= math.floor((img.size[1] - size)/2)
        x -= math.floor((img.size[0] - size)/2)
        target.paste(img, (math.ceil(x), math.ceil(y)), img)
    return target

def render_rivers_layer(map: Map) -> Image:
    size = 72

    # Make bitmap at correct size
    target = Image.new("RGBA", (math.ceil(map.width*(size*.75)+size*.25), math.ceil((map.height+.5)*size)), (255, 255, 255, 0))
    for hex in map.hexes.all():
        if not hex.river:
            continue

        x = hex.x * (size*.75)
        y = hex.y * size
        if hex.x%2==1:
            y += size/2

        colors = [(0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0)]
        rivers = str(hex.river)
        print(rivers)
        for n, i in enumerate(["1", "2", "3", "4", "5", "6"]):
            if i in rivers:
                colors[n] = (0, 0, 255, 255)
        img = create_hex_border(size=size, colors=colors)
        y -= math.floor((img.size[1] - size)/2)
        x -= math.floor((img.size[0] - size)/2)
        target.paste(img, (math.ceil(x), math.ceil(y)), img)
    return target

def render_path(path_result: PathResult) -> Image:
    size = 72
    print(path_result)
    print(path_result.map)
    target = Image.new("RGBA", (math.ceil(path_result.map.width*(size*.75)+size*.25), math.ceil((path_result.map.height+.5)*size)), (255, 255, 255, 0))
    for hex in path_result.open:
        x = hex.x * (size*.75)
        y = hex.y * size
        if hex.x%2==1:
            y += size/2

        img = create_hexagon(size=size, color=(0, 255, 0, 255))
        y -= math.floor((img.size[1] - size)/2)
        x -= math.floor((img.size[0] - size)/2)
        target.paste(img, (math.ceil(x), math.ceil(y)), img)

        text_img = create_text(f"{hex.w} | {hex.h}", (0, 0, 0, 255))
        target.paste(text_img, (math.ceil(x), math.ceil(y)), text_img)

    for hex in path_result.closed:
        x = hex.x * (size*.75)
        y = hex.y * size
        if hex.x%2==1:
            y += size/2

        img = create_hexagon(size=size, color=(0, 0, 255, 255))
        y -= math.floor((img.size[1] - size)/2)
        x -= math.floor((img.size[0] - size)/2)
        target.paste(img, (math.ceil(x), math.ceil(y)), img)

        text_img = create_text(f"{hex.w} | {hex.h}")
        target.paste(text_img, (math.ceil(x), math.ceil(y)), text_img)
        
    for hex in path_result.path:
        x = hex.x * (size*.75)
        y = hex.y * size
        if hex.x%2==1:
            y += size/2

        img = create_hexagon(size=size, color=(255, 0, 0, 255))
        y -= math.floor((img.size[1] - size)/2)
        x -= math.floor((img.size[0] - size)/2)
        target.paste(img, (math.ceil(x), math.ceil(y)), img)

        text_img = create_text(f"{hex.w} | {hex.h}")
        target.paste(text_img, (math.ceil(x), math.ceil(y)), text_img)
    return target
    

def make_map(mapid: Map, commander:Commander = None) -> None:
    map = Map.objects.get(id=mapid)
    
    if commander:
        print("generating map of:,", map, ",for Commander:", commander)
    else:
        print("generating map of:", map)

    target = render_map(map)

    print("saving to:", f"{settings.MEDIA_ROOT}/maps/{map.name}.png")
    target.save(f"{settings.MEDIA_ROOT}/maps/{map.name}.png")

def find_closest_fort(hex, forts):
    if hex.is_fort:
        return hex

    distances = []
    for fort in forts:
        dist = hex_distance(hex, fort)
        distances.append((dist, fort))

    min_dist = min(distances, key=lambda x: x[0])[0]
    candidates = [h for dist, h in distances if dist == min_dist]
    return random.choice(candidates)

def calculate_regions(map: Map) -> None:
    neutral_faction, _ = Faction.objects.get_or_create(name="Neutral")
    forts = [hex for hex in map.hexes.all() if hex.is_fort]
    print("Discovered", len(forts), "regions")
    
    for fort in forts:
        region, created = Region.objects.get_or_create(map=map, faction=neutral_faction, fort=fort)
        print("added", region, created)

    for hex in map.hexes.all():
        fort = find_closest_fort(hex, forts)
        hex.region = fort.region
        hex.save(update_fields=['region'])
        print("updated hex", hex, "region to", hex.region)

    #TODO:
    # make forts as found on map
    # make neutral faction
    # assign all forts to neutral faction
    # assign all hexes to closest fort
    # result = find_closest_fort(map, forts)
    # for hex, closest in result.items():
    #     # print(f"Hex {hex} is closest to fort {closest} with region {closest.region}")
    #     hex.region = closest.region
    pass

def calculate_polulation(map: Map) -> None:
    #TODO:
    # for each hex:
    # distance to fort is base pop
    # field/farmsland adds 20
    # road adds 20
    # river adds 20
    # town adds 20
    # city sets to 100
    pass