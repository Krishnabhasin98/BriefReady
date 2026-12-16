"""Text-only signals shared by the extractor and verifier."""
import re

HEDGE = re.compile(
    r"\b(?:perhaps|maybe|possibly|ideally|could add|might|optional(?:ly)?|possibly|if possible|"
    r"nice to have|consider(?:ing)?|debating|undecided|unresolved|uncertain|unclear|tentative|"
    r"not sure|no decision|not decided|not yet agreed|to be decided|open question|"
    r"roughly|around|approximately|approx|near|ballpark|flexible|affordable|"
    r"shayad|ho sake|pakka nahi|pata nahi|jaldi|thoda)\b", re.I)
SUBJECTIVE = re.compile(
    r"\b(?:premium|refined|polished|beautiful|intuitive|elegant|stylish|modern|sleek|"
    r"simple|clean|professional|fresh|minimal|user[- ]friendly|high quality|same quality|same polish|"
    r"like (?:our|a|the)|similar to|anything else|whatever else|usual extras|standard features|"
    r"a few more|holiday rush|asap|soon|next month|leading brands)\b", re.I)
MONEY = re.compile(r"(?:USD|INR|EUR|GBP|[$₹€£])\s*\d[\d,.]*[kK]?|\b\d+(?:k|k INR| lakh)\b",re.I)
DATE = re.compile(r"\b(?:mon|tues|wednes|thurs|fri|satur|sun)day\b|\b\d{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\w*\b|\b20\d\d-\d\d-\d\d\b",re.I)


def conflict(text):
    if not re.search(r"\b(?:but|or|versus|vs|conflict\w*|both|two deadlines|another|instead|different)\b",text,re.I):
        return None
    for pattern,field in ((MONEY,"budget"),(DATE,"timeline")):
        if len(set(s.casefold() for s in pattern.findall(text)))>=2:
            if re.search(r"\b(?:deposit|balance|instalment|installment|milestones?|respectively|kickoff|first draft|from|between)\b",text,re.I):
                continue
            return field
    return None
