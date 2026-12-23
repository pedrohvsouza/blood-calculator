# Calculator, in Blood

GNOME Calculator 50 rewritten in [Blood](https://github.com/anomalyco/blood): the same windows, modes,
keyboard shortcuts and results, with a fraction of the memory.

## Install, build and run

    ./install.sh        # builds it and adds it to the applications menu
    ./build.sh          # only makes ./calculator
    ./build.sh test     # engine, editing and settings tests
    ./calculator        # --help lists the options

It needs a Wayland desktop, Blood 0.0.19 and libraries that every desktop has (cairo, FreeType,
HarfBuzz, xkbcommon, GLib, fontconfig) besides MPFR and MPC; no GTK, and no `-dev` packages. `curl`
is used to download exchange rates, only when a currency is first converted and at most as often as
the preferences say. Translations and the help pages are those of an installed
`gnome-calculator`, libadwaita and GTK; without them, the interface is in English.

`install.sh` installs in `~/.local`, for the current user and without a password; `--system` installs
in `/usr/local` for everyone, `--prefix DIR` elsewhere, and `--uninstall` removes it again. The command
is `calculator`.

## Measured

Each alone in basic mode, idle 22 seconds after starting, in a virtual KWin 6 session with software
rendering (GTK 4.22, libadwaita 1.9):

|                                | Memory (PSS) | Private memory | Threads | CPU time |
|--------------------------------|-------------:|---------------:|--------:|---------:|
| GNOME Calculator               |      83.8 MB |        62.8 MB |      14 |   840 ms |
| the same, `GSK_RENDERER=cairo` |      32.6 MB |        23.3 MB |       6 |   990 ms |
| this program with GTK (branch `gtk`) | 20.0 MB |      13.0 MB |       5 |   870 ms |
| this one                       |       4.5 MB |         2.2 MB |       1 |    70 ms |

"Private memory" is what it has written to itself. The largest mode, programming, takes 7 MB.
Memory does not grow with use: it is the same after one calculation and after forty.

There is no toolkit: the program speaks the Wayland protocol on its socket, and draws with cairo into
the window's memory only when something changes.

## Fidelity

Pictures of every mode, menu and dialog, in light and dark and in English and Portuguese, were
compared with the original's, those of the main views pixel by pixel. In dark and English, what
differs in them is the blink of the text cursor and fewer than 500 pixels of smoothing per window.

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
  `paint` and `theme` draw, `face`, `layers` and `convert` are what is seen, `deeds` what it does,
  and `desk` runs the windows.
- `tools`: generators of the tables in the source, and `stage.py`, a small compositor that runs the
  program without a screen, plays keys and clicks, takes pictures and measures memory.

## License

GPL-3.0-or-later, like GNOME Calculator, from which the interface files, algorithms, tests and unit
definitions derive. Copyright of the original: its authors, The GNOME Project.
