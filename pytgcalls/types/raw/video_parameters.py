from ...statictypes import statictypes
from ..py_object import PyObject
from ..stream.hdr_mapping import HdrMapping
from ..stream.video_quality import VideoQuality


class VideoParameters(PyObject):
    @statictypes
    def __init__(
        self,
        width: int = 640,
        height: int = 360,
        frame_rate: int = 20,
        adjust_by_height: bool = True,
        decoder: str | None = None,
        encoder: str | None = None,
        hdr: HdrMapping | None = None,
        adaptive_frame_rate: bool | None = None,
    ):
        max_w, max_h, max_fps = max(
            VideoQuality,
            key=lambda x: x.value[0],
        ).value
        self.width: int = min(width, max_w)
        self.height: int = min(height, max_h)
        self.frame_rate: int = min(frame_rate, max_fps)
        self.adjust_by_height: bool = adjust_by_height
        self.decoder: str | None = decoder
        self.encoder: str | None = encoder
        self.hdr: HdrMapping | None = hdr
        self.adaptive_frame_rate: bool | None = adaptive_frame_rate
