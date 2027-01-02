"""Counts the windows of a process on a Mac, also those that nobody sees. Needs nothing but Python.

MuJoCo 4.2.0 opens another unseen window on a Mac whenever a picture has another width or height than the one before, and the old window
stays until the process ends. So look/view.py has one size for its whole life. This count finds out if windows pile up in spite of that.
"""

import ctypes
import os
import sys

MOST = 10  # a process that has more than this is stopped


def windows(process=None):
    """How many windows a process has, or this one. None where we cannot tell, which is everywhere but on a Mac."""
    if sys.platform != "darwin":
        return None
    try:
        graphics = ctypes.CDLL("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")
        core = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
        pointer, whole = ctypes.c_void_p, ctypes.c_long
        for function, gives, takes in ((graphics.CGWindowListCopyWindowInfo, pointer, [ctypes.c_uint32, ctypes.c_uint32]), (core.CFArrayGetCount, whole, [pointer]),
                                       (core.CFArrayGetValueAtIndex, pointer, [pointer, whole]), (core.CFDictionaryGetValue, pointer, [pointer, pointer]),
                                       (core.CFNumberGetValue, ctypes.c_ubyte, [pointer, whole, pointer]), (core.CFRelease, None, [pointer])):
            function.restype, function.argtypes = gives, takes
        owner = pointer.in_dll(graphics, "kCGWindowOwnerPID")
        every = graphics.CGWindowListCopyWindowInfo(0, 0)  # 0: all windows of all programs, on the screen or not
        if not every:
            return None
        count, number, process = 0, ctypes.c_int32(), process or os.getpid()
        for i in range(core.CFArrayGetCount(every)):
            value = core.CFDictionaryGetValue(core.CFArrayGetValueAtIndex(every, i), owner)
            if value and core.CFNumberGetValue(value, 3, ctypes.byref(number)):  # 3: a whole number of 32 bits
                count += number.value == process
        core.CFRelease(every)
        return count
    except (OSError, AttributeError, ValueError):
        return None
