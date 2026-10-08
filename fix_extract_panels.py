import os

file_path = 'E:/github/ohlcv/ohlcv_app/app_v2.js'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Fix the extractProfileBlocks derivIds
extract_old = '''        panels: [
            { instanceId: 'profile_log_price', derivId: 'log_price' },
            { instanceId: 'profile_roc', derivId: 'roc_log' },
            { instanceId: 'profile_roc_std', derivId: 'roc_std' },
            { instanceId: 'profile_roc_stderr', derivId: 'roc_stderr' }
        ]'''

extract_new = '''        panels: [
            { instanceId: 'profile_direction', derivId: 'profile_direction' },
            { instanceId: 'profile_amplitude', derivId: 'profile_amplitude' },
            { instanceId: 'profile_rhythm', derivId: 'profile_rhythm' },
            { instanceId: 'profile_regularity', derivId: 'profile_regularity' }
        ]'''

content = content.replace(extract_old, extract_new)

lookbacks_old = '''        profileState.lookbacks[v] = {
            'profile_log_price': [0],
            'profile_roc': [0],
            'profile_roc_std': [5],
            'profile_roc_stderr': [5]
        };'''

lookbacks_new = '''        profileState.lookbacks[v] = {
            'profile_direction': [20],
            'profile_amplitude': [20],
            'profile_rhythm': [20],
            'profile_regularity': [20]
        };'''

content = content.replace(lookbacks_old, lookbacks_new)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)
print('Fixed extractProfileBlocks panels')
