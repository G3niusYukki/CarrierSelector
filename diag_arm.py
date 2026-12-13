"""Paired trace: theme invalidation -> Pакеты vs -> Настройки on macOS ARM."""
import json
import time

from gui_app import RoundedPanel, Window
from virtual_iphone_bench import VirtualIPhoneBench


def settle(root):
    root.update_idletasks()
    root.update()


counters = {}


def wrap(cls, name):
    original = getattr(cls, name)

    def timed(self, *args, **kwargs):
        started = time.perf_counter()
        cpu = time.process_time()
        try:
            return original(self, *args, **kwargs)
        finally:
            row = counters.setdefault(name, [0, 0.0, 0.0])
            row[0] += 1
            row[1] += time.perf_counter() - started
            row[2] += time.process_time() - cpu

    setattr(cls, name, timed)


for method in ('_reflow_page', '_apply_active_page', '_apply_canvas_scroll',
               '_finish_canvas_scroll', 'resize_columns', 'render_rows',
               '_flush_panels', '_refresh_heading_rules', '_display_page'):
    if hasattr(Window, method):
        wrap(Window, method)
wrap(RoundedPanel, '_draw')

with VirtualIPhoneBench(visible=False) as bench:
    root = bench.root_window
    app = bench.app
    root.deiconify()
    root.geometry('1220x700+20+20')
    settle(root)
    for name in app.pages:
        app.show_page(name)
        settle(root)

    for target in ('Пакеты', 'Настройки'):
        for mode in ('cold', 'warm'):
            app.show_page('RESET')
            settle(root)
            if mode == 'cold':
                app.theme.set('light' if app.theme.get() != 'light' else 'dark')
                app.configure_style()
                settle(root)
            counters.clear()
            started = time.perf_counter()
            cpu_started = time.process_time()
            app.show_page(target)
            shown = time.perf_counter()
            root.update_idletasks()
            idle = time.perf_counter()
            root.update()
            done = time.perf_counter()
            cpu_done = time.process_time()
            print(json.dumps({
                'target': target,
                'mode': mode,
                'dirty': target in app._layout_dirty,
                'fit_signature': target in app._fit_signature,
                'show_ms': round((shown - started) * 1000, 1),
                'idle_ms': round((idle - shown) * 1000, 1),
                'update_ms': round((done - idle) * 1000, 1),
                'total_ms': round((done - started) * 1000, 1),
                'cpu_ms': round((cpu_done - cpu_started) * 1000, 1),
                'calls': {key: [value[0], round(value[1] * 1000, 1),
                                round(value[2] * 1000, 1)]
                          for key, value in sorted(counters.items())},
            }, ensure_ascii=False), flush=True)
