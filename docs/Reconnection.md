# Reconnection Strategy

## Problem

Two independent failure modes can interrupt operation:

1. WiFi connection drops
2. micro-ROS agent becomes unreachable

These must be handled independently because they require different recovery
actions and have different detection methods.

## State Machine

WIFI_DISCONNECTED

│

│  WiFi connected

▼

WIFI_CONNECTED

│

│  micro-ROS session established

▼

MICROROS_CONNECTED

│

│  Agent ping fails or session error

▼

MICROROS_DISCONNECTED ──► Destroy session ──► Re-create session

│

│  WiFi event: disconnected

▼

WIFI_DISCONNECTED ──► Wait for reconnect event from WiFi stack

## Backoff Policy

Reconnection attempts use exponential backoff with a cap:

- First retry: 1 second
- Second retry: 2 seconds
- Third retry: 4 seconds
- Cap: 30 seconds

This prevents the ESP32 from flooding the network with reconnection
attempts when the agent is unreachable for an extended period.

## Why Not Just Reboot?

A hardware watchdog reboot on every connection failure is simpler to
implement but causes unnecessary disruption. GPIO state is lost on
reboot, and any in-progress operations are interrupted. The reconnection
manager allows the firmware to recover gracefully without losing
application state.

A hardware watchdog is still active as a last resort if the reconnection
manager itself becomes stuck.