from backend.src.main.Buoy.Buoy import Buoy
from backend.src.main.BuoyManager.Subscriber.UpdateSubscribable import UpdateSubscribable
from backend.src.main.BuoyManager.Subscriber.UpdateSubscriber import UpdateSubscriber
from backend.src.main.DBAdapter.DummyAdapter import DummyAdapter
from backend.src.main.DBAdapter.IDBAdapter import IDBAdapter
from backend.src.main.History.History import History
from backend.src.main.History.IHistory import IHistory
from backend.src.main.Utils.Coordinate import Coordinate


class IBuoyManager(UpdateSubscribable):
    def get_db(self) -> IDBAdapter:
        """
        Get the database adapter.
        Returns:
            IDBAdapter: the databaseadapter
        """
        return DummyAdapter()
    
    def get_history(self) -> IHistory:
        """
        Get the buoy history.
        Returns:
            IHistory: the buoy history
        """
        return History()

    def add(self, buoy: Buoy) -> bool:
        """
        Add a new buoy to the manager.
        Args:
            buoy (Buoy): A new buoy
        Returns:
            bool: Whether the buoy was added or not. A buoy can be rejected if it is not valid.
        """
        return False

    def move(self, buoy: Buoy, coordinates: list[Coordinate]) -> bool:
        """
        Change the location of a buoy.
        Args:
            buoy (Buoy): The buoy to move
            coordinates (list[Coordinate]): The new coordinates
        Returns:
            bool: Whether the buoy was moved. A buoy will not be moved if it does not yet exist.
        """
        return False

    def remove(self, buoy: Buoy) -> bool:
        """
        Remove a buoy.
        Args:
            buoy (Buoy): The buoy to remove
        Returns:
            bool: Whether the buoy was removed. A buoy will not be removed if it does not yet exist.
        """
        return False

    def get_range(self, min: Coordinate, max: Coordinate) -> list[Buoy]:
        """
        Get all buoys within a certain area.
        Args:
            min (Coordinate): The bottom left corner of the search area (Coordinate(x_min, y_min))
            max (Coordinate): The upper right corner of the search area (Coordinate(x_max, y_max))
        Returns:
            list[Buoy]: All buoys within the specified area
        """
        return []

    def get_all(self) -> list[Buoy]:
        """
        Get all buoys.
        Returns:
            list[Buoy]: All buoys contained in the manager
        """
        return []
    
    def get(self, coordinate: Coordinate) -> list[Buoy]:
        """
        Retrieve all buoys located at a specified coordinate.
        Args:
            coordinate (Coordinate): The geographic coordinate to search for buoys
        Returns:
            list[Buoy]: A list of buoys found at the given coordinate
        """
        return []
    
    def get_buoy(self, name: str) -> Buoy | None:
        """
        Get a buoy by its name.
        Args:
            name (str): The unique name of the buoy
        Returns:
            Buoy | None: The buoy corresponding to the name or None if no buoy corresponds to the name.
        """
        return None
    
    def close(self):
        pass

