"""Device identification, automatic driver selection, and ESP32 pin validation helpers."""

import yaml

# ESP32-WROOM-32 / ESP32-S3 restricted flash & strapping pins
FLASH_SPI_PINS = {6, 7, 8, 9, 10, 11}
STRAPPING_PINS = {0, 12, 15}
INPUT_ONLY_PINS = {34, 35, 36, 39}


def load_profiles(yaml_path: str) -> dict:
    with open(yaml_path, 'r') as f:
        data = yaml.safe_load(f) or {}
    return data.get('profiles', {})


def identify_and_select_profile(device: dict, profiles: dict) -> tuple[str, dict]:
    """Scores discovered device signature + peripherals to choose best driver profile."""
    board = str(device.get('board', '')).lower()
    peripherals = set(device.get('peripherals', []))
    vid_pid = str(device.get('usb_vid_pid', '')).lower()

    best_name = 'esp32_generic_io'
    best_score = -1
    for name, prof in profiles.items():
        match = prof.get('match', {})
        req = set(match.get('required_peripherals', []))
        if not req.issubset(peripherals):
            continue
        score = len(req) * 10
        if any(k in board for k in match.get('board_keywords', [])):
            score += 3
        if vid_pid and vid_pid in [v.lower() for v in match.get('usb_vid_pids', [])]:
            score += 2
        if score > best_score:
            best_score = score
            best_name = name

    selected = profiles.get(best_name, {})
    return best_name, selected


def validate_and_resolve_pins(default_pins: dict, overrides: dict, peripherals: list[str]) -> tuple[dict, list[str]]:
    """Applies pin overrides and flags flash conflicts or input-only output misuse."""
    pins = dict(default_pins)
    for key, val in (overrides or {}).items():
        if key in pins or isinstance(val, int):
            pins[key] = int(val)

    warnings = []
    seen = {}
    for role, gpio in pins.items():
        if not isinstance(gpio, int) or gpio < 0 or gpio > 48:
            warnings.append(f'Invalid GPIO {gpio} for {role}')
            continue
        if gpio in FLASH_SPI_PINS:
            warnings.append(f'GPIO {gpio} ({role}) is reserved for integrated SPI flash!')
        if gpio in STRAPPING_PINS:
            warnings.append(f'GPIO {gpio} ({role}) is a boot strapping pin')
        if gpio in INPUT_ONLY_PINS and any(k in role for k in ('pwm', 'dir', 'led', 'servo', 'trig')):
            warnings.append(f'GPIO {gpio} ({role}) is input-only on classic ESP32!')
        if gpio in seen:
            warnings.append(f'Pin conflict: GPIO {gpio} assigned to both {seen[gpio]} and {role}')
        seen[gpio] = role

    if 'adc' in peripherals and any(p in pins for p in ('adc_battery', 'adc_0')):
        pass
    return pins, warnings
