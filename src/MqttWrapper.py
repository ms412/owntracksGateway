__app__ = "mqtt wrapper"
__VERSION__ = "0.4"
__DATE__ = "11.02.2026"
__author__ = "Markus Schiesser"
__contact__ = "M.Schiesser@gmail.com"
__copyright__ = "Copyright (C) 2026 Markus Schiesser"
__license__ = 'GPL v3'




import paho.mqtt.client as mqtt
import time
import json
import threading
from src.AppLogger import AppLogger


class MqttWrapper(object):

    def __init__(
        self,
        broker,
        port=1883,
        client_id=None,
        username=None,
        password=None,
        keepalive=60,
        last_will_topic=None,
        last_will_message=None,
        last_will_qos=0,
        last_will_retain=False,
        auto_json=True,
        log_name="MqttWrapper"
    ):
        # ===== Logger Setup =====
        self._log = AppLogger(module_name=log_name, class_name=self.__class__.__name__)

        # ===== Core Configuration =====
        self._broker = broker
        self.port = port
        self._keepalive = keepalive
        self._callbackTopicStore = {}  # topic → callback
        self._callbackLostConnection = None
        self._autoJson = auto_json
        self._lock = threading.Lock()  # 🔒 Thread-safe operations

        # ===== MQTT Client =====
        self.client = mqtt.Client(client_id=client_id)

        if username and password:
            self.client.username_pw_set(username, password)

        # ===== Last Will =====
        if last_will_topic and last_will_message:
            self._last_will_topic = last_will_topic
            self._last_will_message = last_will_message
            self._last_will_retain = last_will_retain
            self._last_will_qos = last_will_qos

            self._set_last_will()

        # ===== Assign Callbacks =====
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message
        self.client.on_disconnect = self._on_disconnect
        
        self._log.debug('Create mqttclient Object')

    def _set_last_will(self):
        self._log.info(f"Setting Last Will on '{self._last_will_topic}'")
        if isinstance(self._last_will_message, (dict, list)) and self._autoJson:
            last_will_message = json.dumps(self._last_will_message)
        self.client.will_set(
            self._last_will_topic,
            payload=self._last_will_message,
            qos=self._last_will_qos,
            retain=self._last_will_retain,
        )

    # ===== Internal Callbacks =====
    def _on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            self._log.info(f"Connected to {self._broker}:{self.port}")
            with self._lock:
                for topic in self._callbackTopicStore.keys():
                    client.subscribe(topic)
                    self._log.info(f"Re-subscribed to {topic}")
        else:
            self._log.error(f"Connection failed with code {rc}")

    def _on_disconnect(self, client, userdata, rc):
        self._log.warning("Disconnected from broker")
        if rc != 0:
            self._log.warning("Unexpected disconnect — attempting reconnect...")
            if self._callbackLostConnection:
                try:
                    self._callbackLostConnection()
                except Exception as e:
                    self._log.exception(f"Error in connection lost callback: {e}")
            self._reconnect()

    def _on_message(self, client, userdata, msg):
        payload = msg.payload.decode(errors="ignore")
        topic = msg.topic

        # Attempt JSON decode
        if self._autoJson:
            try:
                payload = json.loads(payload)
            except json.JSONDecodeError:
                pass

        self._log.debug(f"Received message on {topic}: {payload}")
        self._log.debug(f"TEST{self._callbackTopicStore}")
        callback = None
        with self._lock:
            callback = self._callbackTopicStore.get(topic)
        if callback:
            try:
                callback(topic, payload)
            except Exception as e:
                self._log.exception(f"Error in callback for {topic}: {e}")

    # ===== Public API =====
    def connect(self):
        """Connect to broker and start loop."""
        self._log.info(f"Connecting to broker {self._broker}:{self.port} ...")
        with self._lock:
            self.client.connect(self._broker, self.port, self._keepalive)
        self.client.loop_start()

    def disconnect(self):
        """Clean disconnect."""
        self._log.info("Disconnecting...")
        with self._lock:
            self.client.loop_stop()
            self.client.disconnect()

    def subscribe(self, topic, callback):
        """Subscribe and register callback."""
        with self._lock:
            self._log.info(f"Subscribing to topic '{topic}'")
            self._callbackTopicStore[topic] = callback
            self.client.subscribe(topic)

    def publish(self, topic, message, qos=0, retain=False):
        """Publish message (auto JSON encode)."""
        if isinstance(message, (dict, list)) and self._autoJson:
            try:
                message = json.dumps(message)
            except Exception as e:
                self._log.exception(f"JSON encoding error for {topic}: {e}")

        with self._lock:
            self._log.debug(f"Publishing to {topic}: {message}")
            self.client.publish(topic, message, qos=qos, retain=retain)

    def setConnectionLostCallback(self, callback):
        """Set user callback for unexpected disconnects."""
        with self._lock:
            self._callbackLostConnection = callback

    # ===== Reconnect Logic =====
    def _reconnect(self):
        """Try to reconnect automatically with lock."""
        while True:
            try:
                with self._lock:
                    self.client.reconnect()
                    self._set_last_will()
                self._log.info("Reconnected successfully")
                break
            except Exception as e:
                self._log.warning(f"Reconnect failed: {e}")
                time.sleep(5)


# ===== Example Usage =====
if __name__ == "__main__":
    def on_status(topic, payload):
        print(f"📶 Status update: {payload}")

    def on_sensor(topic, payload):
        if isinstance(payload, dict):
            print(f"🌡️ Temp={payload['temp']}°C, Hum={payload['humidity']}%")
        else:
            print(f"🌡️ Raw: {payload}")

    def on_connection_lost():
        print("🚨 Connection lost!")

    mqtt_client = MqttClient(
        broker="test.mosquitto.org",
        last_will_topic="home/status",
        last_will_message={"status": "offline"},
        last_will_qos=1,
        last_will_retain=True,
        auto_json=True
    )

    mqtt_client.setConnectionLostCallback(on_connection_lost)
    mqtt_client.connect()

    mqtt_client.subscribe("home/status", on_status)
    mqtt_client.subscribe("home/sensor", on_sensor)
    mqtt_client.publish("home/status", {"status": "online"}, retain=True)

    try:
        while True:
            data = {"temp": 22.7, "humidity": 48}
            mqtt_client.publish("home/sensor", data)
            time.sleep(5)
    except KeyboardInterrupt:
        mqtt_client.publish("home/status", {"status": "offline"}, retain=True)
        mqtt_client.disconnect()
