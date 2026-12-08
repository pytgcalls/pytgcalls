from pathlib import Path

from ntgcalls import AudioDescription
from ntgcalls import MediaDescription
from ntgcalls import VideoDescription

from ...media_devices.input_device import InputDevice
from ...media_devices.speaker_device import SpeakerDevice
from ...types import RecordStream
from ...types.raw import AudioStream
from ...types.raw import Stream
from ...types.raw import VideoStream
from ...types.stream.media_stream import MediaStream


class StreamParams:
    @staticmethod
    async def get_stream_params(
        stream: str | Path | InputDevice | Stream | None,
    ) -> MediaDescription:
        if stream is not None:
            if isinstance(stream, (str, Path, InputDevice)):
                stream = MediaStream(stream)
            if isinstance(stream, MediaStream):
                await stream.check_stream()
            elif isinstance(stream, RecordStream):
                raise ValueError(
                    'Stream should be an instance of '
                    'MediaStream or a raw Stream',
                )

        return StreamParams._parse_stream_description(stream)  # type: ignore

    @staticmethod
    def _parse_media_description(
        media: AudioStream | VideoStream | None,
    ) -> AudioDescription | VideoDescription | None:
        if media is not None:
            if isinstance(media, AudioStream):
                return AudioDescription(
                    media_source=media.media_source,
                    input=media.path,
                    sample_rate=media.parameters.sample_rate,
                    channel_count=media.parameters.channels,
                    keep_open=False,
                    bitrate=media.parameters.bitrate,
                    format=media.format,
                )
            elif isinstance(media, VideoStream):
                return VideoDescription(
                    media_source=media.media_source,
                    input=media.path,
                    width=media.parameters.width,
                    height=media.parameters.height,
                    fps=media.parameters.frame_rate,
                    keep_open=False,
                    format=media.format,
                    decoder=media.parameters.decoder,
                    encoder=media.parameters.encoder,
                    hdr=None
                    if media.parameters.hdr is None
                    else media.parameters.hdr.value,
                    adaptive_fps=media.parameters.adaptive_frame_rate,
                )
        return None

    @staticmethod
    def _parse_stream_description(
        stream: Stream | None,
    ) -> MediaDescription:
        return MediaDescription(
            microphone=StreamParams._parse_media_description(
                None if stream is None else stream.microphone,
            ),
            speaker=StreamParams._parse_media_description(
                None if stream is None else stream.speaker,
            ),
            camera=StreamParams._parse_media_description(
                None if stream is None else stream.camera,
            ),
            screen=StreamParams._parse_media_description(
                None if stream is None else stream.screen,
            ),
        )

    @staticmethod
    async def get_record_params(
        stream: str | Path | Stream | SpeakerDevice | None,
    ) -> MediaDescription:
        if stream is not None:
            if isinstance(stream, (str, Path, SpeakerDevice)):
                stream = RecordStream(stream)
            if isinstance(stream, RecordStream):
                await stream.check_stream()
            elif isinstance(stream, MediaStream):
                raise ValueError(
                    'Stream should be an instance of '
                    'RecordStream or a raw Stream',
                )
        return StreamParams._parse_stream_description(stream)  # type: ignore
