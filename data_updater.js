const fs = require('fs');
const path = require('path');
const yf = require('yahoo-finance2').default;
const yahooFinance = typeof yf === 'function' && yf.name === 'YahooFinance' ? new yf() : yf;
const csv = require('csv-parser');

const DATA_DIR = path.join(__dirname, 'data', 'market', 'nse', 'mstock');
const SYMBOLS_FILE = path.join(__dirname, 'data_list', 'mStock_mtf.csv');

// Random delay between 1.5 and 4 seconds to avoid rate limits
const randomDelay = () => new Promise(resolve => 
    setTimeout(resolve, Math.floor(Math.random() * 2500) + 1500)
);

// Format date to YYYY-MM-DD
const formatDate = (date) => date.toISOString().split('T')[0];

// Get the last date from an existing CSV
const getLastDateFromCSV = (filePath) => {
    try {
        const content = fs.readFileSync(filePath, 'utf-8').trim();
        const lines = content.split('\n');
        if (lines.length <= 1) return null; // Only headers
        
        const lastLine = lines[lines.length - 1];
        const lastDate = lastLine.split(',')[0];
        return lastDate;
    } catch (e) {
        return null;
    }
};

// yahoo-finance2 v4 returns the adjusted close as `adjclose` (all lowercase).
// v1/v2 returned `adjClose`. Reading only the camelCase spelling produced the
// literal string "undefined" in the Adj Close column of every existing CSV.
const getAdjClose = (row) => {
    if (row.adjclose !== undefined && row.adjclose !== null) return row.adjclose;
    if (row.adjClose !== undefined && row.adjClose !== null) return row.adjClose;
    if (row.adj_close !== undefined && row.adj_close !== null) return row.adj_close;
    return undefined;
};

// Detect the historical "undefined" corruption in an existing CSV.
// Scans only the first 50 data rows so the check stays cheap on large files.
const fileHasBrokenAdjClose = (filePath) => {
    try {
        const content = fs.readFileSync(filePath, 'utf-8').trim();
        const lines = content.split('\n').slice(1, 51);
        for (const line of lines) {
            const cols = line.split(',');
            if (cols.length < 6) return true;
            const adj = cols[5].trim();
            if (adj === '' || adj === 'undefined' || adj === 'null' || Number.isNaN(Number(adj))) {
                return true;
            }
        }
        return false;
    } catch (e) {
        return true;
    }
};

// Convert Yahoo Finance JSON to CSV format
const convertToCSVFormat = (results, symbol) => {
    const valid = [];
    let rejected = 0;

    results.forEach(row => {
        const dateStr = formatDate(row.date);
        const adj = getAdjClose(row);

        // Never emit a row whose adjusted close is missing or non-numeric:
        // that is exactly how the previous files were corrupted.
        if (adj === undefined || adj === null || Number.isNaN(Number(adj))) {
            rejected++;
            return;
        }
        if (row.close === undefined || Number.isNaN(Number(row.close))) {
            rejected++;
            return;
        }

        // Format: Date,Open,High,Low,Close,Adj Close,Volume,Symbol
        valid.push(`${dateStr},${row.open},${row.high},${row.low},${row.close},${adj},${row.volume},${symbol}`);
    });

    return { csv: valid.join('\n'), kept: valid.length, rejected };
};

async function processStock(symbol) {
    const csvPath = path.join(DATA_DIR, `${symbol}.csv`);
    const exists = fs.existsSync(csvPath);
    
    // Add .NS suffix for Yahoo Finance if Indian stock, else keep as is
    // You can modify this suffix logic based on your market
    const yfSymbol = symbol.endsWith('.NS') ? symbol : `${symbol}.NS`;

    let queryOptions = { 
        period1: '2000-01-01',
        period2: formatDate(new Date()) 
    };

    if (exists) {
        const lastDateStr = getLastDateFromCSV(csvPath);
        if (lastDateStr) {
            const lastDate = new Date(lastDateStr);
            // We want data strictly AFTER the last date
            const nextDate = new Date(lastDate);
            nextDate.setDate(nextDate.getDate() + 1);
            
            // If the next date is in the future, we are already up to date
            if (nextDate > new Date()) {
                console.log(`[${symbol}] Already up to date (${lastDateStr})`);
                return;
            }
            
            queryOptions.period1 = formatDate(nextDate);
            
            if (queryOptions.period1 === queryOptions.period2) {
                console.log(`[${symbol}] Already up to date (${lastDateStr}). No new daily close available yet.`);
                return;
            }
            
            console.log(`[${symbol}] Updating from ${formatDate(nextDate)}...`);
        } else {
            console.log(`[${symbol}] CSV exists but empty. Fetching full history...`);
        }
    } else {
        console.log(`[${symbol}] No CSV found. Fetching full history...`);
    }

    try {
        const chartResult = await yahooFinance.chart(yfSymbol, queryOptions);
        const results = chartResult.quotes || [];
        
        if (results.length === 0) {
            console.log(`[${symbol}] No new data found on Yahoo Finance.`);
            return;
        }

        const { csv, kept, rejected } = convertToCSVFormat(results, symbol);

        if (kept === 0) {
            console.error(`[${symbol}] SKIPPED: no rows had a usable Adj Close (${rejected} rejected). File left untouched.`);
            return;
        }

        if (rejected > 0) {
            console.warn(`[${symbol}] Dropped ${rejected} row(s) missing adjusted close.`);
        }

        // If the existing file already contains the historical corruption, the
        // incremental append would preserve it forever. Detect and force a
        // full re-fetch so the whole file is rewritten cleanly.
        const needsFullRebuild = exists && fileHasBrokenAdjClose(csvPath);
        if (needsFullRebuild) {
            console.log(`[${symbol}] Existing file has an invalid Adj Close column - rebuilding full history.`);
            queryOptions.period1 = '2000-01-01';
            const full = await yahooFinance.chart(yfSymbol, queryOptions);
            const fullResults = full.quotes || [];
            const rebuilt = convertToCSVFormat(fullResults, symbol);
            if (rebuilt.kept === 0) {
                console.error(`[${symbol}] Rebuild produced no usable rows - file left untouched.`);
                return;
            }
            const header = `Date,Open,High,Low,Close,Adj Close,Volume,Symbol\n`;
            fs.writeFileSync(csvPath, header + rebuilt.csv);
            console.log(`[${symbol}] Rebuilt ${rebuilt.kept} rows (${rebuilt.rejected} dropped).`);
            return;
        }

        if (exists) {
            // Append to existing file (with a leading newline)
            fs.appendFileSync(csvPath, `\n${csv}`);
            console.log(`[${symbol}] Appended ${kept} new rows.`);
        } else {
            // Create new file with headers
            const header = `Date,Open,High,Low,Close,Adj Close,Volume,Symbol\n`;
            fs.writeFileSync(csvPath, header + csv);
            console.log(`[${symbol}] Created new file with ${kept} rows.`);
        }
    } catch (err) {
        console.error(`[${symbol}] ERROR fetching data:`, err.message);
    }
}

async function run() {
    if (!fs.existsSync(DATA_DIR)) {
        console.error(`Data directory does not exist: ${DATA_DIR}`);
        fs.mkdirSync(DATA_DIR, { recursive: true });
    }

    if (!fs.existsSync(SYMBOLS_FILE)) {
        console.log(`Creating dummy ${SYMBOLS_FILE} file. Please add symbols to it.`);
        fs.writeFileSync(SYMBOLS_FILE, 'Symbol\nRELIANCE\nTCS\nINFY\n');
    }

    const symbols = new Set();
    
    // 1. First, automatically load all symbols that already have CSVs
    console.log(`Scanning existing CSVs in ${DATA_DIR}...`);
    try {
        const files = fs.readdirSync(DATA_DIR);
        for (const file of files) {
            if (file.endsWith('.csv')) {
                symbols.add(file.replace('.csv', '').trim());
            }
        }
        console.log(`Found ${symbols.size} existing stocks to update.`);
    } catch (err) {
        console.error('Error reading data directory:', err.message);
    }

    // 2. Then load from target_symbols.csv (for adding new ones)
    console.log(`Reading new/target symbols from ${SYMBOLS_FILE}...`);
    
    fs.createReadStream(SYMBOLS_FILE)
        .pipe(csv())
        .on('data', (row) => {
            const sym = row['Symbol'] || row['symbol'] || row['Ticker'] || row['ticker'];
            if (sym) symbols.add(sym.trim());
        })
        .on('end', async () => {
            const symbolArray = Array.from(symbols);
            console.log(`Total unique symbols to process: ${symbolArray.length}\n`);
            
            for (let i = 0; i < symbolArray.length; i++) {
                const symbol = symbolArray[i];
                console.log(`Processing ${i + 1}/${symbolArray.length}: ${symbol}`);
                
                await processStock(symbol);
                
                if (i < symbolArray.length - 1) {
                    await randomDelay();
                }
            }
            
            console.log('\nAll stocks processed successfully!');
        });
}

run();
