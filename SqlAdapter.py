import json
import logging
import os
import sqlite3

from backend.src.main.Buoy.Buoy import Buoy
from backend.src.main.DBAdapter.BuoyParser import BuoyParser
from backend.src.main.DBAdapter.IDBAdapter import IDBAdapter
from backend.src.main.DBAdapter.Subscriber.DBSubscriber import DBSubscriber
from datetime import datetime
from backend.src.main.History.IHistory import IHistory
from backend.src.main.Utils.ResourcePath import resource_path


class SqlAdapter(IDBAdapter, IHistory, DBSubscriber):
    """An adapter for a local SQLite database."""
    #Configures the SQLite database connection and creates the table if it does not exist
    def __init__(self, dBAdapter:IDBAdapter,
                 subscriber_topic: str = "UGENT/#", 
                 publisher_topic: str = "UGENT/MCC2/") -> None:
        self.__parser : BuoyParser = BuoyParser()
        self.__topic = subscriber_topic
        self.__user = publisher_topic
        topic = self.__topic.replace("/","_").replace("\\","_").replace("#","")
        self.__filename = f'buoy_data_{topic}.db'
        file_path = os.path.join(os.path.expanduser("~"), self.__filename)
        self.conn = sqlite3.connect(file_path, check_same_thread=False)

        self.__subscribers : list[DBSubscriber] = []
        self.__dBAdapter : IDBAdapter = dBAdapter

        cursor = self.conn.cursor()
        # Table for storing buoy data
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS buoys (
            name TEXT PRIMARY KEY,
            edited_flag INTEGER,        -- 0 = up to date with broker, 1 = not up to date
            json_data TEXT
        )
        ''')
        # Table for storing buoy history
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS buoys_history (
            timestamp TIMESTAMP,
            name TEXT,
            user TEXT,
            action TEXT,
            field TEXT,
            old_value TEXT,
            new_value TEXT,
            FOREIGN KEY (name) REFERENCES buoys (name)
        )
        ''')
        self.conn.commit()
        #self.conn.close()
        print("Connected to database")
        self.__dBAdapter.set_publish_callback(self.set_edited_flag_to_zero)
        self.__dBAdapter.subscribe(self)
        self.init_update()
        
    def __enter__(self):
        return self

    def close(self):
        self.__dBAdapter.unsubscribe(self)
        self.conn.close()
        self.__dBAdapter.close()
    
    # Save buoy in the database (new buoy or update existing buoy)
    def __save(self,arg:Buoy, user:str|None="UGENT/MCC2/ ") -> None:
        try:
            #Check if buoy already exists in the datasbase
            cursor = self.conn.cursor()
            cursor.execute('SELECT json_data FROM buoys WHERE name = ?', (arg.get_name(),))
            row = cursor.fetchone()

            new_time = arg.get_time()

            if row:
                old_time = datetime.strptime(json.loads(row[0])["TIME"], "%Y%m%d-%H%M%S")
                if  new_time >= old_time:
                    ## Buoy already exists, update the existing record
                    print("Update buoy in buffer")
                    data = self.__parser.buoy_to_dict(arg, include_author=True)
                    cursor.execute('''
                    UPDATE buoys
                    SET json_data = ?, edited_flag = 1
                    WHERE name = ?
                    ''', (json.dumps(data), arg.get_name()))

                    ## Insert a new record in the history table
                    # Determine the differences between the old and new JSON data
                    old_data = json.loads(row[0])
                    new_data = self.__parser.buoy_to_dict(arg, include_author=False)
                    for key in new_data:
                        if (old_data.get(key) != new_data.get(key)) & (key != "TIME"):
                            print(type(old_data.get(key)))
                            if not((key == "LATITUDE" or key == "LONGITUDE") and (old_data.get(key) == "0.0" or new_data.get(key) == "0.0" or old_data.get(key) == "" or new_data.get(key) == "")):
                                self.__log_history(arg.get_time(), arg.get_name(), user, "update", key, old_data.get(key), new_data.get(key))
                    
            else:
                ## Buoy does not exist, insert a new record
                #print("Create buoy in buffer")
                logging.info("Create buoy in buffer")
                cursor.execute('''
                    INSERT INTO buoys (name, edited_flag, json_data)
                    VALUES (?, ?, ?)
                ''', (arg.get_name(), 1, json.dumps(self.__parser.buoy_to_dict(arg, include_author=True))))

                self.__log_history(arg.get_time(), arg.get_name(), user, "create", "", "", "")

            self.conn.commit()
        except sqlite3.Error as e:
            #print(f"Database error: {e}")
            logging.warning(f"Database error: {e}")
    # Save buoy in the database (new buoy or update existing buoy)
    def save(self,arg:Buoy) -> bool:
        arg.set_author(self.__user)
        self.__save(arg, self.__user)
        if(self.__dBAdapter.get_connected()):
            result = self.__dBAdapter.save(arg)
            #print("save in dbADapter: " , result)
            logging.info(f"save in dbADapter: {result}")
            if(result):                             #Extra check for when application is disconnected but not known yet
                self.set_edited_flag_to_zero(arg.get_name())
                print("UPDATED ON BROKER!!")
                return
        #ErrorDialog.show_error("Not saved on broker!\nTarget is buffered to publish later.", "No connection", None)
        print("No connection with broker, buoy only saved in buffer")

    # delete buoy from the database
    def delete(self,topic:str) -> bool:
        try:
            cursor = self.conn.cursor()
            cursor.execute('DELETE FROM buoys WHERE name = ?', (topic,))
            if cursor.rowcount == 0:
                #print(f"Warning: No buoy found with name '{topic}'.")
                logging.warning(f"Warning: No buoy found with name '{topic}'.")
            else:
                #print(f"Buoy '{topic}' deleted successfully.")
                logging.info(f"Buoy '{topic}' deleted successfully.")
                # Insert a new record in the history table
                self.__log_history(datetime.now(),topic, self.__user, "delete", "", "", "")

            self.conn.commit()
            if(self.__dBAdapter.get_connected()):
                self.__dBAdapter.delete(topic)
            return True
        except sqlite3.Error as e:
            print(f"Database error occurred: {e}")

    # Get buoys from the database
    def get_buoys(self):
        try:
            cursor = self.conn.cursor()
            cursor.execute('SELECT json_data FROM buoys')
            rows = cursor.fetchall()
            buoys = []

            for row in rows:
                data = json.loads(row[0])
                buoy = self.__parser.dict_to_buoy(data)
                buoys.append(buoy)

            return buoys
        except sqlite3.Error as e:
            #print(f"Database error occurred: {e}")
            logging.warning(f"Database error occurred: {e}")
            return []

    # Set edited_flag to zero if buoy is up to date with the broker
    def set_edited_flag_to_zero(self, topic:str) -> None:
        cursor = self.conn.cursor()
        cursor.execute('UPDATE buoys SET edited_flag = 0 WHERE name = ?', (topic,))
        self.conn.commit()
        [subscriber.update(Buoy("",[])) for subscriber in self.__subscribers]

    
    def is_buoy_edited(self, name:str) -> bool:
        cursor = self.conn.cursor()
        cursor.execute('SELECT edited_flag FROM buoys WHERE name = ?', (name,))
        result = cursor.fetchone()
        if result is None:
            #print(f"Buoy {name} not found")
            logging.warning(f"Buoy {name} not found")
            return False
        return bool(result[0])


    def __log_history(self, time, name, user, action, field, old_value, new_value):
        parts = user.split("/")
        if len(parts) >= 2:
            user = parts[-2]
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                INSERT INTO buoys_history (timestamp, name, user, action, field, old_value, new_value)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (time, name, user, action, field, old_value, new_value))
            self.conn.commit()
        except sqlite3.Error as e:
            #print(f"Database error occurred: {e}")
            logging.warning(f"Database error occurred: {e}")
    
    def get_history(self) -> list:
        try:
            cursor = self.conn.cursor()
            cursor.execute('SELECT * FROM buoys_history')
            rows = cursor.fetchall()
            return rows
        except sqlite3.Error as e:
            #print(f"Database error occurred: {e}")
            logging.warning(f"Database error occurred: {e}")
            return []

    def subscribe(self, subscriber: DBSubscriber) -> None:
        self.__subscribers.append(subscriber)
        for buoy in self.get_buoys():
            subscriber.update(buoy)

    def unsubscribe(self, subscriber: DBSubscriber) -> None:
        if subscriber in self.__subscribers:
            self.__subscribers.remove(subscriber)

    def update(self, buoy: Buoy) -> None:
        
        self.__save(buoy, buoy.get_author())
        self.set_edited_flag_to_zero(buoy.get_name())
        [subscriber.update(buoy) for subscriber in self.__subscribers]

    def init_update(self) -> None:
        if self.__dBAdapter.get_connected():
            #print("Updating edited data on broker...")
            logging.info("Updating edited data on broker...")
            cursor = self.conn.cursor()
            cursor.execute("SELECT name FROM buoys WHERE edited_flag = 1")
            results = cursor.fetchall()
            for (buoy_name,) in results:
                #print(f"UPDATING {buoy_name}")
                logging.info(f"UPDATING {buoy_name}")
                cursor.execute("SELECT json_data FROM buoys WHERE name = ?", (buoy_name,))
                row = cursor.fetchone()
                if row:
                    data = json.loads(row[0])
                    buoy = self.__parser.dict_to_buoy(data)
                    self.__dBAdapter.save(buoy)
                    self.set_edited_flag_to_zero(buoy_name)
                    print("flag down")

    def get_db(self) -> IDBAdapter:
        return self.__dBAdapter
        

