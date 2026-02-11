# Installing OwnTracks Gateway as a System Service

## Installation Steps

1. **Copy the service file to systemd directory:**
   ```bash
   sudo cp owntracks-gateway.service /etc/systemd/system/
   ```

2. **Reload systemd daemon:**
   ```bash
   sudo systemctl daemon-reload
   ```

3. **Enable the service to start on boot:**
   ```bash
   sudo systemctl enable owntracks-gateway.service
   ```

4. **Start the service:**
   ```bash
   sudo systemctl start owntracks-gateway.service
   ```

## Service Management Commands

- **Check service status:**
  ```bash
  sudo systemctl status owntracks-gateway.service
  ```

- **View logs:**
  ```bash
  sudo journalctl -u owntracks-gateway.service -f
  ```

- **View recent logs:**
  ```bash
  sudo journalctl -u owntracks-gateway.service -n 50
  ```

- **Stop the service:**
  ```bash
  sudo systemctl stop owntracks-gateway.service
  ```

- **Restart the service:**
  ```bash
  sudo systemctl restart owntracks-gateway.service
  ```

- **Disable the service:**
  ```bash
  sudo systemctl disable owntracks-gateway.service
  ```

## Troubleshooting

If the service fails to start:

1. Check the logs:
   ```bash
   sudo journalctl -u owntracks-gateway.service -n 100
   ```

2. Verify Python dependencies are installed:
   ```bash
   pip3 install -r requirements.txt
   ```

3. Test the application manually:
   ```bash
   cd /home/tgdscm41/owntracksGw
   python3 owntracksGateway.py
   ```

4. Check file permissions:
   ```bash
   ls -la /home/tgdscm41/owntracksGw/
   ```

## Service Configuration

The service is configured to:
- Start automatically after network is available
- Restart automatically on failure (10 second delay)
- Run as user `tgdscm41`
- Log to system journal
- Start after mosquitto.service (MQTT broker) if present
