<div align="center">

# Discord Radio Bot

**A tiny 24/7 radio bot that streams one audio stream into a Discord voice channel.**

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![discord.py](https://img.shields.io/badge/discord.py-2.x-5865F2?logo=discord&logoColor=white)
![FFmpeg](https://img.shields.io/badge/FFmpeg-required-007808?logo=ffmpeg&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)

</div>

Point it at any internet radio stream and it joins your voice channel and plays it – perfect for a "radio station" channel on your server. Run one instance per station.

## 📦 Requirements

- Python 3.10+
- [FFmpeg](https://ffmpeg.org/) in your `PATH`
- `pip install "discord.py[voice]"`

## ⚙️ Setup

1. Create a bot in the [Discord Developer Portal](https://discord.com/developers/applications) and invite it to your server
2. Open `radio_station_00er.py` and fill in:

| Variable | Description |
|---|---|
| `TOKEN` | Your bot token (**never commit it!**) |
| `CHANNEL_ID` | ID of the voice channel (as a number) |
| `AUDIO_URL` | URL of the audio/radio stream |
| `STATUS_TEXT` | Text shown as the bot's activity |

3. Start it:

```bash
python radio_station_00er.py
```

## 📻 Multiple stations at once

`multi_radio_bots.py` runs **several radio bots in one process** – one bot account per station. Add an entry per station to the `BOTS` list (token, channel, stream URL) and start it:

```bash
pip install "discord.py[voice]" aiohttp
python multi_radio_bots.py
```

## 📄 License

Released under the [MIT License](LICENSE).
