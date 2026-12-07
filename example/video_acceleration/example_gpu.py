from pyrogram import Client
from pyrogram import filters
from pyrogram.types import Message

from pytgcalls import MediaDevices
from pytgcalls import PyTgCalls
from pytgcalls.types import HdrMapping
from pytgcalls.types import MediaStream
from pytgcalls.types.raw import VideoParameters

app = Client(
    'py-tgcalls',
    api_id=123456789,
    api_hash='abcdef12345',
)
call_py = PyTgCalls(app)
test_stream = 'video.mkv'


@app.on_message(filters.regex('!gpus'))
async def gpus_handler(_: Client, message: Message):
    await message.reply(
        '\n'.join(
            f'{gpu.id}: {gpu.title}\n'
            f'  decoders: {", ".join(gpu.decoders)}\n'
            f'  encoders: {", ".join(gpu.encoders)}'
            for gpu in await MediaDevices.gpu_devices()
        ),
    )


@app.on_message(filters.regex(r'!gpu (\S+)'))
async def gpu_handler(_: Client, message: Message):
    gpu_id = message.matches[0].group(1)
    await call_py.play(
        message.chat.id,
        MediaStream(
            test_stream,
            video_parameters=VideoParameters(
                width=1920,
                height=1080,
                frame_rate=30,
                decoder=gpu_id,
                encoder=gpu_id,
            ),
        ),
    )


@app.on_message(filters.regex('!software'))
async def software_handler(_: Client, message: Message):
    await call_py.play(
        message.chat.id,
        MediaStream(
            test_stream,
            video_parameters=VideoParameters(
                width=1280,
                height=720,
                frame_rate=30,
                decoder='software',
                encoder='software',
            ),
        ),
    )


@app.on_message(filters.regex('!hdr_cpu'))
async def hdr_cpu_handler(_: Client, message: Message):
    await call_py.play(
        message.chat.id,
        MediaStream(
            test_stream,
            video_parameters=VideoParameters(
                width=3840,
                height=2160,
                frame_rate=30,
                hdr=HdrMapping.CPU,
            ),
        ),
    )


call_py.run()
