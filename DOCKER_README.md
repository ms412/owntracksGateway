# Docker Deployment Guide for OwnTracks Gateway

## Quick Start

### Using Docker Compose (Recommended)

1. **Build and start all services:**
   ```bash
   docker-compose up -d
   ```

2. **View logs:**
   ```bash
   docker-compose logs -f owntracks-gateway
   ```

3. **Stop services:**
   ```bash
   docker-compose down
   ```

### Using Docker directly

1. **Build the image:**
   ```bash
   docker build -t owntracks-gateway:latest .
   ```

2. **Run the container:**
   ```bash
   docker run -d \
     --name owntracks-gateway \
     -p 8083:8083 \
     -v $(pwd)/data:/app/data \
     -v $(pwd)/owntracksGateway.yaml:/app/owntracksGateway.yaml:ro \
     --restart unless-stopped \
     owntracks-gateway:latest
   ```

3. **View logs:**
   ```bash
   docker logs -f owntracks-gateway
   ```

4. **Stop and remove:**
   ```bash
   docker stop owntracks-gateway
   docker rm owntracks-gateway
   ```

## Configuration

### Update MQTT Broker Settings

Before running, update `owntracksGateway.yaml`:

```yaml
BROKER:
  BROKER: mosquitto  # Use 'mosquitto' if using docker-compose, or IP address
  PORT: 1883
  PUBLISH: OWNTRACKS
  SUBSCRIBE: OWNTRACKS
  LWT_TOPIC: OWNTRACKS/STATE
```

### Environment Variables

You can override settings using environment variables in docker-compose.yml:

```yaml
environment:
  - TZ=Europe/Zurich
  - MQTT_BROKER=mosquitto
  - MQTT_PORT=1883
```

## Networking

### With Docker Compose

Services communicate via the `owntracks-network`:
- OwnTracks Gateway → `http://localhost:8083`
- Mosquitto MQTT → `mqtt://localhost:1883`

### Standalone Docker

If running the gateway without docker-compose, connect to your MQTT broker:

```bash
docker run -d \
  --name owntracks-gateway \
  -p 8083:8083 \
  -v $(pwd)/data:/app/data \
  --add-host=mqtt-broker:192.168.4.60 \
  owntracks-gateway:latest
```

Then update `owntracksGateway.yaml` to use `mqtt-broker` as the hostname.

## Data Persistence

Data is stored in the `./data` directory which is mounted as a volume:

```
./data/
├── {user}/
│   └── {device}/
│       ├── location.json
│       └── card.json
```

## Health Check

The container includes a health check that monitors the HTTP API:

```bash
docker inspect --format='{{.State.Health.Status}}' owntracks-gateway
```

## Troubleshooting

### Check logs
```bash
docker-compose logs -f owntracks-gateway
```

### Execute commands inside container
```bash
docker exec -it owntracks-gateway /bin/bash
```

### Verify network connectivity
```bash
docker exec owntracks-gateway ping mosquitto
```

### Rebuild after code changes
```bash
docker-compose build --no-cache
docker-compose up -d
```

## Production Deployment

### SSL/TLS with Reverse Proxy

Use nginx or traefik as reverse proxy:

```yaml
# docker-compose.yml addition
  nginx:
    image: nginx:alpine
    ports:
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - ./ssl:/etc/nginx/ssl:ro
```

### Resource Limits

Add resource constraints:

```yaml
services:
  owntracks-gateway:
    # ... other settings ...
    deploy:
      resources:
        limits:
          cpus: '0.5'
          memory: 256M
        reservations:
          memory: 128M
```

## Mosquitto Configuration

Create `mosquitto.conf` for custom MQTT settings:

```conf
listener 1883
allow_anonymous true
persistence true
persistence_location /mosquitto/data/
log_dest file /mosquitto/log/mosquitto.log
```

Then uncomment the volume mount in docker-compose.yml.

## Updates and Maintenance

### Update to latest version
```bash
docker-compose pull
docker-compose up -d
```

### Backup data
```bash
tar -czf owntracks-backup-$(date +%Y%m%d).tar.gz data/
```

### Restore data
```bash
tar -xzf owntracks-backup-YYYYMMDD.tar.gz
```
