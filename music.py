#!/usr/bin/env python3
"""CLI tool for managing Apple Music playlists via the unofficial API."""

import argparse
import json
import os
import sys
from urllib.parse import quote

import requests
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "https://amp-api.music.apple.com/v1"
STOREFRONT = "us"


def get_headers() -> dict[str, str]:
    """Return auth headers for Apple Music API requests."""
    bearer = os.environ["APPLE_MUSIC_BEARER_TOKEN"]
    user_token = os.environ["APPLE_MUSIC_USER_TOKEN"]
    return {
        "Authorization": f"Bearer {bearer}",
        "Music-User-Token": user_token,
        "Origin": "https://music.apple.com",
        "Content-Type": "application/json",
    }


def search(term: str, limit: int = 10) -> list[dict]:
    """
    Search the Apple Music catalog for songs.

    Parameters
    ----------
    term : str
        Search query.
    limit : int
        Max results to return.

    Returns
    -------
    list[dict]
        List of song results with id, name, artist, and album.
    """
    resp = requests.get(
        f"{BASE_URL}/catalog/{STOREFRONT}/search",
        headers=get_headers(),
        params={"term": term, "types": "songs", "limit": limit},
    )
    resp.raise_for_status()
    data = resp.json()
    songs = data.get("results", {}).get("songs", {}).get("data", [])
    results = []
    for s in songs:
        attrs = s["attributes"]
        results.append({
            "id": s["id"],
            "name": attrs["name"],
            "artist": attrs["artistName"],
            "album": attrs["albumName"],
        })
    return results


def list_playlists() -> list[dict]:
    """
    List all playlists in the user's library.

    Returns
    -------
    list[dict]
        List of playlists with id and name.
    """
    resp = requests.get(
        f"{BASE_URL}/me/library/playlists",
        headers=get_headers(),
        params={"limit": 100},
    )
    resp.raise_for_status()
    playlists = []
    for p in resp.json().get("data", []):
        playlists.append({
            "id": p["id"],
            "name": p["attributes"]["name"],
        })
    return playlists


def create_playlist(name: str, description: str = "") -> dict:
    """
    Create a new playlist in the user's library.

    Parameters
    ----------
    name : str
        Playlist name.
    description : str
        Optional description.

    Returns
    -------
    dict
        Created playlist with id and name.
    """
    body = {
        "attributes": {
            "name": name,
            "description": description,
        },
    }
    resp = requests.post(
        f"{BASE_URL}/me/library/playlists",
        headers=get_headers(),
        json=body,
    )
    resp.raise_for_status()
    data = resp.json()["data"][0]
    return {"id": data["id"], "name": data["attributes"]["name"]}


def add_to_playlist(playlist_id: str, song_ids: list[str]) -> None:
    """
    Add songs to an existing playlist.

    Parameters
    ----------
    playlist_id : str
        Library playlist ID.
    song_ids : list[str]
        Catalog song IDs to add.
    """
    body = {
        "data": [{"id": sid, "type": "songs"} for sid in song_ids],
    }
    resp = requests.post(
        f"{BASE_URL}/me/library/playlists/{playlist_id}/tracks",
        headers=get_headers(),
        json=body,
    )
    resp.raise_for_status()


def find_playlist_by_name(name: str) -> dict | None:
    """
    Find a playlist by name (case-insensitive).

    Parameters
    ----------
    name : str
        Playlist name to search for.

    Returns
    -------
    dict or None
        Playlist dict if found, None otherwise.
    """
    for p in list_playlists():
        if p["name"].lower() == name.lower():
            return p
    return None


def cmd_search(args: argparse.Namespace) -> None:
    """Handle the search subcommand."""
    results = search(args.term, limit=args.limit)
    if not results:
        print("No results found.")
        return
    for i, song in enumerate(results, 1):
        print(f"  {i}. {song['name']} — {song['artist']} ({song['album']}) [{song['id']}]")


def cmd_playlists(args: argparse.Namespace) -> None:
    """Handle the playlists subcommand."""
    playlists = list_playlists()
    if not playlists:
        print("No playlists found.")
        return
    for p in playlists:
        print(f"  {p['name']} [{p['id']}]")


def cmd_create(args: argparse.Namespace) -> None:
    """Handle the create-playlist subcommand."""
    playlist = create_playlist(args.name, args.description or "")
    print(f"Created playlist: {playlist['name']} [{playlist['id']}]")


def cmd_add(args: argparse.Namespace) -> None:
    """Handle the add-to-playlist subcommand."""
    # Find playlist
    playlist = find_playlist_by_name(args.playlist)
    if not playlist:
        print(f"Playlist '{args.playlist}' not found. Your playlists:")
        for p in list_playlists():
            print(f"  {p['name']}")
        sys.exit(1)

    # Search for the song
    results = search(args.song, limit=5)
    if not results:
        print(f"No songs found for '{args.song}'.")
        sys.exit(1)

    if args.pick:
        # User specified which result to pick
        idx = args.pick - 1
        if idx < 0 or idx >= len(results):
            print(f"Invalid pick: {args.pick}. Got {len(results)} results.")
            sys.exit(1)
        song = results[idx]
    else:
        # Show results and let user pick, or auto-pick first
        if len(results) == 1 or args.auto:
            song = results[0]
        else:
            print("Multiple matches:")
            for i, s in enumerate(results, 1):
                print(f"  {i}. {s['name']} — {s['artist']} ({s['album']})")
            choice = input("Pick a number (or Enter for #1): ").strip()
            idx = (int(choice) - 1) if choice else 0
            song = results[idx]

    add_to_playlist(playlist["id"], [song["id"]])
    print(f"Added '{song['name']}' by {song['artist']} to '{playlist['name']}'")


def rename_playlist(playlist_id: str, new_name: str) -> None:
    """
    Rename a playlist.

    Parameters
    ----------
    playlist_id : str
        Library playlist ID.
    new_name : str
        New name for the playlist.
    """
    resp = requests.patch(
        f"{BASE_URL}/me/library/playlists/{playlist_id}",
        headers=get_headers(),
        json={"attributes": {"name": new_name}},
    )
    resp.raise_for_status()


def cmd_rename(args: argparse.Namespace) -> None:
    """Handle the rename subcommand."""
    playlist = find_playlist_by_name(args.playlist)
    if not playlist:
        print(f"Playlist '{args.playlist}' not found. Your playlists:")
        for p in list_playlists():
            print(f"  {p['name']}")
        sys.exit(1)

    rename_playlist(playlist["id"], args.new_name)
    print(f"Renamed '{playlist['name']}' → '{args.new_name}'")


def cmd_bulk_add(args: argparse.Namespace) -> None:
    """Handle the bulk-add subcommand."""
    playlist = find_playlist_by_name(args.playlist)
    if not playlist:
        print(f"Playlist '{args.playlist}' not found. Your playlists:")
        for p in list_playlists():
            print(f"  {p['name']}")
        sys.exit(1)

    song_ids = []
    for query in args.songs:
        results = search(query, limit=1)
        if not results:
            print(f"  Skipping '{query}' — no results found")
            continue
        song = results[0]
        song_ids.append(song["id"])
        print(f"  Found: {song['name']} — {song['artist']}")

    if not song_ids:
        print("No songs to add.")
        sys.exit(1)

    add_to_playlist(playlist["id"], song_ids)
    print(f"\nAdded {len(song_ids)} songs to '{playlist['name']}'")


def main() -> None:
    """Entry point for the CLI."""
    parser = argparse.ArgumentParser(description="Apple Music CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    # search
    p_search = sub.add_parser("search", help="Search the Apple Music catalog")
    p_search.add_argument("term", help="Search query")
    p_search.add_argument("-n", "--limit", type=int, default=10, help="Max results")
    p_search.set_defaults(func=cmd_search)

    # playlists
    p_list = sub.add_parser("playlists", help="List your playlists")
    p_list.set_defaults(func=cmd_playlists)

    # create-playlist
    p_create = sub.add_parser("create-playlist", help="Create a new playlist")
    p_create.add_argument("name", help="Playlist name")
    p_create.add_argument("-d", "--description", help="Playlist description")
    p_create.set_defaults(func=cmd_create)

    # add-to-playlist
    p_add = sub.add_parser("add", help="Add a song to a playlist")
    p_add.add_argument("playlist", help="Playlist name")
    p_add.add_argument("song", help="Song search query (e.g. 'Zombie Fela Kuti')")
    p_add.add_argument("-p", "--pick", type=int, help="Pick the Nth search result")
    p_add.add_argument("-y", "--auto", action="store_true", help="Auto-pick first result")
    p_add.set_defaults(func=cmd_add)

    # rename
    p_rename = sub.add_parser("rename", help="Rename a playlist")
    p_rename.add_argument("playlist", help="Current playlist name")
    p_rename.add_argument("new_name", help="New playlist name")
    p_rename.set_defaults(func=cmd_rename)

    # bulk-add
    p_bulk = sub.add_parser("bulk-add", help="Add multiple songs to a playlist")
    p_bulk.add_argument("playlist", help="Playlist name")
    p_bulk.add_argument("songs", nargs="+", help="Song search queries")
    p_bulk.set_defaults(func=cmd_bulk_add)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
