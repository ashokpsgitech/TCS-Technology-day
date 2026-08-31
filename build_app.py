# Build script for app.py
from pathlib import Path
import shutil

src = Path('app_decision.py')
dst = Path('app.py')

with open(src, 'r', encoding='utf-8') as f:
    content = f.read()

# Update page title and header
content = content.replace('BankPulse AI — Decision Engine & Simulator', 'BankPulse AI — Enterprise Decision Engine')
content = content.replace('BankPulse AI — Business Decision Engine & Simulator', 'BankPulse AI — Master Enterprise Platform')
content = content.replace('Evidence-driven prioritization, what-if intervention simulator', 'Evidence-Driven Customer Feedback to Product Action Engine • Full 4-Member Integrated System')

with open(dst, 'w', encoding='utf-8') as f:
    f.write(content)

print('app.py created successfully')
