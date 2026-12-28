"""Current-user Windows DPAPI without a machine-wide fallback."""
import ctypes as ct


class Blob(ct.Structure):
    _fields_ = [("size", ct.c_uint32), ("data", ct.c_void_p)]


def protect(data, *, decrypt=False):
    """Windows current-user DPAPI, no UI and no machine-wide fallback."""
    if not isinstance(data, bytes) or not data:
        raise ValueError("Geçersiz korumalı veri.")
    if not hasattr(ct, "WinDLL"):
        raise ValueError("Kayıtlar Windows kullanıcı profili gerektirir.")
    api = ct.WinDLL("crypt32", use_last_error=True)
    call = api.CryptUnprotectData if decrypt else api.CryptProtectData
    call.argtypes = [ct.POINTER(Blob), ct.c_void_p, ct.POINTER(Blob), ct.c_void_p,
                     ct.c_void_p, ct.c_uint32, ct.POINTER(Blob)]
    call.restype = ct.c_int
    free = ct.WinDLL("kernel32").LocalFree
    free.argtypes = [ct.c_void_p]
    free.restype = ct.c_void_p
    raw = ct.create_string_buffer(data)
    source = Blob(len(data), ct.addressof(raw))
    result = Blob()
    if not call(ct.byref(source), None, None, None, None, 1, ct.byref(result)):
        raise ValueError("Kayıt korunamadı veya bu Windows profilinde açılamadı.")
    try:
        return ct.string_at(result.data, result.size)
    finally:
        free(result.data)
