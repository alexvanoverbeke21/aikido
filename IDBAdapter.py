from backend.src.main.Buoy.Buoy import Buoy
from backend.src.main.DBAdapter.Subscriber.DBSubscribable import DBSubscribable

class IDBAdapter(DBSubscribable):
    def get_db(self):
        """
        Get the next adapter.
        Returns:
            IDBAdapter|None: The next adapter
        """
        return None
    
    def save(self,arg:Buoy) -> bool:
        """
        Save a buoy.
        Args:
            arg (Buoy): The buoy instance to be saved
        """
        return True
        
    def delete(self,topic:str) -> bool:
        """
        Delete a buoy.
        Args:
            topic (str): The name of the buoy instance to be deleted
        """
        return True
    
    def get_connected(self) -> bool:
        """
        Check whether the adapter is currently connected to it's data source.
        Returns:
            bool: Whether the adapter currently has connection or not
        """
        return False
    
    def close(self) -> None:
        """
        Close the connection with the data source.
        """
        pass

    def set_reconnected_callback_sqlAdapter(self, callback) -> None:
        pass

    def set_publish_callback(self,callback) -> None:
        pass

    def set_connected_callback(self,callback) -> None:
        pass