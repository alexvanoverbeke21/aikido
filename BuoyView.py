from backend.src.main.Buoy.Buoy import Buoy
from backend.src.main.BuoyManager.BuoyManager import BuoyManager
from backend.src.main.BuoyManager.IBuoyManager import IBuoyManager
from backend.src.main.BuoyManager.Subscriber.UpdateSubscriber import UpdateSubscriber
from backend.src.main.DBAdapter.IDBAdapter import IDBAdapter
from backend.src.main.History.IHistory import IHistory
from backend.src.main.Utils.Coordinate import Coordinate

class BuoyView(IBuoyManager):
    """
    The BuoyView caches all buoys within a specified area.
    """
    
    def __init__(self, db: IDBAdapter, history: IHistory, position: Coordinate, size: Coordinate):
        self.__manager: IBuoyManager = BuoyManager(db, history)
        self.__position: Coordinate = position
        self.__size: Coordinate = size

        self.__cache = None

    def get_db(self) -> IDBAdapter:
        return self.__manager.get_db()
    
    def get_history(self) -> IHistory:
        return self.__manager.get_history()
    
    def get_position(self) -> Coordinate:
        """
        Get the current position of the view (Coordinate(x_min, y_min)).
        Returns:
            Coordinate: The current position of the view (Coordinate(x_min, y_min))
        """
        return self.__position

    def get_size(self) -> Coordinate:
        """
        Get the current size of the view (Coordinate(width, height)).
        Returns:
            Coordinate: The current size of the view (Coordinate(width, height))
        """
        return self.__size
    
    def resize(self, size: Coordinate) -> None:
        """
        Update the size of the view (Coordinate(width, height)). This method resets the cached data.
        Args:
            size (Coordinate): The new size of the view (Coordinate(width, height))
        """
        self.__cache = None
        self.__size = size

    def translate(self, coordinate: Coordinate) -> None:
        """
        Update the position of the view (Coordinate(x_min, y_min)). This method resets the cached data.
        Args:
            coordinate (Coordinate): The new position of the view (Coordinate(x_min, y_min))
        """
        self.__cache = None
        self.__position = coordinate

    def add(self, buoy: Buoy) -> bool:
        self.__cache = None
        return self.__manager.add(buoy)

    def move(self, buoy: Buoy, coordinates: list[Coordinate]) -> bool:
        self.__cache = None
        return self.__manager.move(buoy, coordinates)

    def remove(self, buoy: Buoy) -> bool:
        self.__cache = None
        return self.__manager.remove(buoy)

    def get_range(self, min_c: Coordinate, max_c: Coordinate) -> list[Buoy]:
        # get all buoys in range of min, max and view
        min_c = Coordinate(max(min_c.get_lat(), self.__position.get_lat()), max(min_c.get_long(), self.__position.get_long()))
        max_c = Coordinate(min(max_c.get_lat(), self.__position.get_lat()+self.get_size().get_lat()), min(max_c.get_long(), self.__position.get_long()+self.get_size().get_long()))
        
        # check if valid
        if min_c.get_lat() > max_c.get_lat() or min_c.get_long() > max_c.get_long():
            return []
        return self.__manager.get_range(min_c, max_c)

    def get_all(self) -> list[Buoy]:
        # cache is empty
        if self.__cache == None:
            # get all buoys between the origin and the origin + the size
            end = Coordinate(self.__position.get_lat()+self.__size.get_lat(), self.__position.get_long()+self.__size.get_long())
            self.__cache = self.__manager.get_range(self.__position, end)
        # cache is not empty
        return self.__cache

    def get(self, coordinate: Coordinate) -> list[Buoy]:
        return self.get_range(coordinate, coordinate)
    
    def get_buoy(self, name: str) -> Buoy | None:
        return self.__manager.get_buoy(name)

    def subscribe(self, subscriber: UpdateSubscriber) -> None:
        self.__manager.subscribe(subscriber)

    def unsubscribe(self, subscriber: UpdateSubscriber) -> None:
        self.__manager.unsubscribe(subscriber)

    def close(self):
        self.__manager.close()