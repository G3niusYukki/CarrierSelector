"""Temporary timing probe for platform layout diagnostics."""
import pathlib, sys
DEBUG_TOOLS_ROOT=pathlib.Path(__file__).resolve().parents[1]
if str(DEBUG_TOOLS_ROOT) not in sys.path:sys.path.insert(0,str(DEBUG_TOOLS_ROOT))
import time
import tkinter as tk
from gui_app import RoundedPanel, Window
from gui_backend import Engine
from test_gui_backend import FakeCore


def ms(start):
    return round((time.perf_counter() - start) * 1000, 1)


def main():
    root = tk.Tk()
    root.geometry('1200x780+60+60')
    start = time.perf_counter()
    app = Window(root, Engine(FakeCore()), autoload=False)
    app.set_view(app.engine.refresh())
    print('construct_ms', ms(start), flush=True)

    stats = {'measure_calls': 0, 'measured_chars': 0, 'refits': {}}
    original_measure = app._measure_text
    original_reflow = app._reflow_page

    def measure(text, limit=None):
        stats['measure_calls'] += 1
        stats['measured_chars'] += len(text)
        return original_measure(text, limit)

    def reflow(name):
        start = time.perf_counter()
        original_reflow(name)
        stats['refits'][name] = round(stats['refits'].get(name, 0.0)
                                      + ms(start), 1)

    app._measure_text = measure
    app._reflow_page = reflow
    draw_stats = {'calls': 0, 'total_ms': 0.0, 'sizes': {}}
    original_draw = RoundedPanel._draw

    def draw(panel, _event=None, settled=False):
        start = time.perf_counter()
        result = original_draw(panel, _event, settled=settled)
        spent = ms(start)
        size = (panel.winfo_width(), panel.winfo_height())
        draw_stats['calls'] += 1
        draw_stats['total_ms'] = round(draw_stats['total_ms'] + spent, 1)
        draw_stats['sizes'][size] = draw_stats['sizes'].get(size, 0) + 1
        return result

    RoundedPanel._draw = draw

    def pump(label, rounds):
        for index in range(rounds):
            start = time.perf_counter()
            root.update_idletasks()
            idle = time.perf_counter()
            root.update()
            end = time.perf_counter()
            print(label, index,
                  'idle_ms', round((idle - start) * 1000, 1),
                  'update_ms', round((end - idle) * 1000, 1),
                  'jobs', app._all_pages_job, app._page_scroll_job,
                  'heights', len(app._height_jobs),
                  'scrollbars', len(app._scrollbar_jobs),
                  flush=True)

    pump('startup', 3)
    print('startup_draws', draw_stats, flush=True)

    app.show_page('Пакеты')
    width, height = root.minsize()
    root.geometry(f'{width}x{height}')
    pump('minimum11', 3)
    wrap = app.catalog_viewport
    print('minimum11_state',
          'canvas', app.host_canvas.winfo_width(),
          'page_req', app.page_host.winfo_reqwidth(),
          'hscroll', app.host_hscroll.winfo_ismapped(),
          'fit', app._fit_signature.get('Пакеты'),
          'applied', app._layout_applied.get('Пакеты'),
          'catalog_req', wrap.winfo_reqwidth(),
          'catalog_actual', wrap.winfo_width(),
          flush=True)

    app.show_page('Журнал операций')
    pump('journal11', 3)
    journal = app.log_folder_button.master
    print('journal11_state',
          'canvas', app.host_canvas.winfo_width(),
          'page_req', app.page_host.winfo_reqwidth(),
          'hscroll', app.host_hscroll.winfo_ismapped(),
          'tools_req', journal.winfo_reqwidth(),
          flush=True)

    app.font_size.set(18)
    start = time.perf_counter()
    app.configure_style()
    print('configure18_ms', ms(start), flush=True)
    pump('font18', 5)
    print('font18_draws', draw_stats, flush=True)

    for page,label in (('Настройки','settings18'),('Журнал операций','journal18'),
                       ('Загрузка пакетов','download18')):
        app.show_page(page); pump(label,3)
        canvas=app.host_canvas; host=app.page_host
        print(label+'_state','canvas',canvas.winfo_width(),canvas.winfo_height(),
              'page_req',host.winfo_reqwidth(),host.winfo_reqheight(),
              'item_h',canvas.itemcget(app.page_host_window,'height'),
              'hscroll',app.host_hscroll.winfo_ismapped(),
              'fit',app._fit_signature.get(page),
              'applied',app._layout_applied.get(page),flush=True)
        panel=host.winfo_children()[0] if host.winfo_children() else None
        if panel is not None:
            for child in panel.winfo_children():
                try:info=child.pack_info()
                except Exception:info={}
                print(' child',child.winfo_class(),'y',child.winfo_y(),
                      'h',child.winfo_height(),'req',child.winfo_reqwidth(),
                      child.winfo_reqheight(),'pack',{k:info.get(k) for k in ('side','fill','expand','pady')},flush=True)
        if page=='Настройки':
            for i,b in enumerate(getattr(app,'theme_buttons',{}).values()):
                print(' theme',i,'req',b.winfo_reqwidth(),'grid',{k:b.grid_info().get(k) for k in ('row','column','columnspan')},flush=True)
            for name in ('font_row','font_preview','theme_row'):
                w=getattr(app,name,None)
                if w is not None:print(' named',name,'req',w.winfo_reqwidth(),w.winfo_reqheight(),flush=True)
        if page=='Журнал операций':
            tools=app.log_folder_button.master
            print(' tools_req',tools.winfo_reqwidth(),tools.winfo_reqheight(),'height',tools.winfo_height(),flush=True)
            for b in tools.grid_slaves():
                print('  button',repr(str(b.cget('text'))[:28]),'req',b.winfo_reqwidth(),b.winfo_reqheight(),
                      'grid',{k:b.grid_info().get(k) for k in ('row','column','columnspan')},flush=True)
            print(' log_text_h',app.log_text.winfo_height(),flush=True)
        if page=='Загрузка пакетов':
            footer=app.page_footer_frames[page]
            print(' footer_req',footer.winfo_reqwidth(),footer.winfo_reqheight(),'height',footer.winfo_height(),flush=True)
            for child in footer.winfo_children():
                print('  footer_child',child.winfo_class(),child.winfo_reqwidth(),child.winfo_reqheight(),
                      child.winfo_height(),flush=True)
            for b in (app.download_button,app.cancel_button,app.progress_slot):
                print('  ctl',repr(str(b)),'req',b.winfo_reqwidth(),b.winfo_reqheight(),
                      'grid',{k:b.grid_info().get(k) for k in ('row','column','columnspan')},flush=True)

    app._fit_signature.clear()
    start = time.perf_counter()
    for name in app.pages:
        app._reflow_page(name)
    print('direct_refit_total_ms', ms(start), stats, flush=True)

    wrap = getattr(app, 'catalog_viewport', None)
    if wrap is not None:
        print('catalog_width', wrap.cget('width'),
              'propagate', wrap.grid_propagate(),
              'req', wrap.winfo_reqwidth(),
              'actual', wrap.winfo_width(), flush=True)
    print('applied', dict(app._layout_applied), flush=True)
    root.destroy()


main()
