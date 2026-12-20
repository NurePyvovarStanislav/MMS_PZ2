"""Перевірка зразків через той самий обробник, що й у браузері."""
import sys
from importlib.metadata import version
from pathlib import Path
from sound import convert, SpeechError

if __name__ == '__main__':
    print('Python',sys.version.split()[0],'PocketSphinx',version('pocketsphinx'))
    for name, keyword in [('renew','renew'), ('catalog','catalog'),
                          ('operator','operator'), ('hours','time')]:
        audio = Path(__file__).parent / 'samples' / (name + '.wav')
        try:
            text = convert(audio.read_bytes(), 'txt', 128).decode()
        except SpeechError as error:
            print('ERROR', str(error).split()[0], '- run repair.bat')
            sys.exit(1)
        print(name, '->', text, flush=True)
        if keyword not in text.lower():
            sys.exit('Unexpected recognition result: '+name)
    print('OK: 4/4 commands')
