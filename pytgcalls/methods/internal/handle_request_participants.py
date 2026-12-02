from ntgcalls import SsrcMapping

from pytgcalls.scaffold import Scaffold


class HandleRequestParticipants(Scaffold):
    async def _handle_request_participants(
        self,
        chat_id: int,
        sources: list[int] | None = None,
    ):
        participants = await self._app.get_group_call_participants(
            chat_id,
            sources,
        )

        audio_sources: dict[int, int] = {}
        for participant in participants:
            audio_sources[participant.source] = participant.user_id
            if (
                participant.presentation_info
                and participant.presentation_info.audio_source
            ):
                audio_sources[participant.presentation_info.audio_source] = (
                    participant.user_id
                )
        call_sources = self._call_sources.get(chat_id)
        if call_sources is not None:
            if call_sources.audio == audio_sources:
                return
            call_sources.audio = audio_sources

        await self._binding.update_audio_ssrc_mappings(
            chat_id,
            [
                SsrcMapping(user_id, source)
                for source, user_id in audio_sources.items()
            ],
        )
