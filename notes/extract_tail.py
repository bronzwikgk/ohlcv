import sys

def extract():
    with open('E:/github/ohlcv/notes/rsi', 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    with open('E:/github/ohlcv/notes/rsi_summary.txt', 'w', encoding='utf-8') as f:
        # Just grab the last 2000 lines
        start_idx = max(0, len(lines) - 2000)
        for line in lines[start_idx:]:
            f.write(line)

if __name__ == '__main__':
    extract()
