# micro-ROS Agent (Docker)

This directory contains the Docker Compose configuration for the micro-ROS
agent, which bridges the ESP32 micro-ROS client to the ROS2 graph on the host.

## Usage

Start the agent:

```bash
docker compose up -d
```

View logs:

```bash
docker compose logs -f
```

Stop the agent:

```bash
docker compose down
```

## Configuration

The agent listens on UDP port 8888 on all interfaces (0.0.0.0).
network_mode: host is required so the agent can communicate with both
the ESP32 on the local network and the ROS2 graph on the host.

## Port

Default: 8888 UDP. If this conflicts with another service, change the
--port argument and update AGENT_PORT in firmware/main/config.hpp.