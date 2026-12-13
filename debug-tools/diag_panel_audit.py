"""Panel Hold robustness audit (temporary)."""
import pathlib, sys
DEBUG_TOOLS_ROOT=pathlib.Path(__file__).resolve().parents[1]
if str(DEBUG_TOOLS_ROOT) not in sys.path:sys.path.insert(0,str(DEBUG_TOOLS_ROOT))
import collections
import gc
import resource
import time
import tkinter as tk

from gui_app import Window
from gui_backend import Engine
from test_gui_backend import FakeCore

counts = collections.Counter()
errors = []


def build(root):
    root.geometry('1200x780+60+60')
    root.report_callback_exception = lambda *a: errors.append(repr(a))
    app = Window(root, Engine(FakeCore()), autoload=False)
    app.set_view(app.engine.refresh())
    for name in ('_arm_panels', '_panel_idle', '_flush_panels', '_request_panel'):
        original = getattr(app, name)

        def wrapper(*a, _o=original, _n=name, **k):
            counts[_n] += 1
            return _o(*a, **k)

        setattr(app, name, wrapper)
    return app


def pump(root, app, rounds=6):
    for _ in range(rounds):
        root.update_idletasks()
        root.update()


def pending(app):
    return (app._panel_job is not None or bool(app._panel_dirty)
            or bool(app._height_jobs) or bool(app._scrollbar_jobs)
            or bool(app._scrollbar_visibility))


def main():
    root = tk.Tk()
    app = build(root)
    pump(root, app)
    print('startup_pending', pending(app), dict(counts), flush=True)

    per_cycle = []
    width, height = root.minsize()
    for index in range(20):
        before = dict(counts)
        app.font_size.set(11 if index % 2 else 18)
        app.configure_style()
        app.theme.set('dark' if index % 2 else 'light')
        app.configure_style()
        root.geometry('1200x780' if index % 2 else f'{width}x{height}')
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline and pending(app):
            root.update_idletasks()
            root.update()
        delta = {name: counts[name] - before.get(name, 0)
                 for name in ('_arm_panels', '_panel_idle', '_flush_panels')}
        lost = sum(1 for panel in app.rounded_panels
                   if getattr(panel, '_draw_pending', False))
        per_cycle.append({'cycle': index, 'delta': delta, 'lost': lost,
                          'pending': pending(app)})

    print('cycles', per_cycle[-4:], flush=True)
    print('max_arm', max(c['delta']['_arm_panels'] for c in per_cycle),
          'max_flush', max(c['delta']['_flush_panels'] for c in per_cycle),
          'any_pending', any(c['pending'] for c in per_cycle),
          'any_lost', any(c['lost'] for c in per_cycle), flush=True)
    print('rss_kb_after_cycles', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
          'objects', len(gc.get_objects()), 'errors', len(errors), flush=True)
    app.close()
    for _ in range(3):
        try:
            root.update_idletasks(); root.update()
        except tk.TclError:
            break
    print('close_errors', len(errors), flush=True)
    try:
        root.destroy()
    except tk.TclError:
        pass

    # Destroy while a panel draw is still held.
    errors.clear(); counts.clear()
    root = tk.Tk()
    app = build(root)
    pump(root, app, 2)
    app.font_size.set(18)
    app.configure_style()
    for _ in range(2):
        root.update_idletasks(); root.update()
    app.close()
    for _ in range(3):
        try:
            root.update_idletasks(); root.update()
        except tk.TclError:
            break
    print('destroy_while_dirty_errors', len(errors), flush=True)
    try:
        root.destroy()
    except tk.TclError:
        pass


main()
