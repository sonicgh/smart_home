# Adding devices and node types

## Add a device to an existing node

Edit `config/nodes/<node>.yaml` and add an entry:

```yaml
devices:
  - id: desk_lamp
    type: switch
    name: Desk Lamp
    pin: 32
    active_low: false
    safe_default: "off"
```

Rules:

- `id` must be unique within the node and match `[a-z0-9_-]+`.
- `pin` must be unique within the node.
- Switches and PWM outputs require `pin`.
- Sensors require `driver`.
- Use `safe_default: "on"` only for devices that must be on after a reboot.

Restart the hub, then redeploy the node config. The dashboard card is generated
automatically from the device type.

## Supported device types

| Type | Actions | Notes |
| --- | --- | --- |
| `switch` | `turn_on`, `turn_off`, `toggle`, `set` | Relay or MOSFET output |
| `sensor` | read-only | `driver: dht22`, `dht11`, or `gpio` |
| `pwm` | `turn_on`, `turn_off`, `toggle`, `set` | Dimming, LED strips, motor speed |
| `ir` | `set` | Command names map to codes in `commands` |
| `rf` | `set` | Command names map to codes in `commands` |

## Add a new sensor driver

1. Create `firmware/drivers/sensor_<name>.py`.
2. Subclass `drivers.base.Device`.
3. Implement `tick()` so it returns `{"value": ...}` only when the value changes,
   and `state()` so it returns the current value.
4. Register the driver in `SENSOR_DRIVERS` in `firmware/main.py`.
5. Add the driver name to the device YAML.
6. Optionally add a dashboard renderer if the device needs special controls.

Example skeleton:

```python
from drivers.base import Device

class SensorExample(Device):
    def __init__(self, config):
        super().__init__(config)
        self._value = None

    def tick(self):
        value = read_hardware()
        if value == self._value:
            return None
        self._value = value
        return {"value": value}

    def state(self):
        return {"value": self._value}
```

## Add a new controllable device type

1. Add the type to `DeviceType` in `hub/app/models.py`.
2. Add validation rules in `DeviceConfig.validate_device`.
3. Implement the driver in `firmware/drivers/`.
4. Add the type to `build_device` in `firmware/main.py`.
5. Add a card branch in `hub/app/templates/partials/device_card.html`.
6. Add the MQTT command handling if the device needs custom actions.

## Automation rules

Add rules to `config/automations.yaml`:

```yaml
- id: hot-room-fan
  name: Turn on the fan when the room is hot
  when:
    node: living-room
    device: temperature
    above: 26
  then:
    - action: turn_on
      node: living-room
      device: fan
  cooldown: 120
```

Supported conditions are `equals`, `above`, `below`, and `is_true`. Rules are
evaluated when state arrives, and `cooldown` prevents rapid repeated commands.
