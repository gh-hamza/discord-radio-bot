# Discord Radio Bot

**Schlanker 24/7-Bot, der einen Audiostream dauerhaft in einen Discord-Sprachkanal überträgt.**

![Python](https://img.shields.io/badge/Python-3.10%2B-7A2332?style=flat-square)
![discord.py](https://img.shields.io/badge/discord.py-2.x-26272B?style=flat-square)
![FFmpeg](https://img.shields.io/badge/FFmpeg-erforderlich-26272B?style=flat-square)
![Lizenz](https://img.shields.io/badge/Lizenz-MIT-26272B?style=flat-square)

## Nutzen

Der Bot verbindet sich mit einem Sprachkanal und spielt einen beliebigen Internetradio-Stream ab, zum Beispiel für einen „Radiosender“-Kanal auf dem eigenen Server. Pro Sender läuft eine Instanz.

## Voraussetzungen

- Python 3.10 oder neuer
- [FFmpeg](https://ffmpeg.org/) im `PATH`
- `pip install "discord.py[voice]"`

## Einrichtung

1. Bot im [Discord Developer Portal](https://discord.com/developers/applications) anlegen und auf den Server einladen
2. In `radio_station_00er.py` folgende Werte eintragen:

| Variable | Beschreibung |
|:--|:--|
| `TOKEN` | Bot-Token (**niemals ins Repository übernehmen**) |
| `CHANNEL_ID` | ID des Sprachkanals (als Zahl) |
| `AUDIO_URL` | Adresse des Audio- bzw. Radiostreams |
| `STATUS_TEXT` | Text, der als Aktivität des Bots angezeigt wird |

3. Starten:

```bash
python radio_station_00er.py
```

## Mehrere Sender gleichzeitig

`multi_radio_bots.py` betreibt **mehrere Radio-Bots in einem Prozess**, mit je einem Bot-Konto pro Sender. Pro Sender einen Eintrag (Token, Kanal, Stream-Adresse) in der Liste `BOTS` ergänzen und starten:

```bash
pip install "discord.py[voice]" aiohttp
python multi_radio_bots.py
```

## Lizenz

Veröffentlicht unter der [MIT-Lizenz](LICENSE).

---

<sub>Entwickelt von Hamza ([gh-hamza](https://github.com/gh-hamza))</sub>
