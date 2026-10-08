import os

file_path = 'E:/github/ohlcv/ohlcv_app/data_list/derivatives.js'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

new_derivs = '''
    // --- PROFILE STUDIO DERIVATIVES ---
    {
        id: "log_price",
        name: "Log Price",
        category: "profile",
        what_is_it: "Natural Logarithm of the closing price.",
        calculation: "ln(Close)",
        interpretation: "Provides uniformity in percentage volatility across different price ranges.",
        usage: "Base for Profile analysis.",
        config: { requires_source: false, lookback_options: [], default_lookback: 0, allow_smoothing: false }
    },
    {
        id: "roc_log",
        name: "Rate of Change (Log Price)",
        category: "profile",
        what_is_it: "Daily difference in Log Price.",
        calculation: "LogPrice[t] - LogPrice[t-1]",
        interpretation: "Shows daily percentage momentum.",
        usage: "Base for noise calculation.",
        config: { requires_source: false, lookback_options: [], default_lookback: 0, allow_smoothing: false }
    },
    {
        id: "roc_std",
        name: "Std Dev of ROC (Noise)",
        category: "profile",
        what_is_it: "Rolling standard deviation of ROC(Log).",
        calculation: "StdDev(ROC, Lookback)",
        interpretation: "Spikes indicate choppy/volatile profiles. Flat means smooth momentum.",
        usage: "Profile classification.",
        config: { requires_source: false, lookback_options: [5, 10, 20], default_lookback: 5, allow_smoothing: false }
    },
    {
        id: "roc_stderr",
        name: "Std Error of ROC",
        category: "profile",
        what_is_it: "Standard Error of the rolling ROC.",
        calculation: "StdDev(ROC) / sqrt(Lookback)",
        interpretation: "Normalized noise size.",
        usage: "Profile classification.",
        config: { requires_source: false, lookback_options: [5, 10, 20], default_lookback: 5, allow_smoothing: false }
    },
'''

if '"log_price"' not in content:
    idx = content.rfind(']')
    if idx != -1:
        content = content[:idx] + new_derivs + content[idx:]
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print('derivatives.js updated')
