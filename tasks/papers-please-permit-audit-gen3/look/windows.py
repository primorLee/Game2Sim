"""Counts the windows that a process has on a Mac, seen or not. Nothing is read from them but the number of the process that owns them.

On a Mac, MuJoCo 4.2.0 leaves a hidden window behind whenever the size of the viewport changes, and thousands of them slow the whole computer
down. look/view.py keeps to one size and says more. This count is the alarm in case that is not enough. Windows go away when their process ends.
"""

import ctypes
import os
import sys

MOST = 10  # of one process. One that draws should have two: one of the renderer itself and one for the pictures
NUMBER_INT = 9  # kCFNumberIntType


def count(process=None):
    """How many windows the process has, or None where they cannot be counted."""
    if sys.platform != "darwin":
        return None
    process = os.getpid() if process is None else process
    try:
        graphics = ctypes.CDLL("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")
        core = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
        pointer = ctypes.c_void_p
        for call, gives, takes in (
            (graphics.CGWindowListCopyWindowInfo, pointer, [ctypes.c_uint32, ctypes.c_uint32]), (core.CFArrayGetCount, ctypes.c_long, [pointer]),
            (core.CFArrayGetValueAtIndex, pointer, [pointer, ctypes.c_long]), (core.CFDictionaryGetValue, pointer, [pointer, pointer]),
            (core.CFNumberGetValue, ctypes.c_bool, [pointer, ctypes.c_long, pointer]), (core.CFRelease, None, [pointer]),
        ):
            call.restype, call.argtypes = gives, takes
        owner = pointer.in_dll(graphics, "kCGWindowOwnerPID")
        every = graphics.CGWindowListCopyWindowInfo(0, 0)  # all windows, also those that are not on the screen
        if not every:
            return None
        found, number = 0, ctypes.c_int()
        for i in range(core.CFArrayGetCount(every)):
            told = core.CFDictionaryGetValue(core.CFArrayGetValueAtIndex(every, i), owner)
            if told and core.CFNumberGetValue(told, NUMBER_INT, ctypes.byref(number)):
                found += number.value == process
        core.CFRelease(every)
        return found
    except (OSError, AttributeError, ValueError):
        return None
