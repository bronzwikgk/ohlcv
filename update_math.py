import os

file_path = 'E:/github/ohlcv/ohlcv_app/math.js'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

math_additions = '''
    generateSeries('log_price', [0], (lb, instanceId) => {
        const sourceData = getSourceData(instanceId);
        return sourceData.map((p, i) => {
            if (p <= 0) return { time: timeKeys[i], value: null };
            return { time: timeKeys[i], value: Math.log(p) };
        });
    });

    generateSeries('roc_log', [0], (lb, instanceId) => {
        const sourceData = getSourceData(instanceId);
        return sourceData.map((p, i) => {
            if (i === 0 || p <= 0 || sourceData[i-1] <= 0) return { time: timeKeys[i], value: null };
            return { time: timeKeys[i], value: Math.log(p) - Math.log(sourceData[i-1]) };
        });
    });

    generateSeries('roc_std', [5, 10, 20], (lb, instanceId) => {
        const sourceData = getSourceData(instanceId);
        const rocValues = sourceData.map((p, i) => {
            if (i === 0 || p <= 0 || sourceData[i-1] <= 0) return null;
            return Math.log(p) - Math.log(sourceData[i-1]);
        });
        
        return rocValues.map((roc, i) => {
            if (i < lb) return { time: timeKeys[i], value: null };
            
            let sum = 0;
            let count = 0;
            for (let j = 0; j < lb; j++) {
                if (rocValues[i-j] !== null) {
                    sum += rocValues[i-j];
                    count++;
                }
            }
            if (count === 0) return { time: timeKeys[i], value: null };
            
            const mean = sum / count;
            let varianceSum = 0;
            for (let j = 0; j < lb; j++) {
                if (rocValues[i-j] !== null) {
                    varianceSum += Math.pow(rocValues[i-j] - mean, 2);
                }
            }
            const stdDev = Math.sqrt(varianceSum / count);
            return { time: timeKeys[i], value: stdDev };
        });
    });

    generateSeries('roc_stderr', [5, 10, 20], (lb, instanceId) => {
        const sourceData = getSourceData(instanceId);
        const rocValues = sourceData.map((p, i) => {
            if (i === 0 || p <= 0 || sourceData[i-1] <= 0) return null;
            return Math.log(p) - Math.log(sourceData[i-1]);
        });
        
        return rocValues.map((roc, i) => {
            if (i < lb) return { time: timeKeys[i], value: null };
            
            let sum = 0;
            let count = 0;
            for (let j = 0; j < lb; j++) {
                if (rocValues[i-j] !== null) {
                    sum += rocValues[i-j];
                    count++;
                }
            }
            if (count === 0) return { time: timeKeys[i], value: null };
            
            const mean = sum / count;
            let varianceSum = 0;
            for (let j = 0; j < lb; j++) {
                if (rocValues[i-j] !== null) {
                    varianceSum += Math.pow(rocValues[i-j] - mean, 2);
                }
            }
            const stdDev = Math.sqrt(varianceSum / count);
            return { time: timeKeys[i], value: stdDev / Math.sqrt(lb) };
        });
    });
'''

if "'log_price'" not in content:
    idx = content.find("generateSeries('rsi'")
    if idx != -1:
        content = content[:idx] + math_additions + content[idx:]
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print("math.js updated")
