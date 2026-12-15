# NutriCore çalışma kuralları

Mehmet Doğcan Gündeş ile Türkçe çalış. Önemli değişikliklerde gerekçeyi, Python veya SQL davranışını ve nasıl test edildiğini açıkla. NutriCore eğitim ve karar desteği içindir. Klinik tanı üretme.

## Çalışma sırası

1. Git durumunu ve ilgili kodu, testleri, [mimariyi](ARCHITECTURE.md) ve [bilimsel kuralları](SCIENTIFIC_STANDARDS.md) incele. Kullanıcının mevcut değişikliklerini koru.
2. Yalnız istenen kapsamı uygula. [Yol haritası](ROADMAP.md) planı gösterir. Sürüm geliştirmesine ayrıca talep geldiğinde başla. Mimariyi koru, gereksiz bağımlılık ekleme ve izinsiz özellik kaldırma.
3. Yeni davranışlar için otomatik test ekle. Mevcut kontrolleri zayıflatma. Her güncellemeden sonra tüm testleri çalıştır. Değişen dosyaları, sonuçları, sınırlamaları ve bilimsel doğrulamanın kapsamını bildir.
4. Açık istek olmadan commit, push veya tag oluşturma. Git geçmişini değiştirme. Klinik verileri, veritabanlarını, yedekleri ve kişisel raporları depoya ekleme.

## Güvenli test

Windows ve Python 3.13 için proje kökünde PowerShell kullan. Testlerde kurgusal vakalar, tmp_path, tmp_path_factory veya bellek içi SQLite kullan. Aşağıdaki komut uygulama yüklenmeden önce geçici kökü ayarlar ve Python sqlite3 bağlantılarını sınırlar. pytest çıkış kodunu kontrol et.

```powershell
@'
import os, pathlib, sys, tempfile
with tempfile.TemporaryDirectory() as folder:
    root = pathlib.Path(folder).resolve()
    os.environ["LOCALAPPDATA"] = str(root)
    os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    def guard(event, args):
        if event == "sqlite3.connect" and str(args[0]) != ":memory:":
            raw = str(args[0])
            if raw.startswith("file:"):
                path = pathlib.Path.from_uri(raw.split("?", 1)[0])
            else:
                path = pathlib.Path(raw)
            if not path.resolve().is_relative_to(root):
                raise RuntimeError("SQLite outside test directory")
    sys.addaudithook(guard)
    import pytest
    sys.exit(pytest.main(["-q", "-p", "no:cacheprovider", "--basetemp", str(root / "pytest")]))
'@ | .\.venv\Scripts\python.exe -B -
```

Bu koruma yalnız bu Python sürecindeki sqlite3 bağlantılarını kapsar. Yeni testlerde dosya işlemlerini ve alt süreçleri ayrıca incele.

## Veri güvenliği

Gerçek `%LOCALAPPDATA%\NutriCore\foods.sqlite3` üzerinde test çalıştırma. Dosyayı silme, sıfırlama veya yeniden oluşturma. Şema değişikliğinden önce [geçiş planını](ARCHITECTURE.md#şema-geçişi) somutlaştır. Gerçek kayıtları test verisine dönüştürme.
