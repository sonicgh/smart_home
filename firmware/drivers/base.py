class Device:
    def __init__(self, config):
        self.config = config
        self.id = config["id"]
        self.name = config.get("name", self.id)

    def read(self):
        return None

    def tick(self):
        return None

    def apply(self, action, value=None):
        raise NotImplementedError

    def state(self):
        return None
