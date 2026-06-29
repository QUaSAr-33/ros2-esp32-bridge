# Contributing

## Commit Messages

Use the format: `type(scope): description`

Types: feat, fix, docs, refactor, test, chore

Examples:
- `feat(imu): add simulated IMU publisher at 50Hz`
- `docs(transport): add UDP vs serial comparison table`
- `fix(reconnect): correct backoff calculation overflow`

## Branch Strategy

- main: stable, tested
- develop: integration branch
- feature/description: individual features

## Code Style

- C++17 for firmware
- Function names: snake_case
- Class names: PascalCase
- Every function has a comment explaining purpose and any non-obvious behavior
- No magic numbers: use config.hpp

## Pull Requests

- One concern per PR
- Include a description of what changed and why
- Link to the relevant documentation file if an architecture decision was made