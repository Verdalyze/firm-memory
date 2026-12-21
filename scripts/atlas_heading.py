"""Shorten the search-result heading only. Keep original source and search text intact."""
import re

# Require both markers because color names and numeric sequences can be substantive.
_PALETTE = re.compile(
    r'^(?:\d+ )?(?:\d{1,3}:\d{1,3}:\d{1,3} ){2,8}Brand Colors .{0,1000}?'
    r'Theme Colors Primary Sequence Secondary Shade ', re.I)

_LABEL = re.compile(
    r'^[ –—|]*(?:'
    r'preliminary, illustrative draft – for reference only and subject to material change'
    r'|confidential, preliminary & highly illustrative for discussion purposes'
    r'|privileged & confidential'
    r'|preliminary (?:working )?draft'
    r'|(?:and )?(?:strictly |highly )?confidential'
    r'|(?:& )?for discussion purposes only'
    r'|subject to (?:continued diligence|due diligence & substantial revision'
    r'|further review(?: and revision)?|review and diligence by [^ ]+ fairness opinion committee)'
    r'|draft(?= [–—|])|preliminary(?= [–—|])|investment banking(?= [–—|])'
    r'|\d{1,3}(?= (?:confidential|privileged|highly confidential)\b)'
    r')\b[ :|–—]*', re.I)


def clean_heading(text):
    text = _PALETTE.sub('', ' '.join(text.split()))
    original = text
    while match := _LABEL.match(text):
        text = text[match.end():]
    if text != original:
        text = re.sub(r'^\d{1,3} ?(?=[A-Z][a-z])', '', text)
    return text
