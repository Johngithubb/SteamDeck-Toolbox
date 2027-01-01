"""Download pinned upstream components for local use."""
import hashlib
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
COMPONENTS = {
    'PluginLoader': (
        'https://github.com/SteamDeckHomebrew/decky-loader/releases/download/v4.0.0/PluginLoader',
        'e8f10df8b2f7e213c70edf64567575bcffffe361518b03b5b023f1e9688560b5'),
    'runtime.whl': (
        'https://files.pythonhosted.org/packages/59/7f/c5f601d3790a1e689cadda26fb273dee4eae830a0e8f47b804000896fe28/pygame_ce-2.5.9-cp314-cp314-manylinux2014_x86_64.manylinux_2_17_x86_64.whl',
        'cede42ded455999e678ef7593e6baed6274d0010b66c64f40fd5c44db4951205'),
}


def fetch(directory):
    for name, (url, expected) in COMPONENTS.items():
        target = directory / name
        if target.is_file() and not target.is_symlink() and hashlib.sha256(target.read_bytes()).hexdigest() == expected:
            continue
        with tempfile.TemporaryDirectory(dir=directory) as temp:
            path = Path(temp) / name
            subprocess.run(['curl', '-q', '-fL', '--proto', '=https', '--connect-timeout', '15',
                            '--max-time', '300', '--retry', '2', '-o', str(path), url], check=True)
            if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                raise ValueError('SHA-256 mismatch: ' + name)
            path.replace(target)


if __name__ == '__main__':
    fetch(ROOT)
