"""Original fixed-window excerpt selection for v1."""

from search import SearchIndex


EXCERPT_WORD_LIMIT = 150


def select_excerpt(index: SearchIndex, words: list[str], query_terms: set[str]) -> str:
    start = 0
    if len(words) > EXCERPT_WORD_LIMIT:
        matched_terms = [query_terms.intersection(index.tokenize(word)) for word in words]
        start = max(
            range(len(words) - EXCERPT_WORD_LIMIT + 1),
            key=lambda offset: len(
                set().union(*matched_terms[offset:offset + EXCERPT_WORD_LIMIT])
            ),
        )
    return " ".join(words[start:start + EXCERPT_WORD_LIMIT])
