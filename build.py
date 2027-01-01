"""Build the public installer without bundling third-party binaries."""
from pathlib import Path
import hashlib
import zipfile

base = Path(__file__).resolve().parent
src = base / 'toolbox'
names = 'Install.sh LICENSE LICENSE-loader README.txt app.py askpass deploy.py fetch.py game.py install_release.sh plugin_loader.service start'.split()
files = {name: (src / name).read_bytes() for name in names}
manifest = ''.join(hashlib.sha256(data).hexdigest() + '  ' + name + '\n' for name, data in files.items())
files['SHA256SUMS'] = manifest.encode()
(src / 'SHA256SUMS').write_bytes(files['SHA256SUMS'])
out = base / 'dist'
out.mkdir(exist_ok=True)
archive = out / 'DeckToolbox-2.0.0.zip'
with zipfile.ZipFile(archive, 'w') as z:
    for name, data in files.items():
        entry = zipfile.ZipInfo('DeckToolbox/' + name)
        entry.external_attr = (0o100755 if name in ('Install.sh', 'askpass', 'start') else 0o100644) << 16
        z.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED)
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
(out / 'SHA256SUMS').write_text(hashlib.sha256(archive.read_bytes()).hexdigest() + '  ' + archive.name + '\n')
