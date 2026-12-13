"""Verify the platform runtime before any diagnostic run."""
import pathlib, sys
DEBUG_TOOLS_ROOT=pathlib.Path(__file__).resolve().parents[1]
if str(DEBUG_TOOLS_ROOT) not in sys.path:sys.path.insert(0,str(DEBUG_TOOLS_ROOT))
import json
import os
import platform
import sys
import tkinter as tk

root = tk.Tk()
windowingsystem = str(root.tk.call('tk', 'windowingsystem'))
report = {
    'python': sys.version.split()[0],
    'executable': sys.executable,
    'machine': platform.machine(),
    'platform': platform.platform(),
    'tk_version': str(tk.TkVersion),
    'tcl_version': str(tk.TclVersion),
    'tk_patchlevel': str(root.tk.call('set', 'tk_patchLevel')),
    'tcl_patchlevel': str(root.tk.call('info', 'patchlevel')),
    'windowingsystem': windowingsystem,
    'cs_tcltk_prefix': os.environ.get('CS_TCLTK_PREFIX'),
    'tcl_library': os.environ.get('TCL_LIBRARY'),
    'tk_library': os.environ.get('TK_LIBRARY'),
    'runner_os': os.environ.get('RUNNER_OS'),
    'runner_arch': os.environ.get('RUNNER_ARCH'),
}
root.destroy()
print('ENV_REPORT ' + json.dumps(report, ensure_ascii=False), flush=True)

if os.environ.get('RUNNER_OS') == 'macOS':
    assert report['cs_tcltk_prefix'], 'CS_TCLTK_PREFIX is missing'
    assert windowingsystem == 'aqua', windowingsystem
elif os.environ.get('RUNNER_OS') == 'Windows':
    assert windowingsystem == 'win32', windowingsystem
assert report['tk_patchlevel'].startswith('9.0.5'), report['tk_patchlevel']
assert report['tcl_patchlevel'].startswith('9.0.5'), report['tcl_patchlevel']
print('ENV_OK', flush=True)
