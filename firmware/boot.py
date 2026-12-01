import gc

try:
    from core.config import load_config
    from core.wifi import connect
except ImportError as exc:
    print("boot: firmware modules missing:", exc)
else:
    gc.collect()
    try:
        config = load_config()
        wlan = connect(config)
        print("boot: Wi-Fi connected:", wlan.ifconfig()[0])
    except Exception as exc:
        print("boot: Wi-Fi setup failed:", exc)
