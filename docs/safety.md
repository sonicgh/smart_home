# Safety

This project can switch mains AC voltage. Mains electricity can kill you and
start fires. Treat every mains circuit as live until it is isolated, locked out,
and verified with a tester.

## Non-negotiable rules

- Do not prototype mains wiring on a breadboard or with loose jumper wires.
- Use certified relay, contactor, or dimmer modules rated for the load and the
  local mains voltage.
- Enclose all mains terminals so they cannot be touched.
- Fuse or breaker-protect every circuit.
- Provide earth bonding and RCD/GFCI protection as required by local code.
- Use cable glands and strain relief so wires cannot be pulled loose.
- Keep mains and low-voltage wiring physically separated.
- Isolate the circuit at the breaker before working on it.
- Have a qualified electrician review or perform the mains installation.

## Loads that need extra care

- Motors, pumps, and compressors have high inrush current.
- LED drivers and electronic transformers may not behave like resistive loads.
- Inductive DC loads need flyback diodes.
- High-power heaters require correctly rated contactors and thermal protection.
- Never exceed the relay module's contact rating.

## Firmware safety

- Set `safe_default: "off"` for relays unless a device must fail on.
- Test with a low-voltage lamp or multimeter before connecting a real load.
- Keep a physical switch or breaker upstream of every mains load.
- Do not rely on the dashboard or Wi-Fi for safety-critical shutoff.
- Add watchdog and reconnect handling before leaving a node unattended.

## Network safety

- Do not expose MQTT or the dashboard directly to the internet.
- Use the secure MQTT mode with per-node credentials and ACLs.
- Use Tailscale or another VPN for remote access.
- Keep firmware, Docker images, and Python dependencies updated.
- Rotate MQTT credentials if a node is lost or reused.
