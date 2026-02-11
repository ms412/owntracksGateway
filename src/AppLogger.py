import logging
import logging.handlers
import os
import yaml
from typing import Optional, Dict, Any
try:
    import logging_loki
    LOKI_AVAILABLE = True
except ImportError:
    LOKI_AVAILABLE = False



class AppLogger:
    """
    Logger that adapts severity per module based on a YAML config file.
    Supports syslog, file, console, and Loki (Grafana) destinations.
    """

    def __init__(self, module_name: str, class_name: str, config_path: str = "logging_config.yaml"):
        self.module_name = module_name
        self.class_name = class_name
        self.config_path = config_path

        # Load YAML configuration
        self.config = self._load_config()

        # Create a logger instance associated with the class
        self.logger = logging.getLogger(class_name)

        # Set level dynamically based on module
        log_level = self._get_log_level_for_module(module_name)
        self.logger.setLevel(log_level)

        # Create handler dynamically (Syslog / File / Console)
        handler = self._create_handler()

        # Set formatter with module/class/line info
        log_format = self.config.get(
            "log_format",
            "%(asctime)s [%(levelname)s] %(module)s.%(name)s:%(lineno)d - %(message)s"
        )
        formatter = logging.Formatter(log_format)
        handler.setFormatter(formatter)

        # Prevent duplicate handlers if re-instantiated
        if not self.logger.handlers:
            self.logger.addHandler(handler)

    def _load_config(self):
        """Load YAML-based logging configuration."""
        if os.path.exists(self.config_path):
            with open(self.config_path, "r") as f:
                return yaml.safe_load(f)
        return {}

    def _get_log_level_for_module(self, module_name: str):
        """Return appropriate log level for module."""
        levels = self.config.get("log_levels", {})
        level_str = levels.get(module_name, levels.get("default", "WARNING"))
        return getattr(logging, level_str.upper(), logging.WARNING)

    def _create_handler(self):
        """Select and create the appropriate logging handler."""
        destination = self.config.get("destination", "console").lower()

        if destination == "syslog":
            syslog_addr = self.config.get("syslog_address", "/dev/log")
            return logging.handlers.SysLogHandler(address=syslog_addr)

        elif destination == "file":
            log_file = self.config.get("log_file", "application.log")
            return logging.FileHandler(log_file)

        elif destination == "console":
            return logging.StreamHandler()

        elif destination == "loki":
            if not LOKI_AVAILABLE:
                raise ImportError("python-logging-loki is not installed. Install with: pip install python-logging-loki")
            
            loki_url = self.config.get("loki_url")
            if not loki_url:
                raise ValueError("loki_url must be specified in config when using Loki destination")
            
            # Get additional Loki configuration
            loki_auth = self.config.get("loki_auth")  # tuple (username, password)
            loki_labels = self.config.get("loki_labels", {})
            loki_version = self.config.get("loki_version", "1")
            
            # Add module and class to labels
            loki_labels.update({
                "module": self.module_name,
                "class": self.class_name
            })
            
            return logging_loki.LokiHandler(
                url=loki_url,
                tags=loki_labels,
                auth=loki_auth,
                version=loki_version
            )

        else:
            raise ValueError(f"Unknown logging destination: {destination}")

    # Logging API wrappers
    def debug(self, msg): self.logger.debug(msg)
    def info(self, msg): self.logger.info(msg)
    def warning(self, msg): self.logger.warning(msg)
    def error(self, msg): self.logger.error(msg)
    def critical(self, msg): self.logger.critical(msg)

    # HTTP-specific logging methods
    def log_http_request(self, method: str, url: str, headers: Optional[Dict] = None, 
                         body: Optional[Any] = None, level: str = "INFO"):
        """Log HTTP request details."""
        log_msg = f"HTTP Request: {method} {url}"
        if headers:
            log_msg += f" | Headers: {headers}"
        if body:
            log_msg += f" | Body: {body}"
        getattr(self.logger, level.lower())(log_msg)

    def log_http_response(self, status_code: int, response_time: Optional[float] = None,
                          body: Optional[Any] = None, level: str = "INFO"):
        """Log HTTP response details."""
        log_msg = f"HTTP Response: Status {status_code}"
        if response_time:
            log_msg += f" | Time: {response_time:.3f}s"
        if body:
            log_msg += f" | Body: {body}"
        getattr(self.logger, level.lower())(log_msg)

    def log_http_error(self, error: Exception, url: str):
        """Log HTTP error details."""
        self.logger.error(f"HTTP Error for {url}: {type(error).__name__} - {str(error)}")
