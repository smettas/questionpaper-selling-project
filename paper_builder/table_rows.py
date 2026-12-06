"""Explicit matching-table parsing shared by native and document rendering.
A mathematical vertical bar is never, by itself, a table delimiter.
"""
import re
from itertools import zip_longest

MATH = re.compile(r'(\\\(.*?\\\)|\\\[.*?\\\])', re.S)
LIST_ONE = re.compile(r'(?:List|Column)\s*[-–—]?\s*(?:I|1)\s*[:.]?', re.I)
LIST_TWO = re.compile(r'(?:List|Column)\s*[-–—]?\s*(?:II|2)\s*[:.]?', re.I)
LIST_ITEM = re.compile(r'\s*\(?([A-Z]+|\d+)[.):]\s*\S', re.I)
ROMAN_LABELS = ('I','II','III','IV','V','VI','VII','VIII','IX','X')
ITEM = re.compile(r'^\s*(?:\((?:[A-Za-z]|[IVXLCDM]{1,5}|\d{1,3})\)\s*|(?:[A-Za-z]|[IVXLCDM]{1,5}|\d{1,3})[.):]\s+)\S', re.I)


def pipes(line):
    protected = [m.span() for m in MATH.finditer(line)]
    # Only consider an unprotected bar outside parentheses, brackets, braces.
    depth = 0
    for i, c in enumerate(line):
        if any(a <= i < b for a, b in protected):
            continue
        if c in '([{': depth += 1
        elif c in ')]}': depth = max(0, depth - 1)
        elif c == '|' and not depth: yield i


def header(line):
    for i in pipes(line):
        if LIST_ONE.fullmatch(line[:i].strip()) and LIST_TWO.fullmatch(line[i+1:].strip()):
            return [line[:i].strip(), line[i+1:].strip()]
    return None


def matching_row(line):
    for i in pipes(line):
        left, right = line[:i].strip(), line[i+1:].strip()
        if (ITEM.match(left) and ITEM.match(right)) or (not left and ITEM.match(right)) or (not right and ITEM.match(left)):
            return [left, right]
    return None


def stacked_matching_table(lines, start):
    if not LIST_ONE.fullmatch(lines[start].strip()):
        return None
    end = start + 1
    headings = [lines[start].strip()]
    columns = []
    for column in range(2):
        while end < len(lines) and not lines[end].strip(): end += 1
        if column == 0:
            labels = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
        else:
            first = LIST_ITEM.match(lines[end]) if end < len(lines) else None
            labels = tuple(str(n) for n in range(1,27)) if first and first[1]=='1' else ROMAN_LABELS
        items = []
        for label in labels:
            while end < len(lines) and not lines[end].strip(): end += 1
            if end == len(lines): break
            match = LIST_ITEM.match(lines[end])
            if not match or match[1].upper() != label: break
            items.append(lines[end].strip()); end += 1
        columns.append(items)
        if len(columns) == 1:
            if end == len(lines) or not LIST_TWO.fullmatch(lines[end].strip()): return None
            headings.append(lines[end].strip())
            end += 1
    if min(map(len, columns)) < 2: return None
    return [headings, *[list(x) for x in zip_longest(*columns, fillvalue='')]], end



def explicit_data_table(lines, start):
    """Preserve data tables introduced by prose, e.g. binary-operation tables.
    Numeric matrix rows must have real spaced separators, not determinant bars.
    An explicit Markdown separator is also accepted for a textual header.
    """
    if start + 1 >= len(lines): return None
    def cells(line):
        # A table separator is outside math and has whitespace on both sides.
        cuts = [i for i in pipes(line) if i > 0 and i + 1 < len(line) and line[i-1].isspace() and line[i+1].isspace()]
        if not cuts: return None
        result = [line[a+1:b].strip() for a,b in zip([-1]+cuts,cuts+[len(line)])]
        return result if 2 <= len(result) <= 12 and all(result) and all(len(x) <= 120 for x in result) else None
    first = cells(lines[start])
    if first is None: return None
    next_row = cells(lines[start+1])
    if next_row is None or len(next_row)!=len(first): return None
    markdown = all(re.fullmatch(r':?-{3,}:?', value) for value in next_row)
    previous = next((line for line in reversed(lines[:start]) if line.strip()), '')
    introduced = bool(re.search(r'\btable\b', previous, re.I))
    if not markdown and not introduced: return None
    # Restrict non-Markdown data rows to compact numeric/label cells. This avoids
    # accidental tables from conditional probability or consecutive statements.
    short = lambda row: all(len(x) <= 45 and not re.search(r'\b(?:statement|assertion|reason|then)\b',x,re.I) for x in row)
    if not short(first): return None
    end = start + (2 if markdown else 1); rows = [first]
    while end < len(lines):
        row = cells(lines[end])
        if row is None or len(row)!=len(first) or not short(row): break
        rows.append(row); end += 1
    return (rows,end) if len(rows)>=2 else None


def content_rows(value):
    lines = str(value or '').splitlines()
    index = 0
    while index < len(lines):
        stacked = stacked_matching_table(lines, index)
        if stacked:
            rows, index = stacked
            yield rows
            continue
        head = header(lines[index])
        if head:
            rows = [head]; end = index + 1
            while end < len(lines):
                if not lines[end].strip():
                    end += 1
                    continue
                row = matching_row(lines[end])
                if not row: break
                rows.append(row); end += 1
            if len(rows) > 1:
                yield rows; index = end; continue
        data = explicit_data_table(lines, index)
        if data:
            rows, index = data
            yield rows
            continue
        if lines[index].strip(): yield lines[index]
        index += 1
