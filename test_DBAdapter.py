from backend.src.main.DBAdapter.DBAdapter import DBAdapter
import time

from backend.src.main.Buoy.Buoy import Buoy
from backend.src.main.Utils.Coordinate import Coordinate



if __name__ == "__main__":
    try:
        db = DBAdapter()
        print("Press Ctrl+C to exit...")
        coord = Coordinate(52.379189, 4.899431)
        buoy = Buoy(name="Test-buoy1",coordinates=[coord])
        db.save(buoy)

        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("Exiting...")
        db.close()