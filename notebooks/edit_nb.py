import json

with open('atr_profile.ipynb', 'r', encoding='utf-8') as f:
    nb = json.load(f)

for cell in nb['cells']:
    if cell['cell_type'] == 'code':
        source = cell['source']
        i = 0
        while i < len(source):
            line = source[i]
            if "ax1.grid(True, alpha=0.3)" in line:
                source.insert(i+1, "    ax1.set_yscale('log')\n")
                i += 1
            elif "y_min, y_max = ax2.get_ylim()" in line:
                source[i] = ""
            elif "y_abs_max = max(abs(y_min), abs(y_max)) * 1.1" in line:
                source[i] = ""
            elif "if y_abs_max > 0: ax2.set_ylim(-y_abs_max, y_abs_max)" in line:
                source[i] = "    ax2.set_ylim(-110, 110)\n"
            elif "ax3.set_title(\"Leg Length Distribution\")" in line:
                source.insert(i+1, "        ax3.set_xlim(0, 42)\n")
                source.insert(i+2, "        ax3.set_ylim(0, 15)\n")
                i += 2
            elif "ax4.set_title(\"1-Day ROC\")" in line:
                source.insert(i+1, "        ax4.set_xlim(-15, 15)\n")
                source.insert(i+2, "        ax4.set_ylim(0, 20)\n")
                i += 2
            elif "ax5.set_title(\"3-Day ROC\")" in line:
                source.insert(i+1, "        ax5.set_xlim(-25, 25)\n")
                source.insert(i+2, "        ax5.set_ylim(0, 20)\n")
                i += 2
            i += 1
        
with open('atr_profile.ipynb', 'w', encoding='utf-8') as f:
    json.dump(nb, f, indent=1)
