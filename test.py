s = "Text clea?ning ? Regex-based! Works fine."

# Removing punctuation
import re
clean = re.sub(r'[^\w\s]', '', s)
print(clean)