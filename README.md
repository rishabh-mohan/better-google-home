# Better Google Home

A Nest Hub style interface for the Lenovo Smart Display 10, without Google's software on it. It runs on
[LANovo](https://github.com/ygelfand/LANovo) and [Home Assistant](https://www.home-assistant.io/), and keeps working
when Home Assistant is off.

All the hard parts, including getting off the original firmware, are the work of
[ygelfand](https://github.com/ygelfand): LANovo and its library
[libcountertop](https://github.com/ygelfand/libcountertop). This repo adds a
redesigned interface and extra features on top.

It is one person's setup, shared as it is. It has run on one display. It is not made or supported by Google, Lenovo,
Home Assistant or LANovo; please don't report problems with it to them.

## What it adds

On the display (`patches/`):

- A "Google Home" clock face with tabbed home pages, a quick bar, a photo clock and a matching player
- Stopwatch, Weather and To-do apps, and scroll wheels for alarms and timers
- Keeps working when Home Assistant is off: timers, lists, calendar, weather, recipes and basic voice
- Finds and saves recipes from the web by itself
- Follows Home Assistant when it moves to another saved Wi-Fi network

In Home Assistant (`home-assistant/`):

- `display-remote`: a local app for YouTube and YouTube Music search, news, reminders, ambient photos, and removing a
  misheard wake word
- `searxng`: a local app for private web search
- `config`: scripts and automations for reminders, news, a morning briefing and recipes

On a Windows PC that runs Home Assistant in Hyper-V:

- `pc-wifi`: keeps the virtual machine on whichever network the PC is on
- `tools`: small Python helpers for the Home Assistant API

## Using it

**Display.** The patches apply to the exact commits in `patches/BASE.txt` (`lct` is libcountertop, `lnv` is LANovo):

```sh
git clone -c core.autocrlf=false https://github.com/ygelfand/libcountertop lct
git clone -c core.autocrlf=false https://github.com/ygelfand/LANovo lnv
git -C lct checkout ad84e5518b44df4dee7ad6cbbf9699e25527d017
git -C lnv checkout 65c917f6d8d45e2a5baacb4cf06da92bb5a3741c
git -C lct apply ../patches/lct.patch
git -C lnv apply ../patches/lnv.patch
cp patches/go.work lnv/
```

`patches/build.sh` is the script I build with, from Git Bash on Windows. Run it from the folder that holds `lct` and
`lnv`. It expects Go 1.27.3 in `gosdk/`, UPX in `upx/`, an `out/` folder, and the display's serial in
`DISPLAY_SERIAL`. LANovo's own helper programs are not included here; `patches/embed.py` takes them out of an unpacked
official `lanovod`, saved as `stock-raw`.

`patches/install-lanovod.sh` replaces `/system/bin/lanovod` on the display. **Save your original first.** This writes to
the system partition and can leave the display unable to start. An official LANovo update removes these changes.

Voice without Home Assistant also needs `lanovo-say.c` built against
[sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) and a [Piper](https://github.com/rhasspy/piper) voice. Neither is
included.

**Home Assistant.** Copy `display-remote` and `searxng` into the local apps folder. Set the display's address and
password in the app's options, and change `secret_key` in `searxng/settings.yml`. The files in `config` name my
entities (`media_player.kitchen_display_speaker`, `todo.reminders` and so on), so rename those to match yours. They also
call a few scripts that are not here, such as `script.kitchen_weather` and `script.kitchen_open_app`.

**Tools.** Set `HA_HOST`, and put a long-lived access token in `tools/.ha-token`.

## Worth knowing

- The YouTube, YouTube Music and Google ambient photo features use unofficial interfaces. They can stop working at any
  time, and Google's terms may not allow them.
- The search box taps in `display-remote` rely on where buttons are on the screen, so an app update can break them.

## Licence

[AGPL-3.0](LICENSE), the same as LANovo and libcountertop. The Google Sans font inside `lct.patch` is under the
SIL Open Font License 1.1, whose text is in the patch as `googlesans-OFL.txt`.
