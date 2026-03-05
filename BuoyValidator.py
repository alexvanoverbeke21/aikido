from backend.src.main.Buoy.Buoy import Buoy

class BuoyValidator:  
    def __init__(self) -> None:
        self.__invalid = {"$", "/", "\\", "name", "latitude", "longitude", "status", "icon", "colour", "time", "type"}

    def validName(self, buoy: Buoy) -> bool:
        """
        Check whether a buoy is valid.
        Args:
            buoy (Buoy): The buoy to validate
        Returns:
            bool: Whether the buoy is valid or not
        """
        name = buoy.get_name()

        #Check if name is not empty
        #check if name not contain $, /, \, name, latitude, longitude, status, icon, colour, time, type
        return len(name) != 0 and all(f not in name for f in self.__invalid)
        
    def get_invalid(self) -> list[str]:
        """
        Get a list of all invalid substrings for a buoy name.
        Returns:
            list[str]: A list of invalid substrings
        """
        return list(self.__invalid)