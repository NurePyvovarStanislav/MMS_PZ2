"""Підрахунок WER за результатами диктування з протоколу досліду."""
import csv
import re
from experiment import distance, R

reference = 'Коли працює бібліотека. Продовжити термін користування книгою до п’ятниці.'
received = {
    'Google Translate':'Купить библиотека И продолжите термин користування книгу до пятницы',
    'Google Docs':'Какой красивый библиотека Продолжите термин к расставания книгу Это пятница'
}


def normalize(s):
    clean = s.casefold().replace('’','').replace("'",'')
    return ' '.join(re.findall(r'\w+', clean))


if __name__=='__main__':
    ref = normalize(reference)
    n = len(ref.split())
    with (R/'dictation.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';')
        w.writerow(['service','reference','output','words','edits','WER_percent'])
        for service,text in received.items():
            errors=distance(ref,normalize(text))
            print(service,n,errors,round(100*errors/n,2))
            w.writerow([service,reference,text,n,errors,round(100*errors/n,2)])
