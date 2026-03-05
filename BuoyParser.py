from datetime import datetime
import json
from backend.src.main.Buoy.Buoy import Buoy
from backend.src.main.Buoy.BuoyColor import BuoyColor
from backend.src.main.Buoy.BuoyIcon import BuoyIcon
from backend.src.main.Buoy.BuoyStatus import BuoyStatus
from backend.src.main.Buoy.BuoyType import BuoyType
from backend.src.main.Utils.Coordinate import Coordinate
from backend.src.main.Buoy.BuoyType import BuoyType
from backend.src.main.Buoy.BuoyStatus import BuoyStatus
from backend.src.main.Buoy.BuoyColor import BuoyColor
from backend.src.main.Buoy.BuoyIcon import BuoyIcon


class BuoyParser:
    """Handles conversion of buoys to json-serializable dictionary format and vice versa."""

    def __init__(self):
        pass

    def buoy_to_dict(self,buoy:Buoy, include_author:bool = False):
        """
        Convert a buoy to a json-serializable dictionary.
        Args:
            buoy (Buoy): The buoy to convert to a dictionary
        """
        #transform a given buoy to a dictionary 
        
        coordinates: list[Coordinate] = buoy.get_coordinates()  #list 

        i = 0
        latitude_string = ""
        longitude_string = ""

        #concatenate coordinates
        while(i<len(coordinates)):
            latitude_string += str(coordinates[i].get_lat())
            latitude_string += '\n'
            longitude_string += str(coordinates[i].get_long())
            longitude_string += '\n'
            i+=1
        
        latitude_string = '\n'.join([str(coordinate.get_lat()) for coordinate in coordinates])
        longitude_string = '\n'.join([str(coordinate.get_long()) for coordinate in coordinates])

        arg = {
            
            "TIME" : buoy.get_time().strftime("%Y%m%d-%H%M%S"),
            "LATITUDE" : latitude_string,
            "LONGITUDE" : longitude_string,
            "ICON" : buoy.get_icon().value,
            "STATUS" : buoy.get_status().value,
            "TYPE" : buoy.get_type().value,
            "COLOUR" : buoy.get_color().value,
            "NAME" : buoy.get_name()
        }

        # include author if necessary
        if include_author:
            arg["AUTHOR"] = buoy.get_author()

        return arg
    
    def dict_to_buoy(self,arg:dict):
        """
        Convert a json-serializable dictionary to a buoy object.
        Args:
            arg (dict): The dictionary to convert to a buoy 
        """

        coordinates: list[Coordinate] = []
        
        #if buoy contains more than 1 coordinate 
        #split into a list
        #single coordinate buoys also put in list
        latitude_values = list(map(float, [x for x in arg['LATITUDE'].split("\n") if x]))
        longitude_values = list(map(float, [x for x in arg['LONGITUDE'].split("\n") if x]))

        i=0


        while(i<len(latitude_values)):
            coordinates.append(Coordinate(latitude_values[i],longitude_values[i]))
            i+=1

        default = Buoy("",[])
        keys = arg.keys()
        buoy_type = BuoyType(arg['TYPE']) if 'TYPE' in keys and arg['TYPE'] in [value.value for value in BuoyType] else default.get_type()
        status = BuoyStatus(arg['STATUS']) if 'STATUS' in keys and arg['STATUS'] in [value.value for value in BuoyStatus] else default.get_status()
        icon = BuoyIcon(arg['ICON']) if 'ICON' in keys and arg['ICON'] in [value.value for value in BuoyIcon] else default.get_icon()
        color = BuoyColor(arg['COLOUR']) if 'COLOUR' in keys and arg['COLOUR'] in [value.value for value in BuoyColor] else default.get_color()
        time = datetime.strptime(arg['TIME'], "%Y%m%d-%H%M%S") if 'TIME' in keys else datetime.now()
        author = arg["AUTHOR"] if "AUTHOR" in keys else default.get_author()

        return Buoy(arg['NAME'],coordinates,buoy_type,status,icon,color,time,author)
