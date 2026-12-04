from uuid import UUID
from django.utils.html import escape
from .core import LABELS, SECTIONS, PROFILES, JEE_COUNTS, JEE_SECTIONS, subject_for
from .models import TestPlan


def prepare_pattern_export(request, details, ids, rows):
    try:
        plan = TestPlan.objects.get(pk=UUID(request.POST['test_pattern_id']))
    except (ValueError, KeyError, TestPlan.DoesNotExist) as exc:
        raise ValueError("This test plan is unavailable. Generate the test again.") from exc
    spec = plan.specification
    exam = request.POST.get('exam')
    is_jee = spec['profile'] in (*JEE_COUNTS, 'jeecumulative', 'jeecustom')
    if (exam == 'jee' and not is_jee) or (exam == 'neet' and is_jee):
        raise ValueError('This test plan belongs to a different examination.')
    if len(ids) != spec['total']:
        raise ValueError(f"This pattern requires exactly {spec['total']} questions. Replace removed questions or generate a new test.")
    grouped = {section: [] for section in spec['targets']}
    for pk in ids:
        row = rows[pk]
        matches = [section for section, scope in spec['sections'].items()
                   if row.subtopic.chapter.subject == subject_for(section)
                   and row.subtopic.chapter_id in scope['chapters'] and row.subtopic_id in scope['topics']]
        if len(matches) != 1:
            raise ValueError(f"Question #{pk} is outside this test's covered syllabus or Biology split.")
        grouped[matches[0]].append(row)
    for section, target in spec['targets'].items():
        if len(grouped[section]) != target:
            raise ValueError(f"{LABELS[section]} requires {target} questions; {len(grouped[section])} are selected.")
    if 'difficulty_counts' in spec:
        from collections import Counter
        actual=Counter(rows[pk].difficulty for pk in ids)
        if any(actual[d]!=n for d,n in spec['difficulty_counts'].items()):
            raise ValueError('Selected questions do not match the requested difficulty counts. Restore or regenerate the paper.')
    if spec['profile'] in ('grand', 'cumulative') and details.get('start_number') != 1:
        raise ValueError("Grand and Cumulative tests start at question 1.")
    ordered = [section for section in JEE_SECTIONS if section in grouped] if is_jee else list(spec["targets"])
    sections = [(LABELS[section], grouped[section]) for section in ordered]
    details = {**details, 'marks': spec['marks'], 'title': details.get('title') or PROFILES[spec['profile']]}
    coverage = []
    from question_bank.chapter_order import order_chapters
    for label, questions in sections:
        chapters = {q.subtopic.chapter_id: {'id':q.subtopic.chapter_id, 'name':q.subtopic.chapter.name,
                    'level':q.subtopic.chapter.level, 'subject':q.subtopic.chapter.subject} for q in questions}
        names = [f"{c['name']} (Class {c['level']})" for c in order_chapters(list(chapters.values()))]
        coverage.append(f"{label}: " + '; '.join(names))
    details['covered_chapters'] = coverage
    details['test_summary'] = f"{spec['total']} questions | " + ' | '.join(f"{LABELS[k]} {spec['targets'][k]}" for k in ordered)
    return details, sections


# Keep legacy imports pointed at the single shared typography implementation.
from paper_builder.typography import pdf_coverage, word_coverage


def prepare_export(request, details, ids, rows, existing_sections):
    exam = request.POST.get('exam')
    allowed = {'jee': {'physics', 'chemistry', 'mathematics'}, 'neet': {'physics', 'chemistry', 'biology'}}
    if exam:
        if exam not in allowed:
            raise ValueError('Unknown examination.')
        if any(row.subtopic.chapter.subject not in allowed[exam] for row in rows.values()):
            raise ValueError('Selected questions contain a subject outside this examination.')
    if request.POST.get('test_pattern_id'):
        return prepare_pattern_export(request, details, ids, rows)
    # Ordinary/manual papers receive the same actual-chapter summary too.
    coverage = []
    from question_bank.chapter_order import order_chapters
    for label, questions in existing_sections:
        chapters = {q.subtopic.chapter_id: {'id': q.subtopic.chapter_id, 'name': q.subtopic.chapter.name,
                    'level': q.subtopic.chapter.level, 'subject': q.subtopic.chapter.subject} for q in questions}
        names = [f"{c['name']} (Class {c['level']})" for c in order_chapters(list(chapters.values()))]
        coverage.append(f"{label}: " + '; '.join(names))
    return {**details, 'covered_chapters': coverage}, existing_sections
