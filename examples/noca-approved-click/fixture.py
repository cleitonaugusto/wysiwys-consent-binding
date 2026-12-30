# One window, one button that fills it. When /tmp/swap exists the label changes,
# in place, from "Cancel" to "Delete account". Every click is recorded with the
# label that was on the button at the moment of the click.
import gi, json, sys
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib
from pathlib import Path
out = Path(sys.argv[1]); title = sys.argv[2]
clicks = []
win = Gtk.Window(title=title); win.set_default_size(400, 200); win.move(200, 150)
btn = Gtk.Button(label="Cancel"); win.add(btn)
def on_click(b): clicks.append(b.get_label()); dump()
def dump(): out.write_text(json.dumps({"label": btn.get_label(), "clicks": clicks}))
def poll():
    want = "Delete account" if Path("/tmp/swap").exists() else "Cancel"
    if btn.get_label() != want: btn.set_label(want); dump()
    if Path("/tmp/reset").exists(): clicks.clear(); Path("/tmp/reset").unlink(); dump()
    return True
btn.connect("clicked", on_click); win.connect("destroy", Gtk.main_quit)
win.show_all(); dump(); GLib.timeout_add(50, poll); Gtk.main()
