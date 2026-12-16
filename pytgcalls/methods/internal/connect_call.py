import asyncio
import logging

from ntgcalls import ConnectionMode
from ntgcalls import ConnectionNotFound
from ntgcalls import MediaDescription
from ntgcalls import StreamMode
from ntgcalls import TelegramServerError

from ...exceptions import ConferenceChainNotReady
from ...exceptions import TimedOutAnswer
from ...scaffold import Scaffold
from ...types import CallConfig
from ...types import CallData
from ...types import GroupCallConfig
from ...types import PendingConnection
from ...types import RawCallUpdate
from ...types.calls import CallSources

py_logger = logging.getLogger('pytgcalls')


class ConnectCall(Scaffold):
    async def _connect_call(
        self,
        chat_id: int,
        media_description: MediaDescription | None,
        config: CallConfig | GroupCallConfig,
        payload: str | None,
        last_block: bytes | None = None,
    ):
        for retries in range(4):
            try:
                self._wait_connect[chat_id] = self.loop.create_future()
                if isinstance(config, GroupCallConfig) and media_description:
                    if not payload:
                        payload = await self._binding.create_call(
                            chat_id,
                        )
                    await self._binding.set_stream_sources(
                        chat_id,
                        StreamMode.CAPTURE,
                        media_description,
                    )
                    result_params = await self._app.join_group_call(
                        chat_id,
                        payload,
                        media_description.camera is None,
                        self._cache_user_peer.get(chat_id),
                        config.invite_hash,
                    )
                    self._invite_hashes[chat_id] = config.invite_hash
                    await self._binding.connect(
                        chat_id,
                        result_params,
                        False,
                    )
                    connection_mode = await self._binding.get_connection_mode(
                        chat_id,
                    )
                    if connection_mode == ConnectionMode.STREAM and payload:
                        self._pending_connections[chat_id] = PendingConnection(
                            media_description,
                            config,
                            payload,
                            False,
                        )
                elif isinstance(config, CallConfig) and config.conference:
                    is_invite = isinstance(
                        config.conference, int
                    ) and not isinstance(config.conference, bool)
                    if is_invite and not last_block:
                        raise ConferenceChainNotReady(config.conference)
                    if not last_block or is_invite:
                        await self._binding.create_p2p_call(
                            chat_id,
                        )
                    conference_params = await self._binding.init_conference(
                        chat_id,
                        self._my_id,
                        last_block,
                    )
                    if media_description:
                        await self._binding.set_stream_sources(
                            chat_id,
                            StreamMode.CAPTURE,
                            media_description,
                        )
                    self._cache_user_peer.put(
                        chat_id,
                        self._cache_local_peer,
                    )
                    state = await self._binding.get_state(chat_id)
                    public_key = int.from_bytes(
                        conference_params.public_key,
                        'little',
                        signed=True,
                    )
                    if not last_block:
                        result_params = await self._app.create_conference_call(
                            chat_id,
                            conference_params.payload,
                            state.video_stopped,
                            conference_params.block,
                            public_key,
                        )
                    else:
                        result_params = await self._app.join_group_call(
                            chat_id,
                            conference_params.payload,
                            state.video_stopped,
                            self._cache_user_peer.get(chat_id),
                            None,
                            conference_params.block,
                            public_key,
                            config.conference if is_invite else None,
                        )
                    await self._binding.connect(
                        chat_id,
                        result_params,
                        False,
                    )
                elif isinstance(config, CallConfig) and media_description:
                    data = self._p2p_configs.setdefault(
                        chat_id,
                        CallData(await self._app.get_dhc(), self.loop),
                    )
                    await self._binding.create_p2p_call(
                        chat_id,
                    )
                    await self._binding.set_stream_sources(
                        chat_id,
                        StreamMode.CAPTURE,
                        media_description,
                    )
                    data.g_a_or_b = await self._binding.init_exchange(
                        chat_id,
                        data.dh_config,
                        data.g_a_or_b,
                    )
                    if not data.outgoing:
                        await self._app.accept_call(
                            chat_id,
                            data.g_a_or_b,
                            self._binding.get_protocol(),
                        )
                    else:
                        await self._app.request_call(
                            chat_id,
                            data.g_a_or_b,
                            self._binding.get_protocol(),
                            media_description.camera is not None
                            or media_description.screen is not None,
                        )

                    try:
                        result: RawCallUpdate = await asyncio.wait_for(
                            data.wait_data,
                            timeout=config.timeout,
                        )
                        auth_params = await self._binding.exchange_keys(
                            chat_id,
                            result.g_a_or_b,
                            result.fingerprint,
                        )
                        if result.status & RawCallUpdate.Type.ACCEPTED:
                            result.protocol = await self._app.confirm_call(
                                chat_id,
                                auth_params.g_a_or_b,
                                auth_params.key_fingerprint,
                                self._binding.get_protocol(),
                            )
                        await self._binding.connect_p2p(
                            chat_id,
                            result.protocol.rtc_servers,
                            result.protocol.library_versions,
                            result.protocol.p2p_allowed,
                            result.protocol.custom_parameters,
                        )
                    except asyncio.TimeoutError:
                        try:
                            await self._binding.stop(chat_id)
                        except ConnectionNotFound:
                            pass
                        await self._app.discard_call(chat_id, True)
                        raise TimedOutAnswer()
                    finally:
                        self._p2p_configs.pop(chat_id, None)
                await self._wait_connect[chat_id]
                if (
                    isinstance(
                        config,
                        GroupCallConfig,
                    )
                    and media_description
                    or isinstance(
                        config,
                        CallConfig,
                    )
                    and config.conference
                ):
                    self._app.set_in_call(chat_id, True)
                    await self._join_presentation(
                        chat_id,
                        not (
                            await self._binding.get_state(chat_id)
                        ).presentation_stopped,
                    )
                    self._call_sources[chat_id] = CallSources()
                    await self._update_sources(chat_id)
                break
            except Exception as e:
                if (
                    isinstance(e, TelegramServerError)
                    and retries < 3
                    and chat_id < 0
                ):
                    self._log_retries(retries)
                    payload = None
                    continue
                self._app.set_in_call(chat_id, False)
                try:
                    await self._binding.stop(chat_id)
                except ConnectionNotFound:
                    pass
                if isinstance(config, GroupCallConfig):
                    try:
                        await self._app.leave_group_call(chat_id)
                    except Exception as leave_error:
                        py_logger.debug(
                            f'Leave of {chat_id} failed: {leave_error}',
                        )
                raise
            finally:
                future = self._wait_connect.pop(chat_id, None)
                if future is not None:
                    if future.done():
                        if not future.cancelled():
                            future.exception()
                    else:
                        future.cancel()
                self._pending_connections.pop(chat_id, None)
