"""Current-user Windows DPAPI without a machine-wide fallback."""
import ctypes as ct
from functools import cache


class Blob(ct.Structure):
    _fields_ = [("size", ct.c_uint32), ("data", ct.c_void_p)]


@cache
def _bindings(loader):
    """Reuse only native functions. All input and output buffers remain per call."""
    api = loader("crypt32", use_last_error=True)
    for call in (api.CryptProtectData, api.CryptUnprotectData):
        call.argtypes = [ct.POINTER(Blob), ct.c_void_p, ct.POINTER(Blob), ct.c_void_p,
                         ct.c_void_p, ct.c_uint32, ct.POINTER(Blob)]
        call.restype = ct.c_int
    free = loader("kernel32").LocalFree
    free.argtypes = [ct.c_void_p]
    free.restype = ct.c_void_p
    return api, free


def protect(data, *, decrypt=False):
    """Windows current-user DPAPI, no UI and no machine-wide fallback."""
    if not isinstance(data, bytes) or not data:
        raise ValueError("Geçersiz korumalı veri.")
    if not hasattr(ct, "WinDLL"):
        raise ValueError("Kayıtlar Windows kullanıcı profili gerektirir.")
    api, free = _bindings(ct.WinDLL)
    call = api.CryptUnprotectData if decrypt else api.CryptProtectData
    raw = ct.create_string_buffer(data)
    source = Blob(len(data), ct.addressof(raw))
    result = Blob()
    if not call(ct.byref(source), None, None, None, None, 1, ct.byref(result)):
        raise ValueError("Kayıt korunamadı veya bu Windows profilinde açılamadı.")
    try:
        return ct.string_at(result.data, result.size)
    finally:
        free(result.data)
