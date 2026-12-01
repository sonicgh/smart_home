# Hardware

## Recommended starting hardware

You already have ESP32 boards. For each node you will typically also want:

- 5 V power supply sized for the board and relays
- Opto-isolated relay module (1, 2, 4, or 8 channel)
- DHT22 or BME280 for temperature/humidity
- PIR sensor for motion
- LDR or phototransistor for light level
- MOSFET module or logic-level driver for low-voltage PWM loads
- IR receiver/transmitter or 433 MHz RF modules if needed
- Terminal blocks, fuses, cable glands, and an enclosure
- Logic-level level shifter if a module expects 5 V signals

## ESP32 pin notes

- Use GPIOs that are safe at boot for relays. Avoid strapping pins such as
  GPIO0, GPIO2, GPIO5, GPIO12, and GPIO15 for outputs that must stay off during
  boot.
- GPIO34-39 are input-only and have no internal pull-ups.
- Do not use GPIO6-11; they are connected to the flash chip on most modules.
- Keep mains wiring physically separated from low-voltage logic.
- Add a flyback diode across DC relay coils if you drive a bare coil instead of a
  relay module.

## Relay modules

Prefer certified, opto-isolated relay boards with screw terminals and adequate
contact ratings for the load. Many inexpensive modules are active-low; set
`active_low: true` in the device config and verify behavior with a lamp before
connecting a real load.

For mains switching:

- Use a properly rated relay or contactor, not a bare transistor.
- Fuse the circuit and provide earth bonding where required.
- Use an enclosure that prevents contact with live parts.
- Use cable glands and strain relief.
- Follow local electrical code and have a qualified electrician review the
  installation.

## Sensors

- DHT22 needs a pull-up resistor on the data line (many breakout boards include
  it) and at least 2 seconds between reads.
- PIR sensors usually output a digital pulse; configure a GPIO sensor with
  `pull: down` or `pull: up` depending on the module.
- BME280 uses I2C; add a dedicated driver before using it.
- Keep sensor cables away from mains and relay switching noise.

## Power

- Power the ESP32 and relay board from a supply that can handle relay inrush.
- Add bulk capacitance near the relay board if the ESP32 resets when relays
  switch.
- Never power a relay coil directly from an ESP32 GPIO.
- Use a common ground between the ESP32 and low-voltage modules unless the relay
  board is fully opto-isolated.
