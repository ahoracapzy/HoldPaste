"""Runs the window code of HoldPaste against a pretend tkinter, so typing mistakes, wrong names and
wrong arguments in the GUI code are caught on any computer (and in the tests) without a screen.

It cannot judge how the windows LOOK: that is what tools/smoke_gui.py is for (run it on Windows).
Run by tests/test_gui_mock.py in a separate process; prints "FAILS: []" when everything passed.
"""
import sys, os, tempfile, traceback
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
tmp = tempfile.mkdtemp()
# every way the app could find its data folder points to the throw-away folder (on Windows too!)
for _name in ("HOLDPASTE_DATA_DIR", "XDG_CONFIG_HOME", "APPDATA", "LOCALAPPDATA"):
    os.environ[_name] = tmp
tk = mock.MagicMock()
class Var:
    def __init__(self, master=None, value="", **kw): self.v = value
    def get(self): return self.v
    def set(self, v): self.v = v
    def trace_add(self, *a, **k): pass
tk.StringVar = tk.BooleanVar = tk.IntVar = Var
tk.TclError = type("TclError", (Exception,), {})
sub = {n: mock.MagicMock() for n in ("tkinter.ttk","tkinter.filedialog","tkinter.messagebox","tkinter.font","tkinter.scrolledtext")}
sys.modules["tkinter"] = tk; sys.modules.update(sub)
for k, v in sub.items(): setattr(tk, k.split(".")[1], v)
tk.Tk.return_value.winfo_screenwidth.return_value = 1920
tk.Tk.return_value.winfo_screenheight.return_value = 1080
class Widget(mock.MagicMock):
    """Any widget: numeric questions get numbers, everything else is a mock."""
    def _n(self, *a, **k): return 100
    winfo_width = winfo_height = winfo_reqwidth = winfo_reqheight = winfo_x = winfo_y = winfo_rootx = winfo_rooty = _n
    winfo_screenwidth = winfo_screenheight = winfo_pointerx = winfo_pointery = winfo_vrootx = winfo_vrooty = _n
    def winfo_exists(self): return True
    def winfo_fpixels(self, *a): return 96.0
    def tk_call(self, *a): return 1
tk.Tk.return_value = Widget()
tk.Toplevel.return_value = Widget()
for name in ("Frame","Label","Button","Entry","Text","Canvas","Checkbutton","Scrollbar","Menu","Radiobutton","Listbox"):
    getattr(tk,name).side_effect = lambda *a, **k: Widget()
def _combo(*a, **k):
    w = Widget(); w.current.return_value = 0; w.get.return_value = ""; return w
sub["tkinter.ttk"].Combobox.side_effect = _combo
tk.Text.side_effect = lambda *a, **k: (lambda w: (setattr(w.get, "return_value", ""), w)[1])(Widget())
tk.Entry.side_effect = lambda *a, **k: (lambda w: (setattr(w.get, "return_value", ""), w)[1])(Widget())
tk.Toplevel.side_effect = lambda *a, **k: Widget()
tk.Tk.side_effect = lambda *a, **k: Widget()
from holdpaste import app as appmod, mainwin, dialogs, i18n
a = appmod.App()
fails = []
def step(name, fn):
    try: fn(); print("OK  ", name)
    except Exception: fails.append(name); print("FAIL", name); traceback.print_exc()
step("show_main", a.show_main)
step("history on + recent window", lambda: (a.store.set("history", True), a.apply_history_setting(),
                                            a.history.add("x"), a.show_recent()))
step("recent window actions", lambda: (a.recent_window._copy("x"), a.recent_window._save("keep"),
                                       a.recent_window._remove("x"), a.recent_window._clear(), a.recent_window.close()))
step("panel with recent section", lambda: (a.history.add("again"), a.panel.show(), a.panel.hide()))
step("copy exactly (raw)", lambda: a.copy_snippet({"id": "", "text": "{{date}}", "raw": True}))
def ask():
    sid = a.store.add_snippet("", text="Hi {{ask:Name}}")
    done = []
    created = []
    real = appmod.AskDialog
    appmod.AskDialog = lambda root, asks, cb: created.append(real(root, asks, cb)) or created[-1]
    try:
        a.copy_snippet_async(a.store.get_snippet(sid), lambda ok, m: done.append(ok))
        created[0].vars["Name"].set("Sam")
        created[0]._ok()
    finally:
        appmod.AskDialog = real
    assert done == [True], done
step("ask dialog end to end", ask)
step("settings apply", lambda: mainwin.SettingsDialog(a.main)._apply())
step("welcome", lambda: dialogs.Welcome(a.main.win, a))
step("tray menu", lambda: (a.tray.__setattr__("_pystray", mock.MagicMock()), a.tray._menu()))
step("diagnostics copy", lambda: mainwin.SettingsDialog(a.main)._copy_diagnostics())
def imp():
    f = os.path.join(tmp, "in.txt")
    open(f, "w", encoding="utf-8").write("one\ntwo\n")
    sub["tkinter.filedialog"].askopenfilename.return_value = f
    d = mainwin.SettingsDialog(a.main)
    d._import()
    d._open_backups()
step("settings import + backup folder", imp)
for code, _ in i18n.languages():
    def lang(code=code):
        a.store.set("language", code); a.apply_language(); mainwin.SettingsDialog(a.main)
    step("language " + code, lang)
step("update banner", lambda: a.main.update_banner())
step("footer extras", lambda: a.main.refresh_extras())
print("FAILS:", fails)
sys.exit(1 if fails else 0)
