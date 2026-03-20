from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import AsyncIterator

from yandex_music import Client

from bot.services.vk_music import Track, Playlist, fetch_vk_tracks, fetch_vk_playlists
from bot.services.yandex_music_service import (
    search_track,
    like_track,
    create_playlist_with_tracks,
)


@dataclass
class TransferProgress:
    total: int = 0
    processed: int = 0
    found: int = 0
    not_found: int = 0
    current_track: str = ""
    stage: str = ""  # "tracks" or playlist name
    not_found_list: list[str] = field(default_factory=list)


async def transfer_all(
    vk_token: str,
    vk_user_id: int,
    yandex_client: Client,
    progress: TransferProgress,
) -> AsyncIterator[TransferProgress]:
    """Transfer all tracks and playlists from VK to Yandex Music.

    Yields progress updates so the bot can report to the user.
    """
    # --- Stage 1: all tracks → liked ---
    progress.stage = "tracks"
    tracks = await fetch_vk_tracks(vk_token, vk_user_id)
    progress.total = len(tracks)
    yield progress

    for track in tracks:
        progress.current_track = f"{track.artist} — {track.title}"
        found = await search_track(yandex_client, track.artist, track.title)
        if found:
            await like_track(yandex_client, f"{found.track_id}:{found.album_id}")
            progress.found += 1
        else:
            progress.not_found += 1
            progress.not_found_list.append(f"{track.artist} — {track.title}")
        progress.processed += 1
        # Yield every 5 tracks to avoid flooding
        if progress.processed % 5 == 0 or progress.processed == progress.total:
            yield progress
        # Small delay to respect rate limits
        await asyncio.sleep(0.3)

    # --- Stage 2: playlists ---
    playlists = await fetch_vk_playlists(vk_token, vk_user_id)

    for playlist in playlists:
        progress.stage = f"playlist:{playlist.title}"
        progress.processed = 0
        progress.total = len(playlist.tracks)
        progress.found = 0
        progress.not_found = 0
        yield progress

        resolved: list[tuple[str, str]] = []
        for track in playlist.tracks:
            progress.current_track = f"{track.artist} — {track.title}"
            found = await search_track(yandex_client, track.artist, track.title)
            if found:
                resolved.append((found.track_id, found.album_id))
                progress.found += 1
            else:
                progress.not_found += 1
                progress.not_found_list.append(
                    f"[{playlist.title}] {track.artist} — {track.title}"
                )
            progress.processed += 1
            if progress.processed % 5 == 0 or progress.processed == progress.total:
                yield progress
            await asyncio.sleep(0.3)

        if resolved:
            await create_playlist_with_tracks(
                yandex_client, playlist.title, resolved
            )
        yield progress
