# Transport Layer Decision: UDP over WiFi

## Decision

micro-ROS communication uses UDP transport over WiFi,
not serial UART.

## Rationale

**Serial UART** is simpler to configure and has deterministic latency,
but creates a physical tether between the ESP32 and the host machine.
This is acceptable for a fixed bench setup but incompatible with any
mobile robot application.

**UDP over WiFi** removes the physical tether, enabling deployment on
mobile platforms, and reflects realistic usage conditions for the
hardware.

UDP is chosen over TCP because micro-ROS is designed for UDP semantics.
RTPS (the protocol underlying DDS, which ROS2 uses) is inherently
message-based and tolerates packet loss more gracefully than a TCP
stream would. The micro-ROS agent handles reliability at the
middleware layer.

## Tradeoffs

| Property         | Serial UART        | UDP WiFi               |
|------------------|--------------------|------------------------|
| Latency          | Deterministic ~1ms | Variable 2-20ms        |
| Reliability      | Very high          | Network-dependent      |
| Mobility         | None               | Full                   |
| Debug complexity | Low                | Higher                 |
| Production use   | Limited            | Realistic              |

## Consequences

- The ESP32 must connect to WiFi before establishing a micro-ROS session.
- The reconnect_manager must handle both WiFi loss and agent disconnection
  as separate failure modes.
- The host machine and ESP32 must be on the same network, or routing must
  be configured explicitly.
- Latency is acceptable for sensor data at 50Hz but should not be assumed
  sufficient for hard real-time control loops.