"""Separate known JP / romaji / Vietnamese imports for display, preserving raw source rows."""
import re

JAPANESE=re.compile(r'[\u3040-\u30ff\u3400-\u9fff]')
ROMAJI_MARKER=re.compile(r'\b(?:wa|wo|desu|deshita|shimasu|shimashita|arimasu|imasu)\b|\b[a-z]+(?:masu|mashita|masen)\b',re.I)

def sentence_display(row):
    result=dict(row)
    result.setdefault('vi','')
    lines=[line.strip() for line in result['ja'].splitlines() if line.strip()]
    if (len(lines)==3 and JAPANESE.search(lines[0]) and not JAPANESE.search(lines[1])
        and re.fullmatch(r"[A-Za-z0-9\s.,!?;:'’()~\-āīūēōĀĪŪĒŌ]+",lines[1])
        and (ROMAJI_MARKER.search(lines[1]) or 'smart-quiz-data' in result.get('source',''))
        and not JAPANESE.search(lines[2])):
        result['ja']=lines[0]
        result['vi']=lines[2]
    return result
