from backend.src.main.BuoyManager.IBuoyManager import IBuoyManager
from backend.src.main.Buoy.Buoy import Buoy
from backend.src.main.Utils.Coordinate import Coordinate
from backend.src.main.DBAdapter.DummyAdapter import DummyAdapter

class DummyBuoyManager(IBuoyManager):
    def __init__(self):
        self._db = DummyAdapter()

    def get_db(self):
        return self._db

    def add(self, buoy: Buoy) -> bool:
        return False

    def move(self, buoy: Buoy, coordinates: list[Coordinate]) -> bool:
        return False

    def remove(self, buoy: Buoy) -> bool:
        return False

    def get_range(self, min: Coordinate, max: Coordinate) -> list[Buoy]:
        return []

    def get_all(self) -> list[Buoy]:
        return []

    def get(self, coordinate: Coordinate) -> list[Buoy]:
        return []

    def get_buoy(self, name: str) -> Buoy | None:
        return None

    def close(self):
        pass
