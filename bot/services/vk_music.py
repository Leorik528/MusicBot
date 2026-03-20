from __future__ import annotations

import asyncio
from dataclasses import dataclass

import vk_api
from vk_api.audio import VkAudio


@dataclass
class Track:
    artist: str
    title: str


@dataclass
class Playlist:
    title: str
    tracks: list[Track]


def _vk_login(login: str, password: str) -> str:
    """Authenticate to VK and return the access token.

    Uses the Kate Mobile app credentials embedded in vk_api for audio access.
    Raises ``vk_api.AuthError`` on invalid credentials or 2FA requirement.
    """
    session = vk_api.VkApi(login, password, app_id=2685278)  # Kate Mobile app_id
    session.auth(token_only=True)
    return session.token["access_token"]


async def vk_authenticate(login: str, password: str) -> str:
    """Run blocking VK auth in a thread and return the token."""
    return await asyncio.to_thread(_vk_login, login, password)


def _build_session(token: str) -> VkAudio:
    session = vk_api.VkApi(token=token)
    return VkAudio(session)


def _fetch_all_tracks(vkaudio: VkAudio, owner_id: int) -> list[Track]:
    tracks: list[Track] = []
    for item in vkaudio.get_iter(owner_id):
        artist = (item.get("artist") or "").strip()
        title = (item.get("title") or "").strip()
        if artist and title:
            tracks.append(Track(artist=artist, title=title))
    return tracks


def _fetch_playlists(vkaudio: VkAudio, owner_id: int) -> list[Playlist]:
    playlists: list[Playlist] = []
    for album in vkaudio.get_albums_iter(owner_id):
        album_id = album.get("id")
        album_title = album.get("title", "Без названия")
        album_tracks: list[Track] = []
        for item in vkaudio.get_iter(owner_id, album_id=album_id):
            artist = (item.get("artist") or "").strip()
            title = (item.get("title") or "").strip()
            if artist and title:
                album_tracks.append(Track(artist=artist, title=title))
        playlists.append(Playlist(title=album_title, tracks=album_tracks))
    return playlists


async def fetch_vk_tracks(token: str, owner_id: int) -> list[Track]:
    """Return all user tracks from VK."""
    vkaudio = await asyncio.to_thread(_build_session, token)
    return await asyncio.to_thread(_fetch_all_tracks, vkaudio, owner_id)


async def fetch_vk_playlists(token: str, owner_id: int) -> list[Playlist]:
    """Return all user playlists with their tracks from VK."""
    vkaudio = await asyncio.to_thread(_build_session, token)
    return await asyncio.to_thread(_fetch_playlists, vkaudio, owner_id)


async def get_vk_user_id(token: str) -> int:
    """Get the owner_id for the authenticated user."""

    def _get_id() -> int:
        session = vk_api.VkApi(token=token)
        api = session.get_api()
        info = api.users.get()
        return info[0]["id"]

    return await asyncio.to_thread(_get_id)
