"""Select one contiguous excerpt from an indexed SQL reference page."""

import re
from functools import partial

from experiments.v1.excerpts import EXCERPT_WORD_LIMIT, select_excerpt as fixed_window
from search import SearchIndex


def target_section(question: str) -> str:
    if re.search(r"範例|示範|例子|\bexamples?\b", question, re.I):
        return "Examples"
    if re.search(r"參數|選項|\b(?:parameters?|options?)\b", question, re.I):
        return "Parameters"
    return "Description"


def section_excerpt(index: SearchIndex, words: list[str], query_terms: set[str], *, section: str) -> str:
    if "Synopsis" not in words or "Description" not in words:
        return fixed_window(index, words, query_terms)
    description = words.index("Description")
    if words.index("Synopsis") >= description:
        return fixed_window(index, words, query_terms)
    try:
        start = words.index(section, description) + 1
    except ValueError:
        return fixed_window(index, words, query_terms)
    stop = min(start + EXCERPT_WORD_LIMIT, len(words))
    for pos in range(start, stop):
        if words[pos] in {"Parameters", "Examples", "Compatibility", "Notes", "Outputs"}:
            stop = pos
            break
    if stop == start:
        return fixed_window(index, words, query_terms)
    if stop - start == EXCERPT_WORD_LIMIT and stop < len(words):
        for end in range(stop, start + EXCERPT_WORD_LIMIT // 2, -1):
            if words[end - 1].endswith((".", "!", "?", ";")):
                stop = end
                break
    return " ".join(words[start:stop])


def selector_for(question: str):
    return partial(section_excerpt, section=target_section(question))
