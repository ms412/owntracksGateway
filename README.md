# OwnTracks Gateway

A Python-based HTTP to MQTT gateway for OwnTracks location tracking. This service receives HTTP POST requests from OwnTracks clients and forwards the location data to an MQTT broker while persisting data locally.

## Features

- 🌐 **HTTP API** - FastAPI-based RESTful endpoint for OwnTracks clients
- 📡 **MQTT Integration** - Publish location updates to MQTT broker
- 💾 **Data Persistence** - Store location and card data in JSON files
- 📊 **Structured Logging** - Comprehensive logging with AppLogger module
- 🐳 **Docker Support** - Ready-to-deploy containerized application
- 🔄 **Auto-reconnect** - Automatic MQTT broker reconnection
- ⚙️ **Systemd Service** - Run as system service on Linux

## Requirements

- Python 3.11+
- MQTT Broker (e.g., Mosquitto)
- FastAPI
- Paho MQTT Client

## Installation

### Option 1: Local Installation

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd owntracksGw
   ```

2. **Create virtual environment:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure the application:**
   Edit `owntracksGateway.yaml`:
   ```yaml
   BROKER:
     BROKER: 192.168.4.60  # Your MQTT broker IP
     PORT: 1883
     PUBLISH: OWNTRACKS
     SUBSCRIBE: OWNTRACKS
     LWT_TOPIC: OWNTRACKS/STATE
   DATA:
     DATA_DIR: ./data
   ```

5. **Run the application:**
   ```bash
   python3 owntracksGateway.py
   ```

### Option 2: Docker Deployment

See [DOCKER_README.md](DOCKER_README.md) for complete Docker instructions.

**Quick start:**
```bash
docker-compose up -d
```

### Option 3: Systemd Service

See [INSTALL_SERVICE.md](INSTALL_SERVICE.md) for systemd service installation.

**Quick install:**
```bash
sudo cp owntracks-gateway.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable owntracks-gateway.service
sudo systemctl start owntracks-gateway.service
```

## Configuration

### Application Configuration (`owntracksGateway.yaml`)

```yaml
BROKER:
  BROKER: 192.168.4.60      # MQTT broker hostname or IP
  PORT: 1883                # MQTT broker port
  PUBLISH: OWNTRACKS        # Topic prefix for publishing
  SUBSCRIBE: OWNTRACKS      # Topic prefix for subscribing
  LWT_TOPIC: OWNTRACKS/STATE # Last Will and Testament topic

DATA:
  DATA_DIR: ./data          # Directory for data persistence
```

### Logging Configuration (`logging_config.yaml`)

```yaml
destination: console        # Options: console, file, syslog, loki

log_levels:
  default: INFO
  owntrackGateway: DEBUG
  mqttclient: DEBUG
  DataManager: DEBUG
  DataStore: DEBUG
  httpd: DEBUG

log_file: "application.log" # Used when destination is 'file'
```

## Usage

### OwnTracks Client Configuration

Configure your OwnTracks app to send location data to:

**HTTP Endpoint:**
```
URL: http://your-server-ip:8083/pub
```

**Headers:**
- `x-limit-u`: username
- `x-limit-d`: device name

### API Documentation

Once running, access the interactive API documentation:
- Swagger UI: `http://localhost:8083/docs`
- ReDoc: `http://localhost:8083/redoc`

### API Endpoints

#### POST /pub
Receive location data from OwnTracks clients.

**Headers:**
- `x-limit-u` (required): User identifier
- `x-limit-d` (required): Device identifier

**Request Body:**
```json
{
  "_type": "location",
  "lat": 45.014261,
  "lon": 7.554638,
  "tst": 1742672232,
  "acc": 5,
  "alt": 573,
  "vel": 0,
  "tid": "03"
}
```

**Response:**
```json
{
  "status": "success",
  "data": [...]
}
```

## Data Storage

Location and card data are stored in the following structure:

```
data/
├── {username}/
│   └── {device}/
│       ├── location.json  # Latest location data
│       └── card.json      # Device card data
```

### Example Location Data

```json
{
  "_type": "location",
  "lat": 45.014261,
  "lon": 7.554638,
  "tst": 1742672232,
  "acc": 5,
  "alt": 573,
  "vel": 0,
  "tid": "03",
  "batt": 85,
  "conn": "w"
}
```

## Architecture

```
┌─────────────────┐
│ OwnTracks App   │
└────────┬────────┘
         │ HTTP POST
         ▼
┌─────────────────┐
│  FastAPI HTTP   │
│    Gateway      │
└────────┬────────┘
         │
    ┌────┴────┐
    ▼         ▼
┌────────┐ ┌────────┐
│  MQTT  │ │  Data  │
│ Broker │ │ Store  │
└────────┘ └────────┘
```

## Logging

The application uses a structured logging system with AppLogger:

- **Console Output**: Real-time log messages
- **File Output**: Configurable log file
- **Syslog**: System log integration
- **Loki**: Grafana Loki support (optional)

View logs:
```bash
# Systemd service
sudo journalctl -u owntracks-gateway.service -f

# Docker
docker-compose logs -f owntracks-gateway

# Local
# Logs are written to console by default
```

## Monitoring

### Health Check

The application includes HTTP health monitoring:

```bash
curl http://localhost:8083/docs
```

### MQTT Status

Monitor the MQTT connection status via the Last Will and Testament (LWT) topic:

```bash
mosquitto_sub -h localhost -t OWNTRACKS/STATE
```

Expected output:
- `ONLINE` - Service is running
- `OFFLINE` - Service is stopped or disconnected

## Development

### Project Structure

```
owntracksGw/
├── owntracksGateway.py         # Main application
├── owntracksGateway.yaml       # Configuration
├── logging_config.yaml         # Logging configuration
├── requirements.txt            # Python dependencies
├── src/
│   ├── AppLogger.py           # Logging module
│   ├── DataManager.py         # Data persistence
│   ├── DataStore.py           # Legacy data store
│   ├── httpd.py               # FastAPI HTTP server
│   ├── mqttclient2.py         # MQTT client wrapper
│   └── __pycache__/
├── data/                      # Data storage (gitignored)
├── Dockerfile                 # Docker image
├── docker-compose.yml         # Docker orchestration
├── owntracks-gateway.service  # Systemd service
└── README.md                  # This file
```

### Running Tests

Run the DataStore test:
```bash
cd src
python3 DataStore.py
```

### Code Style

The project follows Python best practices:
- Type hints where applicable
- Comprehensive docstrings
- Structured logging
- Error handling

## Troubleshooting

### Service Won't Start

1. Check configuration:
   ```bash
   cat owntracksGateway.yaml
   ```

2. Verify MQTT broker is accessible:
   ```bash
   nc -zv 192.168.4.60 1883
   ```

3. Check logs:
   ```bash
   sudo journalctl -u owntracks-gateway.service -n 100
   ```

### Connection Issues

1. Verify port 8083 is not in use:
   ```bash
   sudo netstat -tlnp | grep 8083
   ```

2. Check firewall rules:
   ```bash
   sudo ufw status
   ```

3. Test API endpoint:
   ```bash
   curl -X POST http://localhost:8083/pub \
     -H "x-limit-u: testuser" \
     -H "x-limit-d: testdevice" \
     -H "Content-Type: application/json" \
     -d '{"_type":"location","lat":45.0,"lon":7.5,"tst":1234567890}'
   ```

### MQTT Not Publishing

1. Check MQTT broker logs:
   ```bash
   sudo journalctl -u mosquitto.service -f
   ```

2. Subscribe to topic:
   ```bash
   mosquitto_sub -h 192.168.4.60 -t "OWNTRACKS/#" -v
   ```

3. Verify credentials in configuration

## Security Considerations

- **MQTT Authentication**: Enable username/password authentication on MQTT broker
- **Firewall**: Restrict access to port 8083 to trusted networks
- **HTTPS**: Use reverse proxy (nginx/traefik) for SSL/TLS
- **User Permissions**: Run as non-root user (configured in systemd and Docker)

## Performance

- **Lightweight**: ~50MB memory footprint
- **Fast**: Async FastAPI for concurrent requests
- **Scalable**: Can handle multiple devices and users
- **Persistent**: Data survives restarts

## License

GPL v3 - See LICENSE file for details

## Author

Markus Schiesser
- Email: M.Schiesser@gmail.com

## Version History

- **0.01** (2025-03-24) - Initial release
  - HTTP to MQTT gateway
  - Data persistence
  - AppLogger integration
  - Docker support
  - Systemd service

## Contributing

Contributions are welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## Support

For issues and questions:
- Check the [Troubleshooting](#troubleshooting) section
- Review logs for error messages
- Open an issue on GitHub

## Related Projects

- [OwnTracks](https://owntracks.org/) - Location tracking app
- [Mosquitto](https://mosquitto.org/) - MQTT broker
- [FastAPI](https://fastapi.tiangolo.com/) - Web framework

## Acknowledgments

- OwnTracks team for the excellent tracking app
- FastAPI team for the modern web framework
- Eclipse Mosquitto for the MQTT broker
