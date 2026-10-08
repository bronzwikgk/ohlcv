import sys

def extract():
    with open('E:/github/ohlcv/notes/rsi', 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    with open('E:/github/ohlcv/notes/temp_out.txt', 'w', encoding='utf-8') as f:
        for line in lines:
            l = line.strip()
            if not l:
                continue
            lower_l = l.lower()
            if l.endswith('?') or lower_l.startswith('what') or lower_l.startswith('how') or lower_l.startswith('i mean') or lower_l.startswith('so ') or lower_l.startswith('can '):
                f.write(line)

if __name__ == '__main__':
    extract()
