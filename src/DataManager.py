#!/usr/bin/python3
"""
DataManager - Handles all data persistence operations
"""

import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from src.AppLogger import AppLogger


class DataManager:
    """Manages data storage and retrieval for the Owntracks Gateway"""
    
    def __init__(self, data_dir: str = './data', logger=None):
        """
        Initialize DataManager
        
        Args:
            data_dir: Path to the data directory (relative or absolute)
            logger: Optional AppLogger instance for logging operations (will create one if not provided)
        """
        self._dataDir = None
        self._data_dir_config = data_dir
        
        # Use provided logger or create new AppLogger instance
        if logger is not None:
            self._log = logger
        else:
            self._log = AppLogger(module_name="DataManager", class_name=self.__class__.__name__)
        
    def initDataDirectory(self, base_path: Optional[Path] = None):
        """
        Initialize data directory from config
        
        Args:
            base_path: Base path to resolve relative paths against (defaults to current directory)
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # Use provided base path or current directory
            if base_path is None:
                base_path = Path.cwd()
            
            # Create absolute path to data directory
            if Path(self._data_dir_config).is_absolute():
                self._dataDir = Path(self._data_dir_config)
            else:
                self._dataDir = base_path / self._data_dir_config
            
            # Create directory if it doesn't exist
            self._dataDir.mkdir(parents=True, exist_ok=True)
            
            self._log.info(f"Data directory initialized: {self._dataDir}")
            return True
            
        except Exception as e:
            self._log.error(f"Error initializing data directory: {e}")
            return False
    
    def saveData(self, user: str, device: str, datatype: str, data: dict) -> bool:
        """
        Save data to {data_dir}/{user}/{device}/{datatype}.json
        
        Args:
            user: Username/user identifier
            device: Device identifier
            datatype: Type of data (e.g., 'location', 'card')
            data: Dictionary containing the data to save
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            if self._dataDir is None:
                raise ValueError("Data directory not initialized. Call initDataDirectory() first.")
            
            # Create directory structure
            user_dir = self._dataDir / user / device
            user_dir.mkdir(parents=True, exist_ok=True)
            
            # Create file path
            filepath = user_dir / f'{datatype}.json'
            
            # Save data to file
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2)
            
            self._log.debug(f"Data saved to {filepath}")
            return True
            
        except Exception as e:
            self._log.error(f"Error saving data: {e}")
            return False
    
    def readAllLocationData(self, max_age_days: int = 1) -> List[Dict]:
        """
        Read all location data from subdirectories that are newer than specified days
        Also read card.json if available in the same directory
        
        Args:
            max_age_days: Maximum age of files to read in days (default: 1)
            
        Returns:
            List of dictionaries with location and card data
        """
        data_list = []
        
        try:
            if self._dataDir is None:
                self._log.warning("Data directory not initialized")
                return data_list
                
            # Calculate the cutoff time
            cutoff_time = datetime.now() - timedelta(days=max_age_days)
            
            # Check if data directory exists
            if not self._dataDir.exists():
                self._log.warning(f"Data directory does not exist: {self._dataDir}")
                return data_list
            
            # Walk through all subdirectories
            for user_dir in self._dataDir.iterdir():
                if not user_dir.is_dir():
                    continue
                    
                for device_dir in user_dir.iterdir():
                    if not device_dir.is_dir():
                        continue
                    
                    # Look for location.json file
                    location_file = device_dir / 'location.json'
                    
                    if location_file.exists() and location_file.is_file():
                        # Check if file is newer than cutoff time
                        file_mod_time = datetime.fromtimestamp(location_file.stat().st_mtime)
                        
                        if file_mod_time > cutoff_time:
                            try:
                                # Read location data
                                with open(location_file, 'r', encoding='utf-8') as f:
                                    location_data = json.load(f)
                                
                                data_list.append(location_data)
                                
                                # Check for card.json in the same directory
                                card_file = device_dir / 'card.json'
                                if card_file.exists() and card_file.is_file():
                                    # Check when the card file was last accessed
                                    card_stat = card_file.stat()
                                    card_access_time = datetime.fromtimestamp(card_stat.st_atime)
                                    time_since_access = datetime.now() - card_access_time
                                    
                                    # Only read if file wasn't accessed in the last hour
                                    if time_since_access >= timedelta(hours=1):
                                        try:
                                            with open(card_file, 'r', encoding='utf-8') as f:
                                                card_data = json.load(f)
                                            data_list.append(card_data)
                                            self._log.debug(f"Added card data for {user_dir.name}/{device_dir.name} (last accessed {time_since_access.total_seconds():.0f}s ago)")
                                        except Exception as e:
                                            self._log.warning(f"Error reading card file {card_file}: {e}")
                                    else:
                                        self._log.debug(f"Skipping card for {user_dir.name}/{device_dir.name}, accessed {time_since_access.total_seconds():.0f}s ago")
                                
                                self._log.debug(f"Loaded location data for {user_dir.name}/{device_dir.name}")
                                
                            except Exception as e:
                                self._log.error(f"Error reading location file {location_file}: {e}")
            
            self._log.info(f"Loaded {len(data_list)} location entries from data directory")
            
        except Exception as e:
            self._log.error(f"Error reading location data: {e}")
        
        return data_list
    
    def readAllCardData(self) -> List[Dict]:
        """
        Read all card.json files from all subdirectories
        
        Returns:
            List of dictionaries with card data
        """
        card_list = []
        
        try:
            if self._dataDir is None:
                self._log.warning("Data directory not initialized")
                return card_list
            
            # Check if data directory exists
            if not self._dataDir.exists():
                self._log.warning(f"Data directory does not exist: {self._dataDir}")
                return card_list
            
            # Walk through all subdirectories
            for user_dir in self._dataDir.iterdir():
                if not user_dir.is_dir():
                    continue
                    
                for device_dir in user_dir.iterdir():
                    if not device_dir.is_dir():
                        continue
                    
                    # Look for card.json file
                    card_file = device_dir / 'card.json'
                    
                    if card_file.exists() and card_file.is_file():
                        try:
                            # Read card data
                            with open(card_file, 'r', encoding='utf-8') as f:
                                card_data = json.load(f)
                            
                            # Add metadata about the file
                            card_entry = {
                                'user': user_dir.name,
                                'device': device_dir.name,
                                'card': card_data,
                                'card_file': str(card_file)
                            }
                            
                            card_list.append(card_entry)
                            
                            self._log.debug(f"Loaded card data for {user_dir.name}/{device_dir.name}")
                            
                        except Exception as e:
                            self._log.error(f"Error reading card file {card_file}: {e}")
            
            self._log.info(f"Loaded {len(card_list)} card entries from data directory")
            
        except Exception as e:
            self._log.error(f"Error reading card data: {e}")
        
        return card_list
    
    def get_data_directory(self) -> Optional[Path]:
        """
        Get the current data directory path
        
        Returns:
            Path object or None if not initialized
        """
        return self._dataDir
