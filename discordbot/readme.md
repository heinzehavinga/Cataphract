Current objective:
- Let discord bot create a private channel for every commander connected to a player.
- Make sure commands can only be given in the right channel
- Make an order list based on the current commanders context (on stronghold, army on same hex etc.)
- Make a table that contains all orders, and a default time it takes
- Fold actions (instant orders) into this list (time = 0)
- Make an UI flow on Discord for every order (logic behind it doesn't have to be present yet, just return True for now)



#TODO:
# Add a Discord template, that can set up all the things (you can do this to an init function)
# What sort of rights are minimally needed for bot (right now admin, which isn't needed)
# During install write a little test script that check if all needed rights are present.

#Create Roles
    # A role for referee
    # A role for player

#Create game channel
    #The Cataphracts channel

#Testing, is private thread really private?

# https://discordtemplates.me/
#Is there such a thing as discord bot templates? Can we autogenerate the Ouath2 token from the bot?!?!
    #Maybe run docker without token and it spits out the link to you, you add it to the server and it gives you a token you need.
    #Or create a little github page that generates the correct Oath2 settings

