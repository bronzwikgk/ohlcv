import re

file_path = 'E:/github/ohlcv/ohlcv_app/app_v2.js'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Fix the style.display for grid
content = content.replace("profileContainer.style.display = mode === 'profiles' ? 'block' : 'none';", "profileContainer.style.display = mode === 'profiles' ? 'grid' : 'none';")

# Fix the container target
content = content.replace("const containerId = window.CURRENT_APP_MODE === 'profiles' ? 'profile-chart-container' : 'main-chart-container';", "const containerId = window.CURRENT_APP_MODE === 'profiles' ? 'profiles-container' : 'main-chart-container';")

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)
print('Fixed display style and container ID targeting')
