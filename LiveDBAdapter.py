from datetime import datetime, timezone
import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion
import threading
import time
import json
import uuid
import traceback
from backend.src.main.Buoy.Buoy import Buoy
from backend.src.main.Buoy.BuoyIcon import BuoyIcon
from backend.src.main.DBAdapter.BuoyParser import BuoyParser
from backend.src.main.DBAdapter.Subscriber.DBSubscriber import DBSubscriber
from backend.src.main.DBAdapter.IDBAdapter import IDBAdapter
from backend.src.main.History.IHistory import IHistory
from backend.src.main.Utils.Coordinate import Coordinate

class LiveDBAdapter(IDBAdapter, IHistory):
    """An adapter for a mqtt broker."""
    """Adapter for OBSCAPE buoys"""
    
    def __init__(self, 
                 broker: str = "amats.classemaris.com", 
                 subscriber_topic: str = "UGENT",  
                 username: str = "ugent", 
                 password: str = "ugent", 
                 port: int = 1883, 
                 timeout: int = 5):

        self.__subscribers: list[DBSubscriber] = []
        threading.excepthook = self.__handle_exception

        self.__client = mqtt.Client(CallbackAPIVersion.VERSION2,client_id=str(uuid.getnode())+"obscape",protocol=mqtt.MQTTv311,clean_session=True)
        self.__client.username_pw_set(username,password)

        self.__broker = broker
        self.__port = port

        self.__subscriber_topic = subscriber_topic

        # Set up callbacks
        self.__client.on_connect = self.__on_connect
        self.__client.on_message = self.__on_message
        self.__client.on_disconnect = self.__on_disconnect

        self.__connected = False
        self.__retry_interval = 5
        self.__subscriber_connection = False
        self.__connected_callback = None

        self.__buoys : dict[str,Buoy] = dict()

        self.__connect_with_broker()

        self.__last_message = None
        self.__message_event = threading.Event()

        start_time = time.time()
        while not self.__connected:
            if time.time() - start_time > timeout:
                print("Connection timed out")
                break
            time.sleep(0.1)        

    def __connect_with_broker(self):
        print("TRY TO CONNECT....")
        if self.__connected:
            return

        try:
            self.__client.connect(self.__broker,self.__port,keepalive=60)
            self.__client.loop_start()
        except Exception as e:
            print(f"Connection failed: {e}")
            self.__connected = False
            if self.__connected_callback:
                self.__connected_callback(self.__subscriber_connection)
            self.__schedule_reconnect()

    def __schedule_reconnect(self):
        print("Scheduling reconnect...")
        threading.Timer(self.__retry_interval, self.__connect_with_broker).start()

    def __on_connect(self,client,userdata,flags,rc,properties) -> None:
        if rc == 0:
            print("CONNECTED WITH OBSCAPE BROKER")
            self.__connected = True
            # Subscribe to the topic, if no session is present
            # The client will automatically resubscribe to the topics it was subscribed to before disconnecting
            if not flags.session_present:
                print("Connected: No exsisting session, subscribing to topics")
                print(f"Connected with result code {rc}")
                result, mid = self.__client.subscribe(f"{self.__subscriber_topic}/+/time",qos=1)
                result, mid = self.__client.subscribe(f"{self.__subscriber_topic}/+/lat",qos=1)
                result, mid = self.__client.subscribe(f"{self.__subscriber_topic}/+/lon",qos=1)
                if result != mqtt.MQTT_ERR_SUCCESS:
                    print(f"Can not subscribe to {self.__subscriber_topic}")
                else:
                    print(f"Succesfully subscribed to {self.__subscriber_topic}")
                    self.__subscriber_connection = True
            else:
                print("Connected: Session already present, no need to re-subscribe")
                self.__subscriber_connection = True
            
            if self.__connected_callback:
                self.__connected_callback(self.__subscriber_connection)
            for subscriber in self.__subscribers:
                subscriber.init_update()

        else: 
            print(f"Failed to connect, return code {rc}")
            if self.__connected_callback:
                self.__connected_callback(False)


    def __on_disconnect(self, client, userdata, disconnect_flags, reason_code, properties) -> None:
        print("DISCONNECTED")
        self.__connected = False
        self.__subscriber_connection = False
        if reason_code != 0:
            print(f"Unexpected disconnection from MQTT broker: {reason_code}")
        else:
            print(f"Disconnected gracefully: {reason_code}")
        if self.__connected_callback:
            self.__connected_callback(self.__subscriber_connection)
        
    def __on_message(self,client,userdata,message) -> None:
        print("Message received by OBSCAPE: ",message.topic)
        #print("Topic:",message.topic,"\nreceived message =", str(message.payload.decode("utf-8")),"\nRetain message:",message.retain)

        if(message.payload.decode("utf-8")):
            id = message.topic.split("/")[-2]
            key_data = message.topic.split("/")[-1]
            data = message.payload.decode("utf-8")

            self.__last_message = data
            #print("Message received")
            self.__message_event.set()
            if(id in self.__buoys.keys()):
                buoy = self.__buoys.get(id)
            else:
                buoy = Buoy(name=id, coordinates=[], icon=BuoyIcon["obscape_tracker"], time=None)

            if buoy:
                match key_data:
                    case "lat":
                        if(buoy.get_coordinates() != []):
                            lon = buoy.get_coordinates()[0].get_long()
                        else: lon = 0.0
                        buoy.set_coordinates(coordinates=[Coordinate(float(data), lon)])
                    case "lon":
                        if(buoy.get_coordinates() != []):
                            lat = buoy.get_coordinates()[0].get_lat()
                        else: lat = 0.0
                        buoy.set_coordinates(coordinates=[Coordinate(lat, float(data))])
                    case "time":
                        buoy.update_time(datetime.fromtimestamp(int(data), tz=timezone.utc).replace(tzinfo=None))

                self.__buoys[id] = buoy

                # push update to all subscribers
                [subscriber.update(buoy) for subscriber in self.__subscribers]

        else:
             print("DELETE MESSAGE!!")

    #def load(self,topic:str):
    #    self.__last_message = None
    #    
    #    self.__client.subscribe(f"{self.__subscriber_topic}/#"+topic)
    #    self.__message_event.clear()
    #    received = self.__message_event.wait(timeout=5)
    #
    #    if received and self.__last_message:
    #        print(f"Returning last message:{self.__last_message}")
    #        return self.__last_message
    #    else:
    #        print("Timout, message not received")
    #        return (None,None)

    def reconnect(self) -> None:
        while not self.__connected:
            try:
                print("Attempting to reconnect...")
                self.__client.reconnect()
                time.sleep(2)
            except Exception as e:
                print(f"Reconnection failed: {e}")
                time.sleep(5)
    
    def connect(self) -> None:
        if not self.__connected:
            self.__client.reconnect()
            self.__client.loop_start()
    
    def close(self) -> None:
        if self.__connected:
            self.__client.disconnect()
            print("Disconnected")
        else:
            print("Client wasn't connected anymore")
    
    def get_buoys(self) -> list[Buoy]:
        return list(self.__buoys.values())
    
    def get_connected(self) -> bool:
        return self.__connected
    
    def subscribe(self, subscriber: DBSubscriber) -> None:
        [subscriber.update(buoy) for buoy in self.__buoys.values()]
        self.__subscribers.append(subscriber)

    def unsubscribe(self, subscriber: DBSubscriber) -> None:
        if subscriber in self.__subscribers:
            self.__subscribers.remove(subscriber)

    def set_connected_callback(self, callback) -> None:
        """
        Set a callback for when the connection status changes
        """
        self.__connected_callback = callback
        if self.__connected:
            callback(self.__subscriber_connection)
        else:
            callback(False)

    def __handle_exception(self, args):
        try:
            self.__client.disconnect()
        except Exception as args:
            print(f"Error while disconnecting: {args}")

        print(traceback.print_exception(args.exc_type, args.exc_value, args.exc_traceback))

