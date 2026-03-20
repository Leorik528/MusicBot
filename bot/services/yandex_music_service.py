from __future__ import annotations

import asyncio
from dataclasses import dataclass

from yandex_music import Client


@dataclass
class FoundTrack:
    track_id: str
    album_id: str
    artist: str
    title: str


def _init_client(token: str) -> Client:
    return Client(token).init()


async def init_yandex_client(token: str) -> Client:
    """Validate the token and return an initialized client."""
    return await asyncio.to_thread(_init_client, token)


def _search_track(client: Client, artist: str, title: str) -> FoundTrack | None:
    """Search Yandex Music for a track by artist and title."""
    query = f"{artist} - {title}"
    results = client.search(query, type_="track")
    if results.tracks is None or not results.tracks.results:
        # Try a simpler query
        results = client.search(f"{artist} {title}", type_="track")
        if results.tracks is None or not results.tracks.results:
            return None

    track = results.tracks.results[0]
    artist_name = track.artists[0].name if track.artists else artist
    album_id = str(track.albums[0].id) if track.albums else ""
    return FoundTrack(
        track_id=str(track.id),
        album_id=album_id,
        artist=artist_name,
        title=track.title,
    )


async def search_track(client: Client, artist: str, title: str) -> FoundTrack | None:
    return await asyncio.to_thread(_search_track, client, artist, title)


def _like_track(client: Client, track_id: str) -> bool:
    try:
        client.users_likes_tracks_add(track_id)
        return True
    except Exception:
        return False


async def like_track(client: Client, track_id: str) -> bool:
    """Add a track to the user's 'liked' collection."""
    return await asyncio.to_thread(_like_track, client, track_id)


def _create_playlist(client: Client, title: str) -> int:
    """Create a playlist and return its ``kind`` id."""
    playlist = client.users_playlists_create(title)
    return playlist.kind


def _add_tracks_to_playlist(
    client: Client, kind: int, track_album_pairs: list[tuple[str, str]]
) -> None:
    uid = client.me.account.uid
    playlist = client.users_playlists(kind, uid)
    if isinstance(playlist, list):
        playlist = playlist[0]
    revision = playlist.revision
    track_ids = [
        {"id": tid, "album_id": aid} for tid, aid in track_album_pairs
    ]
    client.users_playlists_insert_track(
        kind, track_ids[0]["id"], track_ids[0]["album_id"], revision=revision
    )
    # Add remaining one-by-one to keep revision in sync
    for pair in track_ids[1:]:
        playlist = client.users_playlists(kind, uid)
        if isinstance(playlist, list):
            playlist = playlist[0]
        revision = playlist.revision
        client.users_playlists_insert_track(
            kind, pair["id"], pair["album_id"], revision=revision
        )


async def create_playlist_with_tracks(
    client: Client, title: str, track_album_pairs: list[tuple[str, str]]
) -> int:
    """Create a Yandex Music playlist and fill it with tracks.

    Returns the playlist ``kind`` id.
    """
    kind = await asyncio.to_thread(_create_playlist, client, title)
    if track_album_pairs:
        await asyncio.to_thread(
            _add_tracks_to_playlist, client, kind, track_album_pairs
        )
    return kind
