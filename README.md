# Better Google Home

Brings the old Google Home experience back to a Lenovo Smart Display 10, without depending on Google Assistant.

Moving the display to [LANovo](https://github.com/ygelfand/LANovo) and
[Home Assistant](https://www.home-assistant.io/) frees it from its original software, but you give up much of what made
it a good kitchen display: the home screen, the cookbook, "Hey Google, remind me", asking for a video. This project
puts those back, and keeps the basics working when Home Assistant is off.

![The home page, with weather, calendar and to-do cards](images/after-home.jpg)

## What's back

| What you used to do | How it works now |
|---|---|
| Glance at the home screen | Tabbed pages with weather, calendar, to-do and news cards, and a swipe-up bar for apps and volume |
| Use it as a photo frame | Your Google Photos albums through LANovo, or Google's own ambient photos, with the clock along the bottom |
| "Hey Google, set a timer" | Timers, alarms and a stopwatch by voice or touch, with scroll wheels to set them |
| "Remind me to call mom at 5" | Reminders that ring and are read out, including repeating ones |
| "Good morning" and "What's the news?" | A spoken briefing with weather, calendar, reminders and to-dos, and NPR headlines |
| "Show me pasta recipes" | A cookbook with step-by-step cooking, kept in [Mealie](https://mealie.io/), and web search for new recipes |
| "Show me cooking videos" | YouTube results on the screen |
| "Play some jazz" | YouTube Music without an account, in a player with a song list |
| Check the weather, calendar or lists | Full-screen Weather and To-do apps, and LANovo's calendar |
| Ask it anything | Home Assistant's voice assistant with a model you choose, plus private web search |

Everything here runs on my display, but not every piece is in this repo yet. The voice phrases for YouTube, music, weather
and the calendar are still only in my Home Assistant, so for now you would write those yourself. The programs they call are
included.

**Better than before:** timers, lists, calendar, weather, recipes and basic voice still work when Home Assistant is off,
and the display finds Home Assistant again if it moves to another saved Wi-Fi network.

**Not back:** commute times, telling voices apart, broadcasting to other speakers, and a page for smart home devices.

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

- `patches/`: the changes to LANovo, which hold the interface, the apps and everything that works offline
- `home-assistant/display-remote`: a local app for YouTube and YouTube Music search, news, reminders, ambient photos,
  and removing a misheard wake word
- `home-assistant/searxng`: a local app for private web search
- `home-assistant/config`: scripts and automations for reminders, news, the morning briefing and recipes
- `pc-wifi/`: for a Windows PC that runs Home Assistant in Hyper-V, keeps it on whichever network the PC is on
- `tools/`: small Python helpers for the Home Assistant API

## Credit

All the hard parts, including getting off the original firmware, are the work of
[ygelfand](https://github.com/ygelfand): LANovo and its library
[libcountertop](https://github.com/ygelfand/libcountertop). This repo adds a redesigned
interface and extra features on top.

It is one person's setup, shared as it is. It has run on one display. It is not made or supported by Google, Lenovo,
Home Assistant or LANovo; please don't report problems with it to them.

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
