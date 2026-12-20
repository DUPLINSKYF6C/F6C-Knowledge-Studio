"""Explicit one-time removal of Knowledge Studio's old CPU model."""
from pathlib import Path
import os
import shutil


def remove_cpu(root):
    root = Path(root).resolve()
    cache = root / '.system' / 'models' / 'whisper'
    if cache.resolve() != cache or cache.is_symlink():
        raise RuntimeError('Neočakávaný odkaz na priečinok modelov.')
    for folder in cache.glob('models--*'):
        if folder.name.casefold() != 'models--systran--faster-whisper-large-v3':
            continue
        if folder.is_symlink() or not folder.is_dir():
            raise RuntimeError('Neočakávaný typ priečinka.')
        shutil.rmtree(folder)
        print('Odstránený model:', folder.name)
        return True
    print('Starý model Faster Whisper Large v3 sa v cache aplikácie nenašiel.')
    return False


if __name__ == '__main__':
    remove_cpu(os.environ['KNOWLEDGE_ROOT'])
