import asyncio
import re

import aiohttp
import discord

# ---------------------------------------------------------------------------
# Bot configurations
# ---------------------------------------------------------------------------
BOT_CONFIGS = [
    {
        "token":       "YOUR_BOT_TOKEN",
        "channel_id":  000000000000000000,
        "audio_url":   "https://stream.radioenergy.to/stream",
        "status_text": "Radio Energy",
    },
    {
        "token":       "YOUR_BOT_TOKEN",
        "channel_id":  000000000000000000,
        "audio_url":   "https://radioemisoras.cl/distorsion.flac",
        "status_text": "Distorsion FM",
    },
    {
        "token":       "YOUR_BOT_TOKEN",
        "channel_id":  000000000000000000,
        "audio_url":   "https://mscp4.live-streams.nl:8142/flac.ogg",
        "status_text": "Pure Classix Radio",
    },
    {
        "token":       "YOUR_BOT_TOKEN",
        "channel_id":  000000000000000000,
        "audio_url":   "https://iradio.fi/klasu.flac",
        "status_text": "Rondo Classic: Klasu",
    },
    {
        "token":       "YOUR_BOT_TOKEN",
        "channel_id":  000000000000000000,
        "audio_url":   "https://s2.audiostream.hu/juventus_FLAC",
        "status_text": "Youventus Radio",
    },
    {
        "token":       "YOUR_BOT_TOKEN",
        "channel_id":  000000000000000000,
        "audio_url":   "https://ice.radiorandom.org/WBJM-FLAC",
        "status_text": "Radio Random",
    },
    {
        "token":       "YOUR_BOT_TOKEN",
        "channel_id":  000000000000000000,
        "audio_url":   "https://stream.radioparadise.com/rock-flac",
        "status_text": "Radio Paradise: Rock Mix",
    },
]

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
FFMPEG_OPTIONS = {
    "before_options": "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5",
    "options":        "-loglevel warning -filter:a volume=0.6",
}

BACKOFF_START        = 5
BACKOFF_MULT         = 2
BACKOFF_MAX          = 60
MAX_CONNECT_ATTEMPTS = 15
WATCHDOG_INTERVAL    = 10   # seconds between health checks
METADATA_INTERVAL    = 15   # seconds between song-title polls


# ---------------------------------------------------------------------------
# ICY metadata helper
# ---------------------------------------------------------------------------
async def fetch_icy_title(url: str, session: aiohttp.ClientSession) -> str | None:
    """
    Connects to an ICY/Shoutcast stream, reads just enough data to extract
    the StreamTitle metadata field, then closes the connection.
    Returns None if the stream doesn't support ICY metadata or on any error.
    """
    try:
        timeout = aiohttp.ClientTimeout(total=15, sock_read=15)
        async with session.get(url, headers={"Icy-MetaData": "1"}, timeout=timeout) as resp:
            metaint = int(resp.headers.get("icy-metaint", 0))
            if not metaint:
                return None

            # Skip past the first audio block
            await resp.content.readexactly(metaint)

            # One byte encodes metadata length as multiples of 16
            length_byte = await resp.content.readexactly(1)
            meta_len    = length_byte[0] * 16
            if meta_len == 0:
                return None

            meta_bytes = await resp.content.readexactly(meta_len)
            meta_str   = meta_bytes.decode("utf-8", errors="ignore")

            match = re.search(r"StreamTitle='([^']*)'", meta_str)
            if match:
                title = match.group(1).strip()
                return title or None
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Bot
# ---------------------------------------------------------------------------
class RadioClient(discord.Client):
    def __init__(self, cfg: dict, **kwargs):
        super().__init__(**kwargs)
        self.cfg             = cfg
        self.reconnect_event = asyncio.Event()
        self.watchdog_task:  asyncio.Task | None = None
        self.metadata_task:  asyncio.Task | None = None

    # -- Lifecycle --------------------------------------------------------------

    async def setup_hook(self):
        self.watchdog_task = asyncio.create_task(self.watchdog())
        self.metadata_task = asyncio.create_task(self.metadata_poller())

    async def close(self):
        for task in (self.watchdog_task, self.metadata_task):
            if task and not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
        await super().close()

    # -- Voice helpers ----------------------------------------------------------

    async def connect_to_channel(self, channel) -> discord.VoiceClient | None:
        for vc in self.voice_clients:
            if vc.channel == channel and vc.is_connected():
                return vc

        delay   = BACKOFF_START
        attempt = 0
        while attempt < MAX_CONNECT_ATTEMPTS:
            attempt += 1
            try:
                vc = await channel.connect(timeout=30, reconnect=True)
                return vc
            except Exception:
                if attempt < MAX_CONNECT_ATTEMPTS:
                    await asyncio.sleep(delay)
                    delay = min(delay * BACKOFF_MULT, BACKOFF_MAX)
                else:
                    return None

    def play_stream(self, vc: discord.VoiceClient):
        try:
            vc.stop()
        except Exception:
            pass
        vc.play(discord.FFmpegPCMAudio(self.cfg["audio_url"], **FFMPEG_OPTIONS))

    # -- Watchdog ---------------------------------------------------------------

    async def watchdog(self):
        await self.wait_until_ready()

        channel = self.get_channel(self.cfg["channel_id"])
        if channel is None:
            asyncio.ensure_future(self.close())
            return

        vc: discord.VoiceClient | None = None

        try:
            while True:
                try:
                    if self.reconnect_event.is_set():
                        self.reconnect_event.clear()
                        if vc is not None:
                            try:
                                await vc.disconnect(force=True)
                            except Exception:
                                pass
                        vc = None

                    if vc is None or not vc.is_connected():
                        vc = await self.connect_to_channel(channel)
                        if vc is None:
                            asyncio.ensure_future(self.close())
                            break

                    if vc and not vc.is_playing() and not vc.is_paused():
                        self.play_stream(vc)

                except Exception:
                    vc = None

                try:
                    await asyncio.wait_for(self.reconnect_event.wait(), timeout=WATCHDOG_INTERVAL)
                except asyncio.TimeoutError:
                    pass

        except asyncio.CancelledError:
            if vc is not None:
                try:
                    vc.stop()
                    await vc.disconnect(force=True)
                except Exception:
                    pass
            raise

    # -- Song title poller ------------------------------------------------------

    async def metadata_poller(self):
        await self.wait_until_ready()

        channel    = self.get_channel(self.cfg["channel_id"])
        last_title = None

        async with aiohttp.ClientSession() as session:
            try:
                while True:
                    title = await fetch_icy_title(self.cfg["audio_url"], session)

                    if title and title != last_title:
                        last_title = title

                        # Update bot presence
                        await self.change_presence(
                            activity=discord.Game(name=title)
                        )

                        # Post to the voice channel's text chat
                        if channel is not None:
                            try:
                                await channel.send(f"🎵 **Now playing:** {title}")
                            except Exception:
                                pass

                    await asyncio.sleep(METADATA_INTERVAL)

            except asyncio.CancelledError:
                raise

    # -- Events -----------------------------------------------------------------

    async def on_ready(self):
        await self.change_presence(activity=discord.Game(name=self.cfg["status_text"]))

    async def on_voice_state_update(self, member, before, after):
        if member != self.user:
            return
        if before.channel is not None and after.channel is None:
            self.reconnect_event.set()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
async def main():
    intents = discord.Intents.default()
    intents.voice_states = True

    clients = [RadioClient(cfg, intents=intents) for cfg in BOT_CONFIGS]

    async with asyncio.TaskGroup() as tg:
        for client in clients:
            tg.create_task(client.start(client.cfg["token"], reconnect=True))


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
