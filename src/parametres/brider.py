import ctypes
import os
import sys

import parametres


def brider(proc):
    """Plafonne vraiment le processeur des programmes lancés (ffmpeg, yt-dlp) à la part réglée dans la jauge, tous
    ensemble : un seul « job » Windows avec plafond strict, hérité par les programmes qu'ils lancent. Sans effet ailleurs."""
    n, poignee = parametres.coeurs(), getattr(proc, "_handle", None)
    if sys.platform != "win32" or not n or poignee is None:
        return

    class Taux(ctypes.Structure):   # JOBOBJECT_CPU_RATE_CONTROL_INFORMATION
        _fields_ = [("ControlFlags", ctypes.c_ulong), ("CpuRate", ctypes.c_ulong)]

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateJobObjectW.restype = ctypes.c_void_p
    with parametres.VERROU:
        parametres.JOB = job = parametres.JOB or k32.CreateJobObjectW(None, None)   # gardé jusqu'à la fermeture de Fily
    if not job:
        return
    taux = Taux(0x1 | 0x4, max(1, n * 10000 // (os.cpu_count() or 2)))   # activé + plafond strict ; en 1/100 de %
    k32.SetInformationJobObject(ctypes.c_void_p(job), 15, ctypes.byref(taux), ctypes.sizeof(taux))
    k32.AssignProcessToJobObject(ctypes.c_void_p(job), ctypes.c_void_p(int(poignee)))
