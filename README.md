# Apple Music CLI

A simple CLI for managing Apple Music playlists and library via the unofficial API.

## Setup

```bash
uv sync
```

## Tokens

This tool needs two tokens, stored in `.env`:

```
APPLE_MUSIC_BEARER_TOKEN=...
APPLE_MUSIC_USER_TOKEN=...
```

### How to get them

1. Open [music.apple.com](https://music.apple.com) in Safari/Chrome and log in
2. Open Developer Tools (Cmd+Option+I)

**Bearer token:**
- Go to the Network tab
- Search for something or click on an album to trigger API requests
- Look for a request to `amp-api.music.apple.com`
- Copy the `Authorization` header value (the part after "Bearer ")
- This is Apple's app-level token — it identifies the web player, not you
- Expires ~2 years out; survives cookie clears

**Media user token:**
- Go to Storage (Safari) or Application (Chrome) → Cookies → `music.apple.com`
- Copy the value of `media-user-token`
- This is your personal session token — it identifies *you*
- Expires ~6 months server-side
- Clearing browser cookies won't invalidate the copy in `.env`

### When to refresh

- If you get 401/403 errors, one or both tokens have expired
- Grab fresh ones from the browser the same way and update `.env`

## Usage

```bash
# Search for songs
uv run python music.py search "Fela Kuti"

# List your playlists
uv run python music.py playlists

# Create a playlist
uv run python music.py create-playlist "Afrobeat Classics"

# Add a song (interactive — shows matches and lets you pick)
uv run python music.py add "Afrobeat Classics" "Water No Get Enemy"

# Add a song (auto-pick first result)
uv run python music.py add "Afrobeat Classics" "Zombie Fela Kuti" -y

# Add a song (pick the 3rd search result)
uv run python music.py add "Afrobeat Classics" "Fela Kuti" -p 3

# Bulk add multiple songs at once
uv run python music.py bulk-add "Afrobeat Classics" \
  "Zombie Fela Kuti" \
  "Water No Get Enemy Fela Kuti" \
  "Tony Allen Secret Agent"
```

## How it works

This tool uses the same API that powers music.apple.com (`amp-api.music.apple.com`). It only touches metadata — searching, creating playlists, adding songs to your library. Actual audio playback still goes through the Music app and Apple's normal DRM.

This is unofficial and could break if Apple changes their API or token validation.
