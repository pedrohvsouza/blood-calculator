# <img src="data/org.blood.Calculator.svg" width="40" alt=""> Calculator, in Blood

GNOME Calculator 50 rewritten in [Blood](https://github.com/anomalyco/blood) for Wayland: the same
windows, modes, keyboard shortcuts and results, in 0.7 MB of memory at rest instead of 84.

![The basic and programming modes in the dark theme, and currency conversion in the light one](docs/screenshot.png)

- Basic, advanced, financial, programming, keyboard and conversion modes, with units and currencies.
- Follows the desktop's light or dark theme, accent colour, high contrast, scale and language.
- No toolkit: it speaks the Wayland protocol itself, and what draws, with cairo, is a second program
  that is there only while something changes.
- Works in the terminal too: `calculator --solve="sqrt(2) * 5"`.

It is an independent project, not affiliated with the GNOME Project.

## Install

You need a Linux desktop with Wayland and [Blood](https://github.com/anomalyco/blood) 0.0.19 to build it. Then:

    git clone https://github.com/pedrohvsouza/blood-calculator
    cd blood-calculator
    ./install.sh

This installs in `~/.local`, for the current user and without a password, and adds Calculator to the
applications menu. `--system` installs in `/usr/local` for everyone, `--prefix DIR` elsewhere, and
`--uninstall` removes it again.

The libraries it uses are in nearly every desktop: cairo, FreeType, HarfBuzz, xkbcommon, MPFR and MPC
(on Ubuntu, the last two are `libmpfr6` and `libmpc3`). No `-dev` packages are needed. Fonts are
found with fontconfig. `curl` downloads the exchange rates, only when a currency is first converted and
at most as often as the preferences say. Translations and the help pages are those of an installed
`gnome-calculator`, libadwaita and GTK; without them, the interface is in English.

## Build and test

    ./build.sh          # makes ./calculator and ./calculator-brush
    ./build.sh test     # engine, editing and settings tests
    ./calculator --help

## Measured

Each alone in basic mode, idle 22 seconds after starting, in a virtual KWin 6 session with software
rendering (GTK 4.22, libadwaita 1.9):

|                                | Memory (PSS) | Private memory | Threads | CPU time |
|--------------------------------|-------------:|---------------:|--------:|---------:|
| GNOME Calculator               |      83.8 MB |        62.8 MB |      14 |   840 ms |
| the same, `GSK_RENDERER=cairo` |      32.6 MB |        23.3 MB |       6 |   990 ms |
| this program with GTK (branch `gtk`) | 20.0 MB |      13.0 MB |       5 |   870 ms |
| this one                       |       0.7 MB |         0.4 MB |       1 |    40 ms |

"Private memory" is what it has written to itself. All modes take about the same, and it does not grow
with use: it is the same after one calculation and after forty.

That is at rest. While something changes, and for two seconds after, `calculator-brush` runs as well
and both together take 6 MB in basic mode and 9 MB in programming mode. While the text cursor blinks,
for ten seconds after the last key, it is about 1.1 MB. The first key after a rest shows in 20 to 30 ms
instead of 5 to 15. Not counted is the picture of the window that the desktop keeps to show it:
1 MB in basic mode.

At rest, the calculator also lets go of the pages of its own program and libraries. They are files, which
the system keeps in its cache while there is room and reads again if there was not.

## Fidelity

In the dark theme, pictures of the modes, menus and dialogs were compared with the original's, those of
the main views pixel by pixel: what differs in them is the blink of the text cursor and fewer than 500
pixels per window. The menus and dialogs were also compared in Portuguese. The light theme was only
checked by eye.

## Differences

- No support for screen readers, nor for input methods such as those for Chinese; dead keys work.
- Wayland only: it does not open on X11.
- Menus and dialogs open and close without animation, and menus stay inside the window.
- No completion popup while typing names of functions, variables and currencies, nor its preference.
- The middle button does not paste the selected text.
- "About" describes this program.
- Settings, variables and functions are kept in its own files, in the `calculator` folders of
  `~/.config` and `~/.local/share`, not shared with GNOME Calculator.
- No GNOME Shell search provider.

The branch `gtk` has an earlier version made with GTK, without the first three of these.

## Layout

- `src/engine`: numbers over MPFR and MPC, parser, units, formatting.
- `src/model`: the equation being edited, settings, financial functions, exchange rates.
- `src/view`: the window. `wire` and `screen` speak Wayland, `look` asks the desktop for its theme,
  `paint` and `theme` tell the brush what to draw, `face`, `layers` and `convert` are what is seen, `deeds` what it does,
  and `desk` runs the windows.
- `brush`: the program that draws, with cairo, FreeType and HarfBuzz, and that knows the keyboard, with
  xkbcommon. `src/view/paint.blood` starts it and speaks to it.
- `tools`: generators of the tables in the source, and `stage.py`, a small compositor that runs the
  program without a screen, plays keys and clicks, takes pictures and measures memory.

## License

GPL-3.0-or-later, like GNOME Calculator, from which the interface files, algorithms, tests and unit
definitions derive. Copyright of the original: its authors, The GNOME Project.
