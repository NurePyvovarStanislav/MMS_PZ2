"""Ізольований процес для англомовної моделі PocketSphinx."""
import os
import sys
from pathlib import Path


def main():
    try:
        import pocketsphinx
        from pocketsphinx import Decoder
    except (ImportError, OSError):
        return 10
    # Абсолютний шлях до пакета може містити кирилицю. Python відкриває
    # каталог через Unicode, а C-декодер отримує короткі відносні шляхи.
    package = Path(pocketsphinx.__file__).resolve().parent
    model = package / 'model'
    files = ('en-us/en-us/mdef', 'en-us/en-us.lm.bin', 'en-us/cmudict-en-us.dict')
    if not all((model / name).is_file() for name in files):
        model = Path(pocketsphinx.get_model_path())
    if not all((model / name).is_file() for name in files):
        return 11
    os.chdir(model)
    os.environ['POCKETSPHINX_PATH'] = '.'
    try:
        decoder = Decoder(hmm='en-us/en-us', lm='en-us/en-us.lm.bin',
                          dict='en-us/cmudict-en-us.dict', loglevel='ERROR')
    except (RuntimeError, ValueError, OSError):
        return 12
    try:
        raw = sys.stdin.buffer.read()
        decoder.start_utt()
        decoder.process_raw(raw, False, True)
        decoder.end_utt()
        hyp = decoder.hyp()
        if hyp:
            sys.stdout.buffer.write(hyp.hypstr.encode('utf-8'))
    except (RuntimeError, ValueError, OSError):
        return 13
    return 0


if __name__ == '__main__':
    sys.exit(main())
