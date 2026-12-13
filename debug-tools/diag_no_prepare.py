"""Compare font/theme changes with and without page preparation (temporary)."""
import pathlib, sys
DEBUG_TOOLS_ROOT=pathlib.Path(__file__).resolve().parents[1]
if str(DEBUG_TOOLS_ROOT) not in sys.path:sys.path.insert(0,str(DEBUG_TOOLS_ROOT))
import collections
import json
import time
import tkinter as tk

from gui_app import Window
from gui_backend import Engine
from test_gui_backend import FakeCore


def pump(root, rounds=3):
    for _ in range(rounds):
        root.update_idletasks()
        root.update()


def run(prepare, mode):
    core = FakeCore()
    root = tk.Tk()
    root.geometry('1200x780+60+60')
    app = Window(root, Engine(core), autoload=False)
    app.set_view(app.engine.refresh())
    start = time.perf_counter()
    pump(root, 4)
    startup_ms = round((time.perf_counter() - start) * 1000, 1)

    if not prepare:
        for name in ('_apply_all_pages', '_schedule_reflow', '_sync_page_scroll',
                     '_apply_active_page', '_reflow_page'):
            setattr(app, name, lambda *a, **k: None)
        for attr in ('_page_scroll_job', '_page_scroll_correction',
                     '_all_pages_job', '_all_pages_correction'):
            job = getattr(app, attr, None)
            if job is not None:
                root.after_cancel(job)
                setattr(app, attr, None)

    configure_events = collections.Counter()

    def on_configure(event):
        configure_events[event.widget.winfo_class()] += 1

    binding = root.bind_all('<Configure>', on_configure, add='+')
    if mode == 'font':
        app.font_size.set(18)
    else:
        app.theme.set('dark')
    start = time.perf_counter()
    app.configure_style()
    configure_ms = round((time.perf_counter() - start) * 1000, 1)
    start = time.perf_counter()
    root.update_idletasks()
    idle_ms = round((time.perf_counter() - start) * 1000, 1)
    start = time.perf_counter()
    root.update()
    update_ms = round((time.perf_counter() - start) * 1000, 1)
    pending = {
        'page': app._page_scroll_job, 'all': app._all_pages_job,
        'heights': len(app._height_jobs),
        'scrollbars': len(app._scrollbar_jobs),
        'panels': len(app._panel_dirty),
    }
    report = {'prepare': prepare, 'mode': mode, 'startup_ms': startup_ms,
              'configure_ms': configure_ms, 'idle_ms': idle_ms,
              'update_ms': update_ms, 'events': sum(configure_events.values()),
              'by_class': dict(configure_events), 'pending': pending}
    print('COMPARE ' + json.dumps(report, ensure_ascii=False, default=str), flush=True)
    root.unbind_all('<Configure>')
    app.stop_timers()
    for _ in range(2):
        try:
            root.update_idletasks(); root.update()
        except tk.TclError:
            break
    try:
        root.destroy()
    except tk.TclError:
        pass


for prepare in (True, False):
    for mode in ('font', 'theme'):
        run(prepare, mode)
