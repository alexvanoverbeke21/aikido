from backend.src.main.Buoy.BuoyColor import BuoyColor
from backend.src.main.Buoy.BuoyIcon import BuoyIcon
from backend.src.main.Buoy.BuoyStatus import BuoyStatus
from backend.src.main.Buoy.BuoyType import BuoyType
from backend.src.main.Utils.Coordinate import Coordinate
from datetime import datetime, timezone

class Buoy:
    """The Buoy stores buoy-related data."""
    def __init__(self, name: str, 
                 coordinates: list[Coordinate],
                 type: BuoyType = BuoyType.POINT,
                 status:BuoyStatus=BuoyStatus.Dropped, 
                 icon: BuoyIcon=BuoyIcon["None"], 
                 color: BuoyColor=BuoyColor["Black"],
                 time: datetime | None = None,
                 author: str="/"
                ):
        self.__name = name
        self.__coordinates = coordinates
        self.__status = status
        self.__icon = icon
        self.__color = color
        self.__type = type
        self.__time = time if time else datetime.now()
        self.__author = author

    def get_name(self) -> str:
        """
        Get the name (unique id) of a buoy.
        Returns:
            str: buoy name
        """
        return self.__name
    

    def set_coordinates(self, coordinates: list[Coordinate]) -> None:
        """
        Change the coordinates of a buoy.
        Args:
            coordinates (list[Coordinate]): The new coordinates
        """
        self.__coordinates = coordinates
        #self.update_time()

    def get_coordinates(self) -> list[Coordinate]:
        """
        Get the coordinates of a buoy.
        Returns:
            list[Coordinate]: The coordinates of the buoy
        """
        return self.__coordinates
    
    def set_status(self, status: BuoyStatus) -> None:
        """
        Update the buoy's status.
        Args:
            status (BuoyStatus): The new status
        """
        self.__status = status
        #self.update_time(datetime.now())
    
    def get_status(self) -> BuoyStatus:
        """
        Get the buoy's status.
        Returns:
            BuoyStatus: The buoy's status
        """
        return self.__status
    
    def get_icon(self) -> BuoyIcon:
        """
        Get the buoy's icon.
        Returns:
            BuoyIcon: The buoy's icon
        """
        return self.__icon
    
    def get_color(self) -> BuoyColor:
        """
        Get the buoy's color.
        Returns:
            BuoyColor: The buoy's color
        """
        return self.__color
    
    def update_time(self, time: datetime | None = None) -> None:
        """
        Change the buoy's update time.
        if no time is known use current time
        """
        self.__time = time

    def get_time(self) -> datetime:
        """
        Get the buoy's time.
        Returns:
            datetime: When the buoy was last changed
        """
        return self.__time
    
    def get_type(self) -> BuoyType:
        """
        Get the buoy's type.
        Returns:
            BuoyType: The buoy's type
        """
        return self.__type
    
    def set_type(self, type: BuoyType) -> None:
        """
        Change the buoy's type.
        Args:
            type (BuoyType): The buoy's new type.
        """
        self.__type = type
    
    def get_author(self) -> str:
        """
        Get the author of the most recent change.
        Returns:
            str: change author
        """
        return self.__author
    
    def set_author(self, author: str) -> None:
        """
        Change the buoy's author.
        Args:
            author (str): The buoy's author.
        """
        self.__author = author

    def __eq__(self, value: object) -> bool:
        if isinstance(value,Buoy):
            return self.__name == value.__name
        return False
    
    def __hash__(self) -> int:
        return hash(self.__name)
    
    def __repr__(self) -> str:
        return f"Buoy {self.__name} at {self.__coordinates} ({self.__time.strftime('%d/%m/%Y, %H:%M:%S')} by {self.__author})"
