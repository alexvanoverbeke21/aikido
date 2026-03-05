import logging

import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion
import threading
import time
import json
import uuid
import traceback
from backend.src.main.Buoy.Buoy import Buoy
from backend.src.main.DBAdapter.BuoyParser import BuoyParser
from backend.src.main.DBAdapter.Subscriber.DBSubscriber import DBSubscriber
from backend.src.main.DBAdapter.IDBAdapter import IDBAdapter

class DBAdapter(IDBAdapter):
    """An adapter for a mqtt broker."""
    
    def __init__(self, 
                 broker: str = "amats.classemaris.com", 
                 subscriber_topic: str = "UGENT/#", 
                 publisher_topic: str = "UGENT/MCC2/", 
                 username: str = "ugent", 
                 password: str = "ugent", 
                 port: int = 1883, 
                 timeout: int = 5):
        self.__parser: BuoyParser = BuoyParser()
        self.__subscribers: list[DBSubscriber] = []
        threading.excepthook = self.__handle_exception

        self.__client = mqtt.Client(CallbackAPIVersion.VERSION2,client_id=str(uuid.getnode()),protocol=mqtt.MQTTv311,clean_session=True)
        self.__client.username_pw_set(username,password)

        self.__broker = broker
        self.__port = port

        self.__subscriber_topic = subscriber_topic
        self.__publisher_topic = publisher_topic

        # Set up callbacks
        self.__client.on_connect = self.__on_connect
        self.__client.on_message = self.__on_message
        self.__client.on_disconnect = self.__on_disconnect
        self.__client.on_publish = self.__on_publish


        self.__connected = False
        self.__publish_success = False       #Flag to check if last publish is received by broker
        self.__retry_interval = 5
        self.__publisher_connection = False
        self.__subscriber_connection = False
        self.__connected_callback = None        
        self.__publish_callback = None

        self.__publish_id = dict()

        self.__buoys : list[Buoy] = []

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
        #print("TRY TO CONNECT....")
        logging.info("Connecting to MQTT broker...")
        if self.__connected:
            return

        try:
            self.__client.connect(self.__broker,self.__port,keepalive=60)
            self.__client.loop_start()
        except Exception as e:
            #print(f"Connection failed: {e}")
            logging.warning(f"Connection failed: {e}")
            self.__connected = False
            if self.__connected_callback:
                self.__connected_callback(self.__publisher_connection, self.__subscriber_connection)
            self.__schedule_reconnect()

    def __schedule_reconnect(self):
        #print("Scheduling reconnect...")
        logging.info("Scheduling reconnect...")
        threading.Timer(self.__retry_interval, self.__connect_with_broker).start()

    def __on_connect(self,client,userdata,flags,rc,properties) -> None:
        if rc == 0:
            #print("CONNECTED")
            logging.info("Connected to MQTT broker")
            self.__connected = True
            # Subscribe to the topic, if no session is present
            # The client will automatically resubscribe to the topics it was subscribed to before disconnecting
            if not flags.session_present:
                # print("Connected: No exsisting session, subscribing to topics")
                # print(f"Connected with result code {rc}")
                logging.info("Connected: No existing session, subscribing to topics")
                logging.info(f"Connected with result code {rc}")
                result, mid = self.__client.subscribe(self.__subscriber_topic,qos=1)
                if result != mqtt.MQTT_ERR_SUCCESS:
                    #print(f"Can not subscribe to {self.__subscriber_topic}")
                    logging.error(f"Can not subscribe to {self.__subscriber_topic}")
                else:
                    #print(f"Succesfully subscribed to {self.__subscriber_topic}")
                    logging.info(f"Succesfully subscribed to {self.__subscriber_topic}")
                    self.__subscriber_connection = True
            else:
                #print("Connected: Session already present, no need to re-subscribe")
                logging.info("Connected: Session already present, no need to re-subscribe")
                self.__subscriber_connection = True
            
            #Test if client can publish:
            test_publish_buoy = Buoy("",[])
            result, mid = self.__client.publish(f"{self.__publisher_topic}Publish_test"+" JSON",json.dumps(self.__parser.buoy_to_dict(test_publish_buoy)),retain=True, qos=1)
            #print("result of test_publish: ", result)
            logging.info(f"result of test_publish: {result}")
            if result != mqtt.MQTT_ERR_SUCCESS:
                #print(f"Not allowed to publish: {mqtt.error_string(result)}")
                logging.warning(f"Not allowed to publish: {mqtt.error_string(result)}")
                self.__publisher_connection = False
            else:
                #print("Allowed to publish")
                logging.info("Allowed to publish")
                self.__publisher_connection = True
                #Delete test message
                self.__client.publish(f"{self.__publisher_topic}Publish_test JSON", payload="", qos=1, retain=True)
            if self.__connected_callback:
                self.__connected_callback(self.__publisher_connection, self.__subscriber_connection)
            for subscriber in self.__subscribers:
                subscriber.init_update()

        else: 
            #print(f"Failed to connect, return code {rc}")
            logging.warning(f"Failed to connect, return code {rc}")
            if self.__connected_callback:
                self.__connected_callback(False, False)


    def __on_disconnect(self, client, userdata, disconnect_flags, reason_code, properties) -> None:
        #print("DISCONNECTED")
        logging.warning("Disconnected from MQTT broker")
        self.__connected = False
        self.__publisher_connection = False
        self.__subscriber_connection = False
        if reason_code != 0:
            #print(f"Unexpected disconnection from MQTT broker: {reason_code}")
            logging.warning(f"Unexpected disconnection from MQTT broker: {reason_code}")
        else:
            #print(f"Disconnected gracefully: {reason_code}")
            logging.info(f"Disconnected gracefully: {reason_code}")
        if self.__connected_callback:
            
            self.__connected_callback(self.__publisher_connection, self.__subscriber_connection)
        
    def __on_message(self,client,userdata,message) -> None:
        #print("Message received: ",message.topic)
        logging.info(f"Message received: {message.topic}")
        #print("Topic:",message.topic,"\nreceived message =", str(message.payload.decode("utf-8")),"\nRetain message:",message.retain)
        
        if(message.payload.decode("utf-8")):
            user = message.topic.strip().split("/")[-2]
            data = json.loads(message.payload.decode("utf-8"))
            data["AUTHOR"] = user
            

            self.__last_message = data
            #print("Message received")
            self.__message_event.set()
            buoy = self.__parser.dict_to_buoy(data)
            self.__buoys.append(buoy)

            # push update to all subscribers
            [subscriber.update(buoy) for subscriber in self.__subscribers]

        else:
            #print("DELETE MESSAGE!!")
            logging.info("DELETE MESSAGE!!")
        
    def save(self,arg:Buoy) -> bool:
        payload = self.__parser.buoy_to_dict(arg)
        try:
            if self.__client.is_connected():
                #print("save called")
                #print("author   ", arg.get_author())
                logging.info("save called")
                logging.info("author   ", arg.get_author())
                self.__publish_success = False

                result, mid = self.__client.publish(f"{arg.get_author()}{payload['NAME']}"+" JSON",json.dumps(payload),retain=True, qos=1)
                self.__publish_id[mid] = arg.get_name()
                if result != mqtt.MQTT_ERR_SUCCESS:
                    #print(f"Message not published: {mqtt.error_string(result)}")
                    logging.warning(f"Message not published: {mqtt.error_string(result)}")
                    if self.__connected_callback:
                        self.__publisher_connection = False
                        self.__connected_callback(self.__publisher_connection, self.__subscriber_connection)
                    return False
                
                timeout = time.time()+2         #Wacht voldoende lang om on_publish te ontvangen
                while not self.__publish_success and time.time() < timeout:
                    time.sleep(0.05)

                if self.__publish_success:
                    if self.__connected_callback:
                        self.__publisher_connection = True
                        self.__connected_callback(self.__publisher_connection, self.__subscriber_connection)
                    return True
                
            else:
                #print("Cannot publish, client not connected")
                logging.warning("Cannot publish, client not connected")
                if self.__connected_callback:
                        self.__publisher_connection = False
                        self.__connected_callback(self.__publisher_connection, self.__subscriber_connection)
                return False
        except Exception as e:
            #print(f"Error publishing message: {e}")
            logging.warning(f"Error publishing message: {e}")
            return False
        return False
    
    def __on_publish(self, client, userdata, mid, reasonCode, properties) -> None:
        if(self.__publish_id.get(mid)):
            print(f"{self.__publish_id[mid]}  Message published")
            if self.__publish_callback:
                self.__publish_callback(self.__publish_id[mid])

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
        
    def delete(self,topic:str) -> bool:
        if self.__connected:
            result = self.__client.publish(f"{self.__publisher_topic}{topic}",payload=b"",retain=True)
            result.wait_for_publish()
            #print(f"Delete request sent for topic")
            logging.info(f"Delete request sent for topic")
            return True
        return False

    def reconnect(self) -> None:
        while not self.__connected:
            try:
                #print("Attempting to reconnect...")
                logging.info("Attempting to reconnect...")
                self.__client.reconnect()
                time.sleep(2)
            except Exception as e:
                #print(f"Reconnection failed: {e}")
                logging.warning(f"Reconnection failed: {e}")
                time.sleep(5)
    
    def connect(self) -> None:
        if not self.__connected:
            self.__client.reconnect()
            self.__client.loop_start()
    
    def close(self) -> None:
        if self.__connected:
            self.__client.disconnect()
            #print("Disconnected")
            logging.info("Disconnected")
        else:
            #print("Client wasn't connected anymore")
            logging.warning("Client wasn't connected anymore")
    
    def get_buoys(self) -> list[Buoy]:
        return self.__buoys
    
    def get_connected(self) -> bool:
        return self.__connected
    
    def subscribe(self, subscriber: DBSubscriber) -> None:
        [subscriber.update(buoy) for buoy in self.__buoys]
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
            callback(self.__publisher_connection, self.__subscriber_connection)
        else:
            callback(False, False)

    def set_publish_callback(self, callback) -> None:
        self.__publish_callback = callback

    def __handle_exception(self, args):
        try:
            self.__client.disconnect()
        except Exception as args:
            #print(f"Error while disconnecting: {args}")
            logging.warning(f"Error while disconnecting: {args}")

        print(traceback.print_exception(args.exc_type, args.exc_value, args.exc_traceback))

