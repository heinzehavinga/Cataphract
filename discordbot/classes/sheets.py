
def format_army_sheet(json):
    message = ""
    #TODO empty labels are stil printend
    if "commander" in json.keys():
        message += f'**Commander: {json["commander"]} (age: {json["age"]})** \n'
        if json["traits"] != "":
            message += f'*Traits: {json["traits"]}* \n'
        if json["relation"] != "":
            message += f'*{json["relation"]}* \n'
    message += f'{json["army_overview"]} \n' 
    message += '\n'
    message += f'Morale {int(json["morale"])} \n'
    message += '\n'
    message += f'Supplies {json["supplies"]}/{json["capacity"]}\n'
    message += f'     Uses {json["supplies_per_day"]} supplies per day\n'
    message += f'     {json["supplies_days_left"]} left before supplies run out.\n'
    message += '\n'
    message += f'Detachments:\n'
    for detachment in json["detachments"]:
        message += f'{detachment}\n'
    
    return message