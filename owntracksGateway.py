#!/usr/bin/python3

__app__ = "owntrackGateway"
__VERSION__ = "0.01"
__DATE__ = "24.03.2025"
__author__ = "Markus Schiesser"
__contact__ = "M.Schiesser@gmail.com"
__copyright__ = "Copyright (C) 2025 Markus Schiesser"
__license__ = 'GPL v3'

import os
import sys
import yaml
import json
import time
import jsonschema
from jsonschema import validate, ValidationError
from pathlib import Path
import paho.mqtt.client as mqtt
from src.ApiEndpoint import startHTTPServer
from src.AppLogger import AppLogger
from src.MqttWrapper import MqttWrapper
from src.DataManager import DataManager




class Gateway(object):
    def __init__(self,configfile):
        self._httpd = None
        self._configFile = configfile
        self._log = AppLogger(module_name=__app__, class_name=self.__class__.__name__)
        self._schema = None
        self._loadSchema()

    def _loadSchema(self):
        """Load JSON schema for OwnTracks messages"""
        try:
            schema_path = Path(__file__).parent / 'src' / 'owntracks-schema.json'
            with open(schema_path, 'r') as f:
                self._schema = json.load(f)
            self._log.info(f"JSON schema loaded from {schema_path}")
        except Exception as e:
            self._log.error(f"Failed to load JSON schema: {e}")
            self._schema = None

    def _validateMessage(self, data: dict) -> tuple[bool, str]:
        """Validate message against JSON schema
        
        Args:
            data: Dictionary containing the message data
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if self._schema is None:
            self._log.warning("Schema not loaded, skipping validation")
            return True, ""
        
        try:
            validate(instance=data, schema=self._schema)
            self._log.debug("Message validated successfully")
            return True, ""
        except ValidationError as e:
            error_msg = f"Schema validation failed: {e.message}"
            self._log.error(error_msg)
            return False, error_msg
        except Exception as e:
            error_msg = f"Unexpected validation error: {str(e)}"
            self._log.error(error_msg)
            return False, error_msg
        self._schema = None
        self._loadSchema()

    def readConfig(self):

        _location = os.path.realpath(os.path.join(os.getcwd(),os.path.dirname(__file__)))

        try:
            with open(os.path.join(_location,self._configFile), mode="r", encoding="utf-8") as f:
                _config = yaml.safe_load(f.read())
        except IOError as e:
            self._log.error(f"IO Error reading config file: {e}")
        except:
            self._log.error(f'Config file not found {self._configFile}')
            sys.exit()

        self._brokerConfig = _config.get('BROKER',None)
        self._dataConfig = _config.get('DATA',None)
        return True

    def startLogger(self):
        self._log.info(f"Logger initialized for {__app__}")
        return True

    def startBroker(self):
        _broker = self._brokerConfig.get('BROKER','127.0.0.1')
        _port = self._brokerConfig.get('PORT',1883)

        _last_will_topic = self._brokerConfig['LWT_TOPIC']
        _last_will_message = 'OFFLINE'
        _last_will_retain = True

        self._mqtt = MqttWrapper(broker=_broker,
                                port=_port,
                                last_will_topic=_last_will_topic,
                                last_will_message=_last_will_message,
                                last_will_retain=_last_will_retain,
                                last_will_qos= 1
                                )

        self._mqtt.setConnectionLostCallback(self.callbackBrokerConnectionLost())
        self._mqtt.connect()

        time.sleep(2)
        self._mqtt.publish(topic=_last_will_topic, message='ONLINE')

    def callbackBrokerConnectionLost(self):
        self._log.error('Connection lost to MQTT broker')

    def publishMesg(self,topic,payload):
        self._log.debug(f'Publishing message: {payload}')
        self._mqtt.publish(topic, json.dumps(payload), retain=True)
        time.sleep(1)

    def startHTTPServer(self,host='0.0.0.0',port=8083,callback=None):
        self._httpd = startHTTPServer(host,port,callback)

    def load_json_schema(self,file_path):
        try:
            with open(file_path, "r") as file:
                schema = json.load(file)
            return schema
        except Exception as e:
            self._log.error(f"An error occurred while loading the schema: {e}")

    def initDataManager(self):
        """Initialize the DataManager instance"""
        try:
            # Get data directory from config or use default
            data_dir_config = self._dataConfig.get('DATA_DIR', './data') if self._dataConfig else './data'
            
            # Create DataManager instance
            self._dataManager = DataManager(data_dir=data_dir_config, logger=self._log)
            
            # Get the application directory and initialize
            app_dir = Path(__file__).resolve().parent
            self._dataManager.initDataDirectory(base_path=app_dir)
            
            return True
        except Exception as e:
            self._log.error(f"Error initializing DataManager: {e}")
            return False

    def msgHandler(self,user:str,device:str,data:str):
        self._log.debug(f'Message handler: user={user}, device={device}, data={data}')
        
        # Validate incoming message against JSON schema
        is_valid, error_msg = self._validateMessage(data)
        if not is_valid:
            self._log.error(f"Invalid message from {user}/{device}: {error_msg}")
            return False, {"error": "Invalid message format", "details": error_msg}

        if 'location' in data.get('_type','empty'):
            self._log.debug('Processing location message')
            self.publishMesg(topic=self._brokerConfig.get('PUBLISH') + '/' + user + '/' + device, payload=data)
            self._dataManager.saveData(user, device, "location", data)
        else:
            self._log.debug('Non-location message received')

        _data = self._dataManager.readAllLocationData()
        self._log.debug(f'Returning data: {_data}')
        return True, _data

    def start(self, handler_class=None):
        self.readConfig()
        self.startLogger()
        self.initDataManager()
        self.startBroker()
        self.startHTTPServer(host='0.0.0.0',port=8083,callback=self.msgHandler)
        try:
            self._log.info('Starting server')
            self._httpd.serve_forever()
        except KeyboardInterrupt:
            self._log.info('Shutdown requested')
            pass
        self._httpd.server_close()

if __name__ == '__main__':
    gw = Gateway('owntracksGateway.yaml')
    gw.start()
