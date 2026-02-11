from pathlib import Path
import json
from src.AppLogger import AppLogger

class DataStore(object):
    def __init__(self, storefile):
        self._filePath = Path(storefile)
        self._locationStore = {}
        self._log = AppLogger(module_name="DataStore", class_name=self.__class__.__name__)
        self._log.info(f"DataStore initialized with file: {storefile}")

    def addData(self, user: str, device: str, data: str):
        self._log.debug(f"Adding data for user={user}, device={device}")
        
        # Load existing data if file exists
        if self._filePath.exists():
            with open(self._filePath, 'r') as file:
                self._locationStore = json.load(file)
                self._log.debug("Existing data file loaded")
        else:
            self._log.debug("No existing file, creating new store")
            self._locationStore = {}
        
        # Add user if not exists
        if not user in self._locationStore:
            self._log.debug(f"Adding new user: {user}")
            self._locationStore.update({user: {}})
        
        # Add device data
        self._locationStore[user][device] = data
        self._log.debug(f"Data added for {user}/{device}")
        
        # Save to file
        with open(self._filePath, 'w') as outfile:
            outfile.write(json.dumps(self._locationStore, indent=4))
        
        self._log.info(f"Data saved to {self._filePath}")

    def getData(self, user: str, device: str):
        """Get data for a specific user and device"""
        try:
            if self._filePath.exists():
                self._log.debug(f"Reading data for user={user}, device={device}")
                with open(self._filePath, 'r') as file:
                    self._locationStore = json.load(file)
                    self._log.debug("Data loaded successfully")
            else:
                self._log.warning(f"Data file not found: {self._filePath}")
            return self._locationStore
        except Exception as e:
            self._log.error(f"Error reading data: {e}")
            return {}

    def getData2(self, user: str, device: str):
        """Get data from alternative location store file"""
        try:
            with open('locationStore2.json', 'r') as file:
                self._locationStore = json.load(file)
            self._log.debug("Data loaded from locationStore2.json")
            return self._locationStore
        except Exception as e:
            self._log.error(f"Error reading locationStore2.json: {e}")
            return {}






if __name__ == '__main__':
    _data = '{"bs": 1, "p": 93.403999999999996, "batt": 1, "tid": "03", "_type": "location","topic": "owntracks/xxx/03", "alt": 573, "ssid": "laudanum.net", "lon": 7.5546380000000001, "vel": 0,"bssid": "c:8e:29:fa:55:91", "t": "u", "conn": "w", "vac": 3, "acc": 5, "tst": 1742672232,"lat": 45.014260999999998, "m": 2, "inrids": [], "inregions": []}'

    ds = DataStore('./test_locationStore.json')

    ds.addData('testuser1', 'iphone1', 'ggg')
    ds.addData('testuser2', 'iphone2', 'xxx')
    ds.addData('testuser1', 'iphone12', 'fff')
    ds.addData('testuser2', 'iphone2', _data)
    ds.addData('testuser3', 'iphone3', 'ggggg')

    ds.getData('testuser1', 'iphone1')

