#!/usr/bin/env python3
"""Write src/ui/markup.blood from GNOME Calculator's compiled interface files.

usage: gen_ui.py DIR
DIR holds what `gresource extract /usr/bin/gnome-calculator` gives for every resource.

Templates become plain objects (their root gets the id "root"), signals and property bindings go
(Blood connects them), and the custom widgets are replaced by the stock widgets they derive from.
"""
import pathlib
import re
import sys
import xml.etree.ElementTree as ET

src = pathlib.Path(sys.argv[1])
out = pathlib.Path(__file__).resolve().parent.parent / "src/ui/markup.blood"

CSS_NAMES = {"MathDisplay": "mathdisplay", "MathConverter": "mathconverter"}


def prop(name, value):
    e = ET.Element("property", name=name)
    e.text = value
    return e


def load(name):
    return ET.parse(src / f"{name}.ui").getroot()


def clean(node):
    templates = [t.get("class") for t in node.iter("template")]
    # What Blood has to connect to needs a name: that of its first handler.
    for e in node.iter("object"):
        signal = e.find("signal")
        if signal is not None and "id" not in e.attrib:
            e.set("id", signal.get("handler"))
    for parent in list(node.iter()):
        for child in list(parent):
            if child.tag in ("signal", "requires") or child.get("bind-source") in templates:
                parent.remove(child)
        if parent.get("class") == "AdwBreakpoint":
            parent.set("id", "narrow")


def plain(name):
    """The interface with its template turned into an object called "root"."""
    ui = load(name)
    clean(ui)
    for t in ui.findall("template"):
        css = CSS_NAMES.get(t.get("class"))
        t.tag = "object"
        t.set("class", {"MathPopover": "GtkPopover"}.get(t.get("parent"), t.get("parent")))
        t.set("id", "root")
        del t.attrib["parent"]
        for d in ui.findall("object"):
            if d.get("class").endswith("Dialog") and d is not t:
                ui.remove(d)
        if css:
            t.insert(0, prop("css-name", css))
    return ui


def dialogs(name):
    """The dialogs of a panel, apart from it: they are made when asked for."""
    ui = load(name)
    clean(ui)
    for d in ui.findall("object"):
        if d.get("class").endswith("Dialog"):
            holder = ET.Element("interface")
            ident = d.get("id")
            d.set("id", "root")
            for e in d.iter():
                if e.get("bind-source") == ident:
                    e.set("bind-source", "root")
            holder.append(d)
            yield ident, text(holder)


def body(name, ident):
    root = next(o for o in plain(name).findall("object") if o.get("id") == "root")
    root.set("id", ident)
    return root


def window():
    ui = plain("math-window")
    parents = {c: p for p in ui.iter() for c in p}
    display = body("math-display", "display")
    for e in display.iter("object"):
        if e.get("class") == "GtkSourceView":
            e.set("class", "GtkTextView")
            style = ET.SubElement(e, "style")
            ET.SubElement(style, "class", name="sourceview")
    # Nothing here is ever slow enough to need the spinner.
    up = {c: p for p in display.iter() for c in p}
    spinner = next(e for e in display.iter("object") if e.get("id") == "spinner")
    up[up[spinner]].remove(up[spinner])
    history = body("history-view", "history")
    history.insert(0, prop("overflow", "hidden"))
    buttons = ET.fromstring(
        '<object class="AdwBin" id="buttons"><property name="vexpand">false</property><property name="child"><object class="GtkStack" id="panels">'
        '<property name="hhomogeneous">false</property><property name="vhomogeneous">false</property>'
        "</object></property></object>")
    for cls, new in (("HistoryView", history), ("MathDisplay", display), ("MathButtons", buttons)):
        old = next(e for e in ui.iter("object") if e.get("class") == cls)
        holder = parents[old]
        holder.remove(old)
        holder.append(new)
    # The converter is made when first used.
    old = next(e for e in ui.iter("object") if e.get("class") == "MathConverter")
    box = parents[parents[old]]
    box.remove(parents[old])
    box.set("id", "content")
    return ui


def preferences():
    """Without the row for a completion list this program does not have."""
    ui = plain("math-preferences")
    up = {c: p for p in ui.iter() for c in p}
    row = next(e for e in ui.iter("object") if e.get("id") == "row_currency_completion")
    up[up[row]].remove(up[row])
    return ui


def text(ui):
    for e in ui.iter():
        if e.text is not None and not e.text.strip():
            e.text = None
        e.tail = None
    return ET.tostring(ui, encoding="unicode")


def css(name):
    s = (src / name).read_text()
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    return re.sub(r"\s*\n\s*", "\n", s).strip()


def literal(s):
    assert '"##' not in s
    return f'std.ffi.cstr_static(r##"{s}"##)'


files = [
    ("window", text(window())),
    ("history_entry", text(plain("history-entry"))),
    ("basic", text(plain("buttons-basic"))),
    ("advanced", text(plain("buttons-advanced"))),
    ("financial", text(plain("buttons-financial"))),
    ("programming", text(plain("buttons-programming"))),
    ("conversion", text(plain("buttons-conversion"))),
    ("converter", text(plain("math-converter"))),
    ("functions", text(plain("math-function-popover"))),
    ("variables", text(plain("math-variable-popover"))),
    ("preferences", text(preferences())),
    ("shortcuts", text(load("shortcuts-dialog"))),
    *dialogs("buttons-financial"),
    *dialogs("buttons-programming"),
    *dialogs("buttons-conversion"),
    ("style", css("style.css")),
    ("style_dark", css("style-dark.css")),
    ("style_hc", css("style-hc.css")),
]
with out.open("w") as f:
    f.write("// Generated by tools/gen_ui.py from GNOME Calculator's interface files; do not edit.\n"
            "// Copyright the GNOME Calculator authors, GPL-3.0-or-later.\n\nnamespace calc\n")
    for name, s in files:
        f.write(f"\npub fn markup_{name}() -> std.ffi.CStr {{\n    {literal(s)}\n}}\n")
print({n: len(s) for n, s in files})
