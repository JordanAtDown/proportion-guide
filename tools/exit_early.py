"""Run a script or a module, and leave without tearing Python down.

exit_early.py -m MODULE [ARGS...]
exit_early.py SCRIPT [ARGS...]

The `bpy` 4.2 module segfaults as Python exits once a property with an `update` callback has been
registered, after the program has run. Leaving at once keeps the exit code of the program itself:
a failure, or a crash while it runs, still shows.
"""

import os
import runpy
import sys
import traceback


def run(args):
    """The exit status of the program described by `args`."""
    try:
        if args[0] == "-m":
            sys.argv = args[1:]
            sys.path[0] = os.getcwd()
            runpy.run_module(args[1], run_name="__main__", alter_sys=True)
        else:
            sys.argv = args
            sys.path[0] = os.path.dirname(os.path.abspath(args[0]))
            runpy.run_path(args[0], run_name="__main__")
    except SystemExit as stop:
        if stop.code is None or isinstance(stop.code, int):
            return stop.code or 0
        print(stop.code, file=sys.stderr)
        return 1
    except BaseException:
        traceback.print_exc()
        return 1
    return 0


status = run(sys.argv[1:])
sys.stdout.flush()
sys.stderr.flush()
os._exit(status)
