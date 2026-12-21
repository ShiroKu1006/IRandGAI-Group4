"""Select one of the project QA skills from the original question."""

import re


COMPARISON = re.compile(r"比較|差異|差別|有何不同|\b(?:compare|differences?|versus|vs)\b", re.I)


def route_skill(question: str) -> str:
    if COMPARISON.search(question):
        return "evidence-based-comparison"
    return "evidence-based-answering"
