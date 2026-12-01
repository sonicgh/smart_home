import network
import time


def connect(config, timeout=20):
    wifi = config.get("wifi", {})
    ssid = wifi.get("ssid")
    if not ssid:
        raise ValueError("wifi.ssid is required")

    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)

    if not wlan.isconnected():
        wlan.connect(ssid, wifi.get("password", ""))
        deadline = time.time() + timeout
        while not wlan.isconnected() and time.time() < deadline:
            time.sleep(0.5)

    if not wlan.isconnected():
        raise OSError("could not connect to Wi-Fi")

    static = wifi.get("static")
    if static:
        wlan.ifconfig(
            (
                static["ip"],
                static["netmask"],
                static["gateway"],
                static.get("dns", static["gateway"]),
            )
        )

    return wlan
