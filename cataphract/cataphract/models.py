from io import BytesIO
from pathlib import Path
import random
from django.conf import settings
from django.core.files import File
from django.db import models
from faker import Faker
from django.db.models import Sum, Q, Max, Avg
import math
from datetime import datetime
from django.utils import timezone
from django.utils.functional import cached_property
from django.core.files.storage import default_storage
from operator import or_


from .utils import hextype_to_name, hextype_to_weight, is_fort
faker = Faker('en_GB')


#TODO: add World object, for map editor things (like world width and height)    
#TODO: add Discord object, for channel id and such (THis could also be a generic game object later, but not now)
class World(models.Model):
    discord_guild = models.IntegerField(default=0)
    discord_channel_id = models.IntegerField(default=0)
    discord_channel_name = models.CharField(default="cataphracts")
    world_name = models.CharField(default=faker.last_name)
    last_tick  = models.DateTimeField("last ingame tick", default=timezone.now)
    tick_speed = models.IntegerField(default=4) #Hours between each tick

# class Referee: #todo these should be Django users instead, as they might need to login to do some things
#     name = models.CharField(max_length=200, default=faker.name)
#     discord_id = models.BigIntegerField(default=0)


# class Modifier(models.Model): #TODO: This is a big one, to make traits, items influence all sorts of rules (trait and item should be child classes of general modifier, maybe weather too?)
# class Weathertypes(models.Model): #TODO: This is a big one, to do weahter in this game?


class Faction(models.Model):
    name = models.CharField(max_length=200, default=faker.first_name)
    bio = models.TextField(help_text = "A little bio for the faction, who are they, what drives them etc.")
    color = models.IntegerField(default=0)
    banner = models.ImageField(upload_to='banners/', null=True, blank=True) #TODO: does this allow to look at already uploaded files

    def set_color(self, rgb):
        value = int(f"{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}", 16)
        self.color = value
        self.save(update_fields = ['color'])
    
    def get_color(self):
        value = self.color
        return (
            (value >> 16) & 0xFF,
            (value >> 8) & 0xFF,
            value & 0xFF
        )

    def __str__(self):
        return self.name


#Check the wiki for the models
class Unittype(models.Model): #Should Wagon, Non combatant be included?
    list_display = ("name", "road_speed", "scout_distance",)
    name = models.CharField(max_length=200, default=faker.first_name)
    description = models.TextField(help_text = "A little description of the unit", default="")
    road_speed = models.IntegerField(default=0)
    forced_march_speed = models.IntegerField(default=0)
    offroad_speed = models.IntegerField(default=0) #if 0, no offroading with this unit
    scout_distance = models.IntegerField(default=0)
    supplies_per_day = models.IntegerField(default=0)
    harrier_bonus = models.IntegerField(default=0)
    carry_weight = models.IntegerField(default=0) #Total carry weight, including Loot and Supplies
    units_per_mile = models.IntegerField(default=0)
    default_non_combatant = models.FloatField(default=0.25) #How many non combantants does this detachment has per default?
    recruitement_rate = models.FloatField(default=0.0) #per settlementscore on hex
    recruitement_rate_good_country = models.FloatField(default=1.0) #per settlementscore on hex
    unique_type = models.BooleanField(default=False)
    unique_type_faction = models.ForeignKey(Faction, on_delete=models.PROTECT, null=True, blank=True) #TODO: This could be a generic foreign key?
    base_unit_template = models.ForeignKey('self', on_delete=models.PROTECT, null=True, blank=True)
    def __str__(self):
        return self.name

class Strongholdtype(models.Model): #Could this be a sub child of landmark?
    list_display = ("name", "defense_bonus", "starting_infantry","starting_cavalry")
    name = models.CharField(max_length=200)
    defense_bonus = models.IntegerField(default=0)
    loot_multiplier = models.IntegerField(default=0)
    starting_infantry = models.IntegerField(default=0)
    starting_cavalry = models.IntegerField(default=0)
    def __str__(self):
        return self.name

class Map(models.Model):
    name = models.CharField(max_length=200, default=faker.country)
    bio = models.TextField()
    height = models.IntegerField(default=0)
    width = models.IntegerField(default=0)
    world = models.ForeignKey(World, on_delete=models.PROTECT, blank=False, null=False)
    image = models.ImageField(upload_to='maps/', blank=True, null=True)
    region_image = models.ImageField(upload_to='maps/', blank=True, null=True)
    region_bounds_image = models.ImageField(upload_to='maps/', blank=True, null=True)
    faction_image = models.ImageField(upload_to='maps/', blank=True, null=True)
    faction_bounds_image = models.ImageField(upload_to='maps/', blank=True, null=True)
    population_image = models.ImageField(upload_to='maps/', blank=True, null=True)
    rivers_image = models.ImageField(upload_to='maps/', blank=True, null=True)
    roads_image = models.ImageField(upload_to='maps/', blank=True, null=True)

    def render(self):
        from cataphract.mapimage import render_map
        old_file = self.image.name
        target = render_map(self)
        img_io = BytesIO()
        target.save(img_io, format='JPEG', quality=90)
        img_io.seek(0)
        django_file = File(img_io, name=f"{self.name}.jpg")
        self.image.save(f"{self.name}.jpg", django_file, save=True)
        print("done. re-rendered and saved map:", self.image)
        default_storage.delete(old_file)
    
    def render_region_layer(self):
        from cataphract.mapimage import render_region_layer
        old_file = self.region_image.name
        target = render_region_layer(self)
        img_io = BytesIO()
        target.save(img_io, format='PNG') #  transparency=0
        img_io.seek(0)
        django_file = File(img_io, name=f"{self.name}_layer_region.png")
        self.region_image.save(f"{self.name}_layer_region.png", django_file, save=True)
        print("done. re-rendered and saved map:", self.region_image)
        if old_file:
            default_storage.delete(old_file)
    
    def render_region_bounds_layer(self):
        from cataphract.mapimage import render_region_bounds_layer
        old_file = self.region_bounds_image.name
        target = render_region_bounds_layer(self)
        img_io = BytesIO()
        target.save(img_io, format='PNG') # transparency=0
        img_io.seek(0)
        django_file = File(img_io, name=f"{self.name}_layer_region_bounds.png")
        self.region_bounds_image.save(f"{self.name}_layer_region_bounds.png", django_file, save=True)
        print("done. re-rendered and saved map:", self.region_bounds_image)
        if old_file:
            default_storage.delete(old_file)
    
    def render_faction_layer(self):
        from cataphract.mapimage import render_faction_layer
        old_file = self.faction_image.name
        target = render_faction_layer(self)
        img_io = BytesIO()
        target.save(img_io, format='PNG') #  transparency=0
        img_io.seek(0)
        django_file = File(img_io, name=f"{self.name}_layer_faction.png")
        self.faction_image.save(f"{self.name}_layer_faction.png", django_file, save=True)
        print("done. re-rendered and saved map:", self.faction_image)
        if old_file:
            default_storage.delete(old_file)
    
    def render_faction_bounds_layer(self):
        from cataphract.mapimage import render_faction_bounds_layer
        old_file = self.faction_bounds_image.name
        target = render_faction_bounds_layer(self)
        img_io = BytesIO()
        target.save(img_io, format='PNG') # transparency=0
        img_io.seek(0)
        django_file = File(img_io, name=f"{self.name}_layer_faction_bounds.png")
        self.faction_bounds_image.save(f"{self.name}_layer_faction_bounds.png", django_file, save=True)
        print("done. re-rendered and saved map:", self.faction_bounds_image)
        if old_file:
            default_storage.delete(old_file)
    
    def render_roads_layer(self):
        from cataphract.mapimage import render_roads_layer
        old_file = self.roads_image.name
        target = render_roads_layer(self)
        img_io = BytesIO()
        target.save(img_io, format='PNG') # transparency=0
        img_io.seek(0)
        django_file = File(img_io, name=f"{self.name}_layer_roads.png")
        self.roads_image.save(f"{self.name}_layer_roads.png", django_file, save=True)
        print("done. re-rendered and saved map:", self.roads_image)
        if old_file:
            default_storage.delete(old_file)
    
    def render_rivers_layer(self):
        from cataphract.mapimage import render_rivers_layer
        old_file = self.rivers_image.name
        target = render_rivers_layer(self)
        img_io = BytesIO()
        target.save(img_io, format='PNG') # transparency=0
        img_io.seek(0)
        django_file = File(img_io, name=f"{self.name}_layer_rivers.png")
        self.rivers_image.save(f"{self.name}_layer_rivers.png", django_file, save=True)
        print("done. re-rendered and saved map:", self.rivers_image)
        if old_file:
            default_storage.delete(old_file)

    def calculate_regions(self):
        from cataphract.mapimage import calculate_regions
        calculate_regions(self)

    def __str__(self):
        return self.name

class Region(models.Model): #TODO: Regions no longer exsist in rulesset
    list_display = ("name", "faction", "last_recruitement")
    name = models.CharField(max_length=200, default=faker.word)
    map = models.ForeignKey(Map, on_delete=models.PROTECT, blank=True, null=True, related_name="regions")
    bio = models.TextField()
    faction = models.ForeignKey(Faction, on_delete=models.PROTECT, blank=True)
    last_recruitement = models.DateTimeField("last recruitment", default=timezone.now)
    fort = models.ForeignKey('Hex', on_delete=models.SET_NULL, blank=True, null=True, related_name="capital_of")
    def __str__(self):
        return self.name

    @property
    def recruit_infantry(self):
        "Returns infantry recruit total"
        hexes = self.hex_set.all()
        return round(hexes.aggregate(Sum('settlement_score'))['settlement_score__sum'],-2)

class Hex(models.Model):
    list_display = ("region", "x", "y", "type", "settlement_score", "tile_thumbnail")
    x = models.IntegerField(default=0)
    y = models.IntegerField(default=0)
    type = models.IntegerField(default=0)
    tile = models.CharField(max_length=200, blank=True, null=True)

    map = models.ForeignKey(Map, on_delete=models.PROTECT, blank=True, null=True, related_name="hexes")
    region = models.ForeignKey(Region, on_delete=models.PROTECT, blank=True, null=True, related_name="hexes") #TODO: Should be change to stronghold
    settlement_score = models.IntegerField(default=20) #TODO: create algorithm to calculate this automatically
    road = models.IntegerField(default=0)  # All roads start in the middle 1 top and then clockwise
    river = models.IntegerField(default=0)  # Based on edge 1 is the top edge and then clockwise.
    last_foraged = models.DateTimeField("last foraging")
    foraged_amount_season = models.IntegerField(default=0) #Should reset every season TODO: Add season trigger
    def __str__(self):
        return f'[{self.region.name}] {self.x:02}:{self.y:02}: {self.get_type_name}({self.type})'

    @property
    def get_type_name(self):
        return hextype_to_name(self)

    @cached_property
    def get_weight(self):
        return hextype_to_weight(self)

    @cached_property
    def get_adjacent(self):
        if self.x%2 == 0:
            # in case over even, hex left is, left Down 
            hexes = Hex.objects.filter(or_(
                or_(Q(x=self.x-1, y__gte=self.y-1, y__lte=self.y),
                    Q(x=self.x+1, y__gte=self.y-1, y__lte=self.y)),
                or_(Q(x=self.x, y=self.y-1),
                    Q(x=self.x, y=self.y+1)),
            ))
        else:
            # in case over even, hex left is, left Down 
            hexes = Hex.objects.filter(or_(
                or_(Q(x=self.x-1, y__gte=self.y, y__lte=self.y+1),
                    Q(x=self.x+1, y__gte=self.y, y__lte=self.y+1)),
                or_(Q(x=self.x, y=self.y-1),
                    Q(x=self.x, y=self.y+1)),
            ))
        return hexes

    @cached_property
    def get_sorted_adjacent(self):
        if self.x%2 == 0:
            # in case over even, hex left is, left Down 
            order = [
                (self.x, self.y - 1),  # Top
                (self.x + 1, self.y - 1),  # Top-Right
                (self.x + 1, self.y),  # Bottom-Right
                (self.x, self.y + 1),  # Bottom
                (self.x - 1, self.y),  # Bottom-Left
                (self.x - 1, self.y - 1),  # Top-Left
            ]
        else:
            # in case over even, hex left is, left Down 
            order = [
                (self.x, self.y - 1),  # Top
                (self.x + 1, self.y),  # Top-Right
                (self.x + 1, self.y + 1),  # Bottom-Right
                (self.x, self.y + 1),  # Bottom
                (self.x - 1, self.y + 1),  # Bottom-Left
                (self.x - 1, self.y),  # Top-Left
            ]

        hex_lookup = {(hex.x, hex.y): hex for hex in self.get_adjacent}
        result = {}
        for idx, (x, y) in enumerate(order):
            if (x, y) in hex_lookup:
                result[idx] = hex_lookup[(x, y)]
        return result


    @property
    def get_neighbours(self):
        """
        Returns Neighbouring hexes and the travel costs.

        Check all adjacent hexes.
        Do we have a road to them? (use their road weight)
        Is there a river between?: do no add them as neighbour
        Do they have a weight of 0? (if so, don't add them as neighbour)
        Return a dict with the valid neighbours are key and their travel weight as value
        """

        hexes = self.get_sorted_adjacent


        r = {}
        own_weight, own_weight_road = self.get_weight
        for i, h in hexes.items():
            other_weight, other_weight_road = h.get_weight
            # print(i, h, self.road, str(i+1) in str(self.road))
            if str(i+1) in str(self.road):
                if other_weight_road == 0:
                    continue
                r[h] = (own_weight_road + other_weight_road) / 2
            elif str(i+1) in str(self.river):
                continue
            else:
                if other_weight == 0:
                    continue
                r[h] = (own_weight + other_weight) / 2

#Then check if:
    #Do we have a road from this hex to that hex, than score +1
    #Does this hex, or the target hex have a river on the rib, then score -1
    #is the target hex A uncrossable terrain type? the score -100
    #return dict with scores
        # return round(hexes.aggregate(Sum('settlement_score'))['settlement_score__sum'],-2)
        return r

    @property
    def is_fort(self):
        return is_fort(self)

    def toggle_road(self, direction):
        directions = ['n', 'ne', 'se', 's', 'sw', 'nw']
        dir = str(directions.index(direction) + 1)
        road_list = list(str(self.road))
        print("old road list", road_list)
        if dir in road_list:
            road_list.remove(f"{dir}")
        else:
            road_list.append(f"{dir}")
        print(road_list)
        if not road_list:
            self.road = 0
        else:
            road_list.sort()
            self.road = int(''.join(road_list))
        self.save()

    def toggle_river(self, direction):
        directions = ['n', 'ne', 'se', 's', 'sw', 'nw']
        dir = str(directions.index(direction) + 1)
        river_list = list(str(self.river))
        if dir in river_list:
            river_list.remove(f"{dir}")
        else:
            river_list.append(f"{dir}")
        if not river_list:
            self.river = 0
        else:
            river_list.sort()
            self.river = int(''.join(river_list))
        self.save()
    
    def update_tile(self, tileset_name="wesnoth"):
        tileset_path = Path(settings.MEDIA_ROOT)/'tilesets'/tileset_name
        tile_name = hextype_to_name(self)
        files = list(tileset_path.glob(f'{tile_name}*.png'))
        return f"tilesets/{tileset_name}/{random.choice(files).name}"

    def save(self, *args, **kwargs):
        if self.pk:  # Only on update, not on creation
            original = Hex.objects.get(pk=self.pk)
            if original.type != self.type:
                self.tile = self.update_tile()
        else:  # On creation
            pass
        super().save(*args, **kwargs)

class Player(models.Model):
    name = models.CharField(max_length=200, default=faker.name)
    discord_id = models.BigIntegerField(default=0)
    notes = models.TextField()
    def __str__(self):
        return self.name

class Commander(models.Model): #Need to add perks and feats! How will we program those in?
    list_display = ("name", "faction")
    name = models.CharField(max_length=200, default=faker.name)
    player_id = models.ForeignKey(Player, on_delete=models.PROTECT, blank=True, null=True) #TODO: would this be better to make this relation the other way around?
    age = models.IntegerField(default=18) #This should probably be a DateField
    bio = models.TextField()
    portrait = models.ImageField(upload_to='portraits/') #TODO: does this allow to look at already uploaded files
    map_sprite = models.ImageField(upload_to='units/')
    faction = models.ForeignKey(Faction, on_delete=models.PROTECT)
    location = models.ForeignKey(Hex, on_delete=models.PROTECT)
    def __str__(self):
        return self.name
    #Add attributes, items etc.


class ObservedHex(Hex): #Can we inheret
    Commander = models.ForeignKey(Commander, on_delete=models.PROTECT, blank=True, null=True) #These should be deleted if Commander dies?
    Date_Observed = models.DateTimeField("last observed")
    def __str__(self):
        return f'{self.x}, {self.y} observer by f{self.commander} on DATE'
    #Should add road, and rivers

class Strongholds(models.Model): #Could this be a sub child of landmark?
    list_display = ("name", "faction","region")
    name = models.CharField(max_length=200, default=faker.city)
    bio = models.TextField()
    stronghold_type = models.ForeignKey(Strongholdtype, on_delete=models.PROTECT, blank=True, null=True)
    faction = models.ForeignKey(Faction, on_delete=models.PROTECT, blank=True)
    location = models.ForeignKey(Hex, on_delete=models.PROTECT, blank=True)
    region = models.ForeignKey(Region, on_delete=models.PROTECT, blank=True, null=True)
    gate = models.BooleanField(default=True)
    sieged = models.BooleanField(default=False)
    loot = models.IntegerField(default=0) #Default is based on type some sort on save field.
    #Can we generate a city garrison when creating a city?
    def __str__(self):
        return self.name

class Army(models.Model): 
    list_display = ("name", "commander")
    name = models.CharField(max_length=200)
    bio = models.TextField()
    commander = models.ForeignKey(Commander, on_delete=models.PROTECT, blank=True, null=True)
    owner = models.ForeignKey(Faction, on_delete=models.PROTECT, blank=True)
    location = models.ForeignKey(Hex, on_delete=models.PROTECT, blank=True, null=True) # Only needed when army has no commander, These will be a single detachment (special unit types like messenger?)
    harried = models.BooleanField(default=False) 
    def __str__(self):
        return self.name
    
    @property
    def morale(self):
        "Returns morale for army"
        detachements = self.detachment_set.all()
        return math.floor(detachements.aggregate(Avg('morale'))['morale__avg'])

    @property
    def scout_distance(self):
        "Returns scouting range based on unit with biggest scouting randge"
        return self.detachment_set.all().aggregate(Max('scout_distance'))['scout_distance__max']
    @property
    def supplies(self):
        "Returns supplies army carry"
        return self.detachment_set.all().aggregate(Sum('supplies'))['supplies__sum']
    
    @property
    def loot(self):
        "Returns loot army carries"
        return self.detachment_set.all().aggregate(Sum('loot'))['loot__sum']

    @property
    def carrying_weight(self):
        "Returns maximum carrying weight for complete army"
        return round(sum(d.carrying_weight for d in self.detachment_set.all()),0)
    
    @property
    def carrying_weight_left(self):
        "Returns maximum carrying weight for complete army"
        return round(sum(d.carrying_weight_left for d in self.detachment_set.all()),0)

    @property
    def travel_length(self):
        "Returns Total travel length of army"
        return round(sum(d.travel_length for d in self.detachment_set.all()),2)
    
    @property
    def supplies_per_day(self):
        "Returns the required supplies per day"
        return sum(d.supplies_per_day for d in self.detachment_set.all())
    
    @property
    def supplies_days_left(self):
        "Returns the required supplies per day"
        supplies_per_day = sum(d.supplies_per_day for d in self.detachment_set.all())
        supplies = sum(d.supplies for d in self.detachment_set.all())
        return round(supplies_per_day/supplies, 2)
    
    @property
    def non_combantants(self):
        "Returns the required supplies per day"
        return round(self.detachment_set.all().aggregate(Sum('non_combantants'))['non_combantants__sum'],0)

class Detachment(models.Model):
    list_display = ("name", "commander")
    name = models.CharField(max_length=200, default=faker.company)
    bio = models.TextField(blank=True, default=faker.catch_phrase)
    unittype = models.ForeignKey(Unittype, on_delete=models.PROTECT)
    units = models.IntegerField(default=0)
    non_combantants = models.IntegerField(default=0)
    wagons = models.IntegerField(default=0)
    supplies = models.IntegerField(default=0)
    loot = models.IntegerField(default=0)
    siege_tower = models.IntegerField(default=0) #We assume one siege tower is 1 wagon to keep the math simple
    personal_loot = models.IntegerField(default=0)
    morale = models.IntegerField(default=9)
    army = models.ForeignKey(Army, on_delete=models.PROTECT, null=True, blank=True)    
    
    def __str__(self):
        wagon_string = ""
        if self.wagons > 0:
            wagon_string = f', {self.wagons} wagons'
        return f'{self.name}: {self.units} {self.unittype}{wagon_string}'
    #Make property: total carrying weight.

    @property
    def carrying_weight(self):
        "Returns detachment carrying limit"
        weight = self.unittype.carry_weight*self.units
        weight += self.wagons * 500 #TODO: don't hardcode carry capacity wagons
        weight += self.non_combantants * 15 #TODO: don't hardcode carry capacity non combatants
        return round(weight,0)
    
    @property
    def carrying_weight_left(self):
        return self.carrying_weight - (self.supplies+self.loot+self.personal_loot+(self.siege_tower*500)) #TODO: Uses hardcoded wagons capacity.

    @property
    def travel_length(self):
        "Returns detachment length (in miles) while traveling"
        length = self.units/self.unittype.units_per_mile
        length += self.wagons/50 #TODO: don't hardcode amount of wagons per mile
        length += self.non_combantants/5000 #TODO: don't hardcode amount of non combatents per mile
        return round(length,2)
    
    @property
    def scout_distance(self):
        "Returns the required supplies per day"
        return self.unittype.scout_distance
    
    @property
    def supplies_per_day(self):
        "Returns the required supplies per day"
        return self.units * self.unittype.supplies_per_day

    @property
    def supplies_days_left(self):
        "Returns the required supplies per day"
        return round(self.supplies_per_day/self.supplies, 2)

class playerMessage(models.Model):
    sending_commander = models.ForeignKey(Commander, on_delete=models.PROTECT, related_name='sending_commander')
    recieving_commander = models.ForeignKey(Commander, on_delete=models.PROTECT, related_name='recieving_commander')
    contents = models.TextField(help_text = "Message content")
    sent = models.DateTimeField("start of order")
    recieved = models.BooleanField(default=True)
    completed = models.BooleanField(default=True)

# class News(models.Model): #TODO: How do you check if News has been delivered to every player?

class RefMessage(models.Model):
    #TODO: make it possible to link to relevant Commanders (for setting position or states)
    message = models.TextField(blank=True, default=faker.catch_phrase)
    discord_url = models.TextField(blank=True, null=True)
    completed = models.BooleanField(default=True)
    completed_by = models.TextField(blank=True, default="ref") #TODO: This should be based on referee user object

class Order(models.Model):
    #TODO: I would like to be able have one order in the queue, so pleople can do "When I complete rest, move to X. Or when move to X is complete, Forage."
    list_display = ("order_types", "commander", "date_start", "date_end")
    order_types = ( #TODO: make this a seperate table with standard durations etc.
        (1, "Move"),
        (2, "Rest"),
        (3, "Build"),
        (4, "Recruit"), #takes a month, commander is free to move on, should that be a Boolean field? TODO: Is this an area order? What prevents commanders to recruit in every stronghold?
        (5, "Forage"), #Takes a day
        (6, "Siege"),
        (7, "Harrying - killing soldiers"), #Takes a day
        (8, "Harrying - torching supplies"), #Takes a day
        (9, "Harrying - stealing loot"), #Takes a day
        (10, "Operations")
    )
    order = models.IntegerField(choices=order_types, default=1)
    unique_description = models.TextField(blank=True)
    commander = models.ForeignKey(Commander, on_delete=models.PROTECT)
    date_start = models.DateTimeField("start of order")
    date_end = models.DateTimeField("end of order", null=True, blank=True)
    completed = models.BooleanField(default=True)
    week_counter = models.IntegerField(default=0) #Number to tell how many week bonuses have been giving (morale, siege threshold)
    start_hex = models.ForeignKey(Hex, on_delete=models.PROTECT, null=True,  blank=True, related_name='starting_hex') #TODO: This should be the current location of the commander
    end_hex = models.ForeignKey(Hex, on_delete=models.PROTECT, null=True,  blank=True, related_name='end_hex')
    selected_detachment =  models.ForeignKey(Detachment, on_delete=models.PROTECT, null=True,  blank=True, related_name='end_hex') #Only to be used with Harried commands
    target_army = models.ForeignKey(Army, on_delete=models.PROTECT, null=True,  blank=True, related_name='target_army') #Only to be used with Harried commands
    
    def save(self):
        #TODO: Make an order always start and end at a tick?
        # self.date_start = 
        # self.date_end =
        #TODO: How does this work for a move order?!
        for order in self.commander.order_set.filter(~Q(order=4)):
            if self.date_start < order.date_end:
                self.date_start = order.date_end
        super(Order, self)

    def __str__(self):
        return f'{self.commender}: {self.order_types} DATE START DATE END'