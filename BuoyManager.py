from backend.src.main.Buoy.Buoy import Buoy
from backend.src.main.Buoy.BuoyStatus import BuoyStatus
from backend.src.main.Buoy.BuoyValidator import BuoyValidator
from backend.src.main.BuoyManager.IBuoyManager import IBuoyManager
from backend.src.main.BuoyManager.Subscriber.UpdateSubscriber import UpdateSubscriber
from backend.src.main.DBAdapter.Subscriber.DBSubscriber import DBSubscriber
from backend.src.main.DBAdapter.IDBAdapter import IDBAdapter
from backend.src.main.History.IHistory import IHistory
from backend.src.main.Utils.Coordinate import Coordinate
from rtree import index

class BuoyManager(IBuoyManager, DBSubscriber):
    """The BuoyManager stores buoys and allows for efficient querying using 2D coordinates"""

    def __init__(self, db: IDBAdapter, history: IHistory) -> None:
        self.__db : IDBAdapter = db
        self.__history : IHistory = history
        self.__validator : BuoyValidator = BuoyValidator()
        self.__subscribers : list[UpdateSubscriber] = []

        # RTree for 2D searching, dict for searching by name, __buoys for storing items
        self.__buoys_index : index.Index = index.Index()
        self.__buoy_names : dict[str, int] = {}
        self.__buoys : list[Buoy] = []

        # subscribe to get updates
        self.__db.subscribe(self)

    def get_db(self) -> IDBAdapter:
        return self.__db
    
    def get_history(self) -> IHistory:
        return self.__history

    def __add(self, buoy: Buoy) -> None:
        # append buoy to end
        id = len(self.__buoys)
        self.__buoys.append(buoy)
        
        # Add name to dict
        self.__buoy_names[self.__get_clean_name(buoy)] = id
        
        # Add id to index
        coordinates = buoy.get_coordinates()
        for coordinate in coordinates:
            self.__buoys_index.insert(id, coordinate.get_point())
        
    def add(self, buoy: Buoy) -> bool:
        # Check if name is valid
        if not self.__validator.validName(buoy):
            raise ValueError("Buoy name is not valid")
        if self.__get_clean_name(buoy) in self.__buoy_names:
            if self.__buoys[self.__buoy_names[self.__get_clean_name(buoy)]].get_status() is BuoyStatus.PickedUp:
                #Override removed buoy
                self.__move(buoy, buoy.get_coordinates())
            else:
                raise ValueError("Buoy name already exists")
        self.__add(buoy)
        self.__db.save(buoy)

        # Notify subscribers
        [subscriber.update() for subscriber in self.__subscribers]

        return True

    def __move(self, buoy: Buoy, coordinates: list[Coordinate]) -> bool:
        # Move buoy
        if self.__get_clean_name(buoy) in self.__buoy_names:
            id = self.__buoy_names[self.__get_clean_name(buoy)]

            # Update coordinates
            for coordinate in buoy.get_coordinates():
                self.__buoys_index.delete(id, coordinate.get_point())
            for coordinate in coordinates:
                self.__buoys_index.insert(id, coordinate.get_point())
            buoy.set_coordinates(coordinates)
            
            # Copy new buoy data to old buoy
            self.__buoys[id].__dict__.update(buoy.__dict__)

            return True
        return False

    def move(self, buoy: Buoy, coordinates: list[Coordinate]) -> bool:
        # Move buoy
        if self.__move(buoy, coordinates):
            self.__db.save(buoy)

            # Notify subscribers
            [subscriber.update() for subscriber in self.__subscribers]

            return True
        return False

    def __remove(self, buoy: Buoy) -> bool:
        # If any buoy matches, change its status to picked up
        if self.__get_clean_name(buoy) in self.__buoy_names:
            buoy.set_status(BuoyStatus.PickedUp)

            # Update existing buoy in case the removed buoy does not originate from the manager
            id = self.__buoy_names[self.__get_clean_name(buoy)]
            self.__buoys[id].set_status(BuoyStatus.PickedUp)
            return True
        return False

    def remove(self, buoy: Buoy) -> bool:
        if self.__remove(buoy):
            self.__db.save(buoy)

            # Notify subscribers
            [subscriber.update() for subscriber in self.__subscribers]

            return True
        return False

    def get_range(self, min: Coordinate, max: Coordinate) -> list[Buoy]:
        # Get all matching id's, filter buoys by id, remove duplicates
        ids = set(self.__buoys_index.intersection((min.get_lat(), min.get_long(), max.get_lat(), max.get_long())))

        return [self.__buoys[id] for id in ids]

    def get_all(self) -> list[Buoy]:
        # Get all buoys
        return self.__buoys
    
    def get(self, coordinate: Coordinate) -> list[Buoy]:
        # Get buoys at coordinate
        return self.get_range(coordinate, coordinate)

    def __get(self, coordinate: Coordinate) -> list[int]:
        # Get ids at coordinate
        return list(set(self.__buoys_index.intersection(coordinate.get_point())))

    def get_buoy(self, name: str) -> Buoy | None:
        # Get buoy by name
        name = name.replace(" ", "").lower()
        if name in self.__buoy_names:
            return self.__buoys[self.__buoy_names[name]]
        return None
    
    def update(self, buoy: Buoy) -> None: 
        # Update buoys
        if self.__get_clean_name(buoy) in self.__buoy_names:
            # Buoy has been edited
            old_buoy = self.__buoys[self.__buoy_names[self.__get_clean_name(buoy)]]
            
            # Check if value is different (time is checked first as it ifs nearly guaranteed to change on update)
            # time is checked with 'lower then or equal to' to support obscape buoys!
            if old_buoy and old_buoy.get_time() <= buoy.get_time() and vars(old_buoy) != vars(buoy):
                self.__move(buoy, buoy.get_coordinates())

        elif self.__validator.validName(buoy):
            # Buoy has been added
            self.__add(buoy)
        
        # Notify subscribers
        [subscriber.update() for subscriber in self.__subscribers]

    def subscribe(self, subscriber: UpdateSubscriber) -> None:
        self.__subscribers.append(subscriber)

    def unsubscribe(self, subscriber: UpdateSubscriber) -> None:
        if subscriber in self.__subscribers:
            self.__subscribers.remove(subscriber)

    def close(self):
        self.__db.unsubscribe(self)
        self.__db.close()

    def __get_clean_name(self, buoy: Buoy) -> str:
        # Get clean name for buoy
        return buoy.get_name().replace(" ", "").lower()


