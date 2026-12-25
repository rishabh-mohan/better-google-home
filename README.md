# Better Google Home

Google Home features for a Lenovo Smart Display 10 running [LANovo](https://github.com/ygelfand/LANovo) and
[Home Assistant](https://www.home-assistant.io/) instead of Google's software.

LANovo replaces the display's original software, so the Google Home screen, cookbook, reminders and YouTube search go
with it. This adds them back.

![The home page, with weather, calendar and to-do cards](images/after-home.jpg)

## What works

| What you used to do | How it works now |
|---|---|
| Glance at the home screen | Weather, calendar, to-do and news cards, with a swipe-up bar for apps and volume |
| Use it as a photo frame | Your Google Photos albums through LANovo, or Google's own ambient photos, with the clock along the bottom |
| "Hey Google, set a timer" | Timers, alarms and a stopwatch, by voice or touch |
| "Remind me to call mom at 5" | Reminders that ring and are read out, once or repeating |
| "Good morning" and "What's the news?" | A spoken briefing, and NPR headlines |
| "Show me pasta recipes" | A cookbook with step-by-step cooking, kept in [Mealie](https://mealie.io/), and web search for new recipes |
| "Show me cooking videos" | YouTube results on the screen |
| "Play some jazz" | YouTube Music without an account, in a player with a song list |
| Check the weather, calendar or lists | Full-screen Weather and To-do apps, and LANovo's calendar |
| Ask it anything | Home Assistant's voice assistant with the model you choose, and web search |

Timers, lists, calendar, weather, recipes and basic voice also work when Home Assistant is off.

Not included yet: the voice phrases for YouTube, music, weather and the calendar. Those are still only in my Home
Assistant, but the programs they call are here.

Not supported: commute times, telling voices apart, broadcasting, and a smart home page.

## Before and after

The same display with LANovo's default look and with this one.

| | LANovo's default look | Better Google Home |
|---|---|---|
| Home | ![Default home: a clock over a photo with a side bar](images/before-home.jpg) | ![New home: tabs and cards](images/after-home.jpg) |
| Photo clock | ![Default photo clock in a box](images/before-photos.jpg) | ![New photo clock along the bottom edge](images/after-photos.jpg) |
| New alarm | ![Default alarm dial](images/before-alarm.jpg) | ![New alarm scroll wheels](images/after-alarm.jpg) |

## More screens

| | |
|---|---|
| ![Quick bar with apps and sliders](images/quick-bar.jpg) Swipe up for apps, brightness and volume | ![Weather with an hourly forecast](images/weather.jpg) Weather |
| ![Timer scroll wheels](images/timer.jpg) Custom timer | ![Stopwatch](images/stopwatch.jpg) Stopwatch |

Everything shown is sample data. The photo is a public-domain picture of
[Olympic National Park](https://commons.wikimedia.org/wiki/File:Olympic_National_Park_%2822476957334%29.jpg).

## What's in here

- `patches/`: changes to LANovo and its library
- `home-assistant/display-remote`: local app for YouTube and music search, news, reminders and ambient photos
- `home-assistant/searxng`: local app for web search
- `home-assistant/config`: scripts and automations for reminders, news, the morning briefing and recipes
- `pc-wifi/`: keeps a Hyper-V Home Assistant on the same network as its Windows PC
- `tools/`: Python helpers for the Home Assistant API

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

`patches/build.sh` is my build script, for Git Bash on Windows. Run it from the folder that holds `lct` and
`lnv`. It expects Go 1.27.3 in `gosdk/`, UPX in `upx/`, an `out/` folder, and the display's serial in
`DISPLAY_SERIAL`. LANovo's own helper programs are not included; `patches/embed.py` takes them out of an unpacked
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

## Limits

- I have only run this on one display.
- YouTube, YouTube Music and Google's ambient photos use unofficial interfaces. They can break, and Google's terms may
  not allow them.
- `display-remote` taps fixed spots on the screen to search, so an app update can break it.

## Credit

[ygelfand](https://github.com/ygelfand) wrote LANovo and [libcountertop](https://github.com/ygelfand/libcountertop),
which do the hard part. This project is not affiliated with them, Google, Lenovo or Home Assistant, so please report
problems here and not to them.

## Licence

[AGPL-3.0](LICENSE), the same as LANovo and libcountertop. The Google Sans font inside `lct.patch` is under the
SIL Open Font License 1.1, whose text is in the patch as `googlesans-OFL.txt`.
