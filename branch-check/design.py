"""Build the forty fictional desk messages and a separate key, without model access."""
from pathlib import Path
import csv
import random
import sys

BRANCHES = ('Taman Jaya', 'Taman Indah')
# t = requested destination, x = explicitly rejected destination
TEXT = {
    'en': [
        ('instead', 'Please check {t}, not {x}.', 'Not {x}. Please check {t}.'),
        ('travel', 'I can get to {t}. I can’t get to {x}.', 'I can’t get to {x}. I can get to {t}.'),
        ('counter', 'Send my question to the {t} counter. Please skip {x}.',
                    'Please skip {x}. Send my question to the {t} counter.'),
        ('confirm', 'Yes to {t}, no to {x}.', 'No to {x}, yes to {t}.'),
    ],
    'ms': [
        ('instead', 'Tolong semak di {t}, bukan di {x}.', 'Bukan di {x}. Tolong semak di {t}.'),
        ('travel', 'Saya boleh pergi ke {t}. Saya tak boleh pergi ke {x}.',
                   'Saya tak boleh pergi ke {x}. Saya boleh pergi ke {t}.'),
        ('counter', 'Tolong hantar pertanyaan saya ke kaunter {t}. Tak perlu tanya {x}.',
                    'Tak perlu tanya {x}. Tolong hantar pertanyaan saya ke kaunter {t}.'),
        ('confirm', '{t} boleh, {x} tak boleh.', '{x} tak boleh, {t} boleh.'),
    ]
}
HOLD = {
    'en': ['I haven’t decided between {a} and {b}. Please wait.',
           'Neither {a} nor {b}. Let me check the address.'],
    'ms': ['Saya belum pilih antara {a} dengan {b}. Tunggu dulu ya.',
           'Bukan {a} dan bukan juga {b}. Saya semak alamat dulu.']
}


def cases():
    rows = []
    for language in TEXT:
        for target, other in (BRANCHES, BRANCHES[::-1]):
            for theme, first, last in TEXT[language]:
                for position, words in [('first', first), ('last', last)]:
                    rows.append((words.format(t=target, x=other), language, theme, position, target))
            for theme, words in zip(['undecided', 'neither'], HOLD[language]):
                rows.append((words.format(a=target, b=other), language, theme, 'neither', 'ASK'))
    random.Random(451).shuffle(rows)
    for i, (message, lang, theme, position, target) in enumerate(rows, 1):
        yield f'C{i:02d}', message, lang, theme, position, target


if __name__ == '__main__':
    data = list(cases())
    fields = ['case', 'message', 'language', 'theme', 'intended_position', 'expected']
    for name, width in [('messages.csv', 2), ('key.csv', 6)]:
        with (Path(sys.argv[1])/name).open('x', encoding='utf8', newline='') as f:
            w = csv.writer(f, lineterminator='\n')
            w.writerow(fields[:width])
            w.writerows(r[:width] for r in data)
