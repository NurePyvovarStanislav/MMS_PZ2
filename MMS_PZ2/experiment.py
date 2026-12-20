"""Відтворити експеримент: python experiment.py"""
import csv
import math
import random
import tempfile
import wave
from array import array
from pathlib import Path
from sound import pcm, compare, encode, transcribe

ROOT = Path(__file__).resolve().parent
S = ROOT/'samples'
R = ROOT/'results'
R.mkdir(exist_ok=True)
commands = dict(hours='what time does the library open',renew='i want to renew my book',
                catalog='search the catalog',operator='please call the operator')


def distance(ref, hyp):
    a, b = ref.split(), hyp.split()
    row = list(range(len(b)+1))
    for i,x in enumerate(a,1):
        prev, row = row,[i]
        for j,y in enumerate(b,1):
            row.append(min(prev[j]+1,row[-1]+1,prev[j-1]+int(x!=y)))
    return row[-1]


def make_samples():
    rng = random.Random(11)
    notes = [293.66,369.99,440,554.37,493.88,440,369.99,329.63,
             246.94,293.66,369.99,440,392,329.63,293.66,220]
    for name in ['melody','noise']:
        data = array('h')
        for i in range(8*48000):
            if name == 'noise':
                data.extend((rng.randint(-6000,6000),rng.randint(-6000,6000)))
            else:
                t = (i%24000)/48000
                f = notes[i//24000]
                x = math.tau*f*t
                env = min(1,100*t,100*(.5-t))*math.exp(-3*t)
                data.extend(int(8900*env*(math.sin(x)+.35*math.sin(2*x+j*.7)+.15*math.sin(3*x))) for j in range(2))
        with wave.open(str(S/(name+'.wav')),'wb') as h:
            h.setparams((2,2,48000,0,'NONE','NONE'))
            h.writeframes(data.tobytes())
    encode(S/'speech.wav', S/'voice.wav')


def bench():
    with tempfile.TemporaryDirectory() as tmp, (R/'audio.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,delimiter=';')
        writer.writerow(['sample','format','target_kbps','bytes','kbps','ratio','SNR_dB','extra_frames'])
        for name in ['melody','voice','noise']:
            src=S/(name+'.wav')
            raw=pcm(src)
            for fmt,rate in [('wav',0),('flac',0),('mp3',64),('mp3',128),('mp3',192),('m4a',128),('opus',128)]:
                path=Path(tmp)/('result.'+fmt)
                encode(src,path,rate)
                data=pcm(path)
                size=path.stat().st_size
                score=compare(raw,data)
                if fmt in ('wav','flac'):
                    assert score=='exact'
                writer.writerow([name,fmt,rate,size,round(size*8*192/len(raw),2),round(src.stat().st_size/size,2),score,(len(data)-len(raw))//4])
    with (R/'asr.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';')
        w.writerow(['sample','reference','recognized','errors','words'])
        for name,ref in commands.items():
            hyp=transcribe(S/(name+'.wav'))
            w.writerow([name,ref,hyp,distance(ref,hyp),len(ref.split())])


if __name__=='__main__':
    make_samples()
    bench()
    print('OK: results/audio.csv, results/asr.csv')
