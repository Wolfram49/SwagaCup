"""Non-invasive resource check. Missing measurement is not a benchmark."""
import ctypes
import os

def free_memory_gib():
    if os.name=='nt':
        class Memory(ctypes.Structure):
            _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(n,ctypes.c_ulonglong) for n in ('total','avail','page_total','page_avail','virt_total','virt_avail','extended')]
        m=Memory();m.length=ctypes.sizeof(m)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):return m.avail/(1024**3)
    else:
        try:
            with open('/proc/meminfo',encoding='ascii') as f:
                for line in f:
                    if line.startswith('MemAvailable:'):return int(line.split()[1])/(1024**2)
        except (OSError,ValueError):pass
    return None
