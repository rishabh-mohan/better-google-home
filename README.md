# Better Google Home

Brings back the old Google Home features on a Lenovo Smart Display 10 that runs
[LANovo](https://github.com/ygelfand/LANovo) and [Home Assistant](https://www.home-assistant.io/).

![Home screen](images/after-home.jpg)

- Home screen with weather, calendar, to-do and news cards
- Google Photos or Google's ambient photos when idle
- Timers, alarms, stopwatch and spoken reminders
- Morning briefing and NPR news
- Cookbook with step-by-step cooking, using [Mealie](https://mealie.io/)
- YouTube search and YouTube Music, no account needed
- Voice questions with web search

Timers, lists, calendar, weather, recipes and basic voice keep working if Home Assistant goes down.

Commute times, voice match, broadcast and smart home controls don't work. The voice triggers for YouTube, music, weather
and calendar aren't in the repo yet.

## Before and after

| Default LANovo | This |
|---|---|
| ![Default home screen](images/before-home.jpg) | ![New home screen](images/after-home.jpg) |
| ![Default photo clock](images/before-photos.jpg) | ![New photo clock](images/after-photos.jpg) |
| ![Default alarm page](images/before-alarm.jpg) | ![New alarm page](images/after-alarm.jpg) |

| | |
|---|---|
| ![Quick bar](images/quick-bar.jpg) | ![Weather](images/weather.jpg) |
| ![Timer](images/timer.jpg) | ![Stopwatch](images/stopwatch.jpg) |

## Display

The patches are for the commits in `patches/BASE.txt`. `lct` is LANovo's library, libcountertop.

```sh
git clone -c core.autocrlf=false https://github.com/ygelfand/libcountertop lct
git clone -c core.autocrlf=false https://github.com/ygelfand/LANovo lnv
git -C lct checkout ad84e5518b44df4dee7ad6cbbf9699e25527d017
git -C lnv checkout 65c917f6d8d45e2a5baacb4cf06da92bb5a3741c
git -C lct apply ../patches/lct.patch
git -C lnv apply ../patches/lnv.patch
cp patches/go.work lnv/
```

Build with `patches/build.sh` in Git Bash on Windows. It needs Go 1.27.3 in `gosdk/`, UPX in `upx/`, an empty `out/`
and `DISPLAY_SERIAL` set. LANovo's helper programs aren't included; `patches/embed.py` pulls them out of an official
`lanovod`, unpacked and saved as `stock-raw`.

`patches/install-lanovod.sh` installs the result. It overwrites `/system/bin/lanovod`, so back that up first. A bad
build can stop the display from starting, and an official LANovo update removes the changes.

For voice without Home Assistant, build `patches/lanovo-say.c` against
[sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) and add a [Piper](https://github.com/rhasspy/piper) voice.

## Home Assistant

1. Copy `display-remote` and `searxng` from `home-assistant/` into your local apps folder.
2. Set the display's address and password in Display Remote's options.
3. Change `secret_key` in `searxng/settings.yml`.
4. Add the scripts and automations in `home-assistant/config`, with the entity names changed to yours. They call a few
   scripts that aren't here, such as `script.kitchen_weather`.

`pc-wifi/` is only for Home Assistant in Hyper-V: it moves the VM to whatever network the PC is on. `tools/` has the
Python helpers I use for the Home Assistant API. They need `HA_HOST` and a token in `tools/.ha-token`.

## Notes

I've only tested this on my own display. YouTube, YouTube Music and the ambient photos use unofficial APIs, so they may
break and may be against Google's terms.

LANovo and libcountertop are by [ygelfand](https://github.com/ygelfand). This is a separate project, also not affiliated
with Google or Lenovo, so report problems here.

[AGPL-3.0](LICENSE), same as LANovo. Google Sans is under the SIL Open Font License. Screenshot photo:
[Olympic National Park](https://commons.wikimedia.org/wiki/File:Olympic_National_Park_%2822476957334%29.jpg), public domain.
