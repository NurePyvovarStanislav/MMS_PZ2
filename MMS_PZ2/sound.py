"""Кодування, розпізнавання та вимірювання. Зовнішніх API немає."""
import io
import math
import sys
import wave
import subprocess
import tempfile
from array import array
from pathlib import Path

import imageio_ffmpeg

FORMATS = {
    'wav': ['-c:a', 'pcm_s16le'],
    'flac': ['-c:a', 'flac', '-compression_level', '5'],
    'mp3': ['-c:a', 'libmp3lame'],
    'm4a': ['-c:a', 'aac'],
    'opus': ['-c:a', 'libopus'],
}


def run(source, options, dest='pipe:1'):
    args = [imageio_ffmpeg.get_ffmpeg_exe(), '-nostdin', '-loglevel', 'error', '-y', '-protocol_whitelist',
            'file,pipe', '-i', str(source), '-map', '0:a:0', '-vn',
            '-map_metadata', '-1', '-t', '300', *options, str(dest)]
    return subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          timeout=90, check=True).stdout


def pcm(source, rate=48000, channels=2):
    return run(source, ['-ac', str(channels), '-ar', str(rate), '-f', 's16le'])


def encode(source, dest, rate=128):
    fmt = dest.suffix[1:]
    opts = FORMATS[fmt].copy()
    if fmt in ('mp3', 'm4a', 'opus'):
        if rate not in (64, 96, 128, 192):
            raise ValueError('Бітрейт поза переліком')
        opts += ['-b:a', str(rate) + 'k']
    run(source, ['-ar', '48000', '-ac', '2', *opts], dest)


class SpeechError(RuntimeError):
    """Повідомлення для інтерфейсу без назв приватних файлів."""


def speech_pcm(data):
    # Вбудовані зразки вже мають потрібний формат. Читаємо їх у пам’яті.
    try:
        with wave.open(io.BytesIO(data), 'rb') as wav:
            if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate(),
                    wav.getcomptype()) == (1, 2, 16000, 'NONE'):
                return wav.readframes(16000 * 300)
    except (EOFError, wave.Error, ValueError):
        pass
    try:
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder) / 'audio'
            src.write_bytes(data)
            return pcm(src, 16000, 1)
    except subprocess.CalledProcessError as e:
        raise SpeechError('A01 · FFmpeg не декодував запис. Перевірте аудіодоріжку або спробуйте WAV PCM.') from e
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as e:
        raise SpeechError('A02 · Не вдалося запустити FFmpeg або створити тимчасовий файл.') from e


def recognize_bytes(data):
    raw = speech_pcm(data)
    if len(raw) < 3200 or not any(raw):
        raise SpeechError('A03 · Запис порожній, закороткий або містить тишу.')
    worker = Path(__file__).resolve().with_name('recognize.py')
    try:
        result = subprocess.run([sys.executable, str(worker)], input=raw,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                timeout=180)
    except subprocess.TimeoutExpired as e:
        raise SpeechError('S04 · Час обробки вичерпано. Спробуйте коротший запис.') from e
    except OSError as e:
        raise SpeechError('S05 · Не вдалося запустити процес розпізнавання.') from e
    if result.returncode:
        errors = {
            10: 'S10 · PocketSphinx не завантажено. Запустіть repair.bat.',
            11: 'S11 · Немає файлів моделі en-US. Запустіть repair.bat.',
            12: 'S12 · Не вдалося відкрити модель PocketSphinx. Запустіть repair.bat.',
            13: 'S13 · Помилка обробки мовлення. Спробуйте коротший запис.'
        }
        msg = errors.get(result.returncode, f'S14 · Процес розпізнавання завершився з кодом {result.returncode}.')
        raise SpeechError(msg)
    return result.stdout.decode('utf-8').strip()


def transcribe(source):
    return recognize_bytes(Path(source).read_bytes())


def convert(data, fmt, rate):
    if fmt not in (*FORMATS, 'txt'):
        raise ValueError('Невідомий формат')
    if fmt == 'txt':
        return recognize_bytes(data).encode('utf-8')
    with tempfile.TemporaryDirectory() as folder:
        src = Path(folder) / 'input'
        src.write_bytes(data)
        dst = Path(folder) / ('output.' + fmt)
        encode(src, dst, rate)
        return dst.read_bytes()


def compare(raw, decoded):
    if raw == decoded:
        return 'exact'
    a, b = array('h', raw), array('h', decoded)
    energy = sum(x*x for x in a)
    error = sum((x-y)**2 for x,y in zip(a,b))
    if len(b) < len(a):
        error += sum(x*x for x in a[len(b):])
    return round(10*math.log10(energy/error), 2) if energy and error else 'n/a'
