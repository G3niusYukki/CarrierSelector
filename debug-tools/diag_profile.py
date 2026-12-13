"""Detailed layout profiling for platform diagnostics (temporary)."""
import pathlib, sys
DEBUG_TOOLS_ROOT=pathlib.Path(__file__).resolve().parents[1]
if str(DEBUG_TOOLS_ROOT) not in sys.path:sys.path.insert(0,str(DEBUG_TOOLS_ROOT))
import cProfile
import collections
import gc
import io
import json
import pstats
import resource
import sys
import time
import tkinter as tk
from tkinter import Grid, Misc, Pack

from gui_app import RoundedPanel, Window
from gui_backend import Engine
from test_gui_backend import FakeCore

COUNTS = collections.Counter()
TIMES = collections.Counter()
ERRORS = []
SAMPLES = []


def wrap(cls, name, kind):
    original = getattr(cls, name)

    def wrapper(*args, **kwargs):
        caller = sys._getframe(1).f_code.co_name
        key = (kind, caller)
        COUNTS[key] += 1
        start = time.perf_counter()
        try:
            return original(*args, **kwargs)
        finally:
            TIMES[key] += time.perf_counter() - start

    setattr(cls, name, wrapper)


def wrap_app(app, name):
    original = getattr(app, name)

    def wrapper(*args, **kwargs):
        caller = sys._getframe(1).f_code.co_name
        COUNTS[('app', name)] += 1
        if name == '_reflow_page' and args:
            page = args[0]
            before = app._fit_signature.get(page)
            start = time.perf_counter()
            result = original(*args, **kwargs)
            TIMES[('app', f'{name}:{page}')] += time.perf_counter() - start
            if app._fit_signature.get(page) == before and app._layout_dirty is not None:
                COUNTS[('app', f'reflow_cache_hit:{page}')] += 1
            return result
        start = time.perf_counter()
        try:
            return original(*args, **kwargs)
        finally:
            TIMES[('app', name)] += time.perf_counter() - start

    setattr(app, name, wrapper)


def section():
    return {f'{kind}:{caller}': {'count': count,
                                 'ms': round(TIMES[(kind, caller)] * 1000, 1)}
            for (kind, caller), count in COUNTS.items()
            if kind == 'app' or count > 200}


def main():
    for cls, name, kind in (
            (Misc, 'after_idle', 'schedule-idle'),
            (Misc, 'after', 'schedule-timer'),
            (Misc, 'update_idletasks', 'update-idletasks'),
            (Misc, 'update', 'update'),
            (Grid, 'grid', 'grid'),
            (Grid, 'grid_configure', 'grid'),
            (Pack, 'pack', 'pack'),
            (Pack, 'pack_configure', 'pack')):
        wrap(cls, name, kind)

    core = FakeCore()
    root = tk.Tk()
    root.geometry('1200x780+60+60')
    root.report_callback_exception = lambda *a: ERRORS.append(repr(a))
    app = Window(root, Engine(core), autoload=False)
    app.set_view(app.engine.refresh())
    for name in ('_reflow_page', '_apply_canvas_scroll', '_finish_canvas_scroll',
                 '_flush_scrollbar', '_request_scrollbar', '_panel_idle',
                 '_flush_panels', '_arm_panels', '_request_panel',
                 '_schedule_reflow'):
        wrap_app(app, name)

    configure_events = collections.Counter()

    def on_configure(event):
        configure_events[event.widget.winfo_class()] += 1

    root.bind_all('<Configure>', on_configure, add='+')

    def hosts():
        return {name: (host.winfo_reqwidth(), host.winfo_reqheight())
                for name, host in app.page_hosts.items()}

    def pump(label, rounds=4):
        for index in range(rounds):
            before = hosts()
            start = time.perf_counter()
            root.update_idletasks()
            idle = time.perf_counter()
            root.update()
            end = time.perf_counter()
            after = hosts()
            changed = [name for name in before if before[name] != after[name]]
            state = {
                'label': label,
                'round': index,
                'idle_ms': round((idle - start) * 1000, 1),
                'update_ms': round((end - idle) * 1000, 1),
                'host_requests_changed': changed,
                'page_jobs': str(app._page_scroll_job),
                'all_jobs': str(app._all_pages_job),
                'height_jobs': len(app._height_jobs),
                'scrollbar_jobs': len(app._scrollbar_jobs),
                'panel_job': str(app._panel_job),
                'panel_dirty': len(app._panel_dirty),
                'dirty_pages': sorted(app._layout_dirty),
            }
            SAMPLES.append(state)
            print('SAMPLE ' + json.dumps(state, ensure_ascii=False), flush=True)

    COUNTS.clear(); TIMES.clear()
    pump('startup', 3)
    baseline = {'samples': list(SAMPLES), 'counters': section(),
                'configure_events': dict(configure_events),
                'rss_kb': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    print('BASELINE ' + json.dumps(baseline, ensure_ascii=False), flush=True)

    SAMPLES.clear(); COUNTS.clear(); TIMES.clear(); configure_events.clear()
    start = time.perf_counter()
    app.font_size.set(18)
    app.configure_style()
    configure_ms = round((time.perf_counter() - start) * 1000, 1)

    profiler = cProfile.Profile()
    profiler.enable()
    start = time.perf_counter()
    root.update_idletasks()
    idle = time.perf_counter()
    root.update()
    end = time.perf_counter()
    profiler.disable()
    stream = io.StringIO()
    pstats.Stats(profiler, stream=stream).sort_stats('cumulative').print_stats(18)
    print('PROFILE_IDLE ' + json.dumps(
        {'configure_ms': configure_ms,
         'idle_ms': round((idle - start) * 1000, 1),
         'update_ms': round((end - idle) * 1000, 1),
         'top': stream.getvalue().splitlines()[-22:]}, ensure_ascii=False), flush=True)
    pump('font18', 3)
    font_report = {'samples': list(SAMPLES), 'counters': section(),
                   'configure_events': dict(configure_events),
                   'rss_kb': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    print('FONT18 ' + json.dumps(font_report, ensure_ascii=False), flush=True)

    SAMPLES.clear(); COUNTS.clear(); TIMES.clear()
    width, height = root.minsize()
    root.geometry(f'{width}x{height}')
    pump('minimum', 3)
    resize_report = {'samples': list(SAMPLES), 'counters': section(),
                     'configure_events': dict(configure_events)}
    print('MINIMUM ' + json.dumps(resize_report, ensure_ascii=False), flush=True)

    SAMPLES.clear(); COUNTS.clear(); TIMES.clear()
    for index in range(6):
        app.font_size.set(11 if index % 2 else 18)
        app.configure_style()
        app.theme.set('dark' if index % 2 else 'light')
        app.configure_style()
        root.geometry('1200x780' if index % 2 else f'{width}x{height}')
        pump(f'cycle{index}', 2)
    final = {
        'samples': SAMPLES[-2:],
        'counters': section(),
        'callback_errors': len(ERRORS),
        'objects': len(gc.get_objects()),
        'rss_kb': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        'pending': {
            'page': str(app._page_scroll_job),
            'all': str(app._all_pages_job),
            'heights': len(app._height_jobs),
            'scrollbars': len(app._scrollbar_jobs),
            'panel': str(app._panel_job),
            'panel_dirty': len(app._panel_dirty),
        },
        'panels_pending_draw': sum(1 for panel in app.rounded_panels
                                   if getattr(panel, '_draw_pending', False)),
    }
    print('FINAL ' + json.dumps(final, ensure_ascii=False), flush=True)

    app.stop_timers()
    for _ in range(3):
        root.update_idletasks(); root.update()
    print('DESTROY_OK callback_errors=%d' % len(ERRORS), flush=True)
    root.destroy()


main()
