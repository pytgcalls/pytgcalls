class GpuDevice:
    def __init__(
        self,
        gpu_id: str,
        name: str,
        decoders: list[str],
        encoders: list[str],
        is_software: bool,
    ):
        self.id = gpu_id
        self.title = name
        self.decoders = decoders
        self.encoders = encoders
        self.is_software = is_software

    def __repr__(self):
        return self.title
