"""Pattern-driven drafts. Never silently substitute a different question type."""
from random import SystemRandom
from django.db import transaction
from django.db.models import Q
from question_bank.models import Question
from .models import PaperRequest, SectionDraft
from .workspace import assignment_for
from .workflow import validate_selections, event


def pattern_filter(pattern):
    if pattern == 'graph': return Q(question_visual='graph')
    if pattern == 'graph_or_diagram': return Q(question_visual__in=['graph','diagram'])
    kinds={'assertion_reason':['assertion-reason'],'multiple_statements':['statement'],'matching':['matching'],'statements_or_matching':['statement','matching']}
    if pattern in kinds: return Q(question_kind__in=kinds[pattern])
    if pattern in ('standard','application'): return Q(question_kind='mcq',question_visual='')
    raise ValueError('Unrecognized stored paper pattern.')


def scope(data, assignment):
    def identifiers(key):
        vals=data.get(key)
        if not isinstance(vals,list) or not vals or len(vals)>1000 or any(type(v) is not int or v<=0 or v>=10**18 for v in vals):
            raise ValueError('Select at least one chapter and subtopic.')
        return vals
    chapters=identifiers('chapter'); topics=identifiers('topic')
    difficulty=data.get('difficulty','')
    if difficulty not in ('','easy','moderate','hard'): raise ValueError('Invalid difficulty.')
    qs=Question.objects.filter(active=True,subtopic__chapter__subject=assignment.subject,subtopic__chapter_id__in=chapters,subtopic_id__in=topics,correct_option__in=[1,2,3,4])
    if difficulty: qs=qs.filter(difficulty=difficulty)
    return qs


def prepare(request, assignment, data, replace=False):
    from .native_studio import preview, recent_used
    with transaction.atomic():
        PaperRequest.objects.select_for_update().get(pk=assignment.paper_id)
        a=assignment_for(request,assignment.pk)
        d=SectionDraft.objects.filter(assignment=a).first()
        if d and d.status not in ('draft','returned'): raise ValueError('Section is locked; admin must return it first.')
        if type(data.get('revision')) is not int or data['revision']!=(d.revision if d else 0): raise ValueError('Draft changed elsewhere. Reload before editing.')
        if len(a.pattern)!=a.count: raise ValueError('Stored paper pattern is invalid.')
        qs=scope(data,a)
        existing={e['slot']:e for e in (d.selections if d else [])}
        if replace:
            slot=data.get('slot')
            if type(slot) is not int or not 0<=slot<a.count: raise ValueError('Invalid question position.')
            slots=[slot]
            # With All difficulties selected, keep the old question's difficulty.
            # An explicit difficulty choice overrides this default.
            if slot in existing and not data.get('difficulty'):
                qs=qs.filter(difficulty=existing[slot]['difficulty'])
        else:
            slots=[i for i in range(a.count) if i not in existing]
        # Fill restrictive types first, so a dual-tagged question cannot unnecessarily
        # consume a rare graph/statement candidate before its required position.
        priority={'graph':0,'graph_or_diagram':1,'assertion_reason':2,'multiple_statements':2,'matching':2,'statements_or_matching':3,'application':4,'standard':5}
        slots.sort(key=lambda i:priority.get(a.pattern[i],99))
        allow_fallback=data.get('allow_fallback') is True
        # Preserve all saved positions, including manual selections. Exclude other
        # sections of this exam (not only submitted ones) and the replaced question.
        excluded={e['id'] for e in existing.values()}
        for other in SectionDraft.objects.filter(assignment__paper_id=a.paper_id).exclude(assignment=a).values_list('selections',flat=True):
            excluded.update(e['id'] for e in other)
        used=recent_used(); rng=SystemRandom(); missing=[]; changed=0
        # Bounded random candidate pools avoid consistently favoring the first
        # imported chapter and limit expensive asset rendering.
        pools={}
        def pool(pattern):
            if pattern not in pools:
                available=qs.filter(pattern_filter(pattern)).exclude(pk__in=excluded)
                preferred=[]
                if replace and slots[0] in existing:
                    old=existing[slots[0]]
                    preferred=list(available.filter(subtopic__name=old['topic'],subtopic__chapter__name=old['chapter']).order_by('?').values_list('pk',flat=True)[:40])
                candidates=list(available.exclude(pk__in=preferred).order_by('?').values_list('pk',flat=True)[:1200])
                rng.shuffle(candidates)
                preferred.sort(key=lambda pk:pk in used)
                candidates.sort(key=lambda pk:pk in used)
                candidates=preferred+candidates
                pools[pattern]=candidates
            return pools[pattern]
        def pick(slot, pool_type, fallback=False):
            candidates=pool(pool_type)
            # The application classification is not encoded in the bank. Faculty
            # must confirm suitability during review; no automated claim of verification.
            for _ in range(min(80,len(candidates))):
                pk=candidates.pop(0)
                if pk in excluded: continue
                q=qs.filter(pk=pk).select_related('subtopic__chapter').first()
                if q is None: continue
                try:
                    p=preview(q)
                    if p.get('issue'): continue
                    # Validate the candidate with the real slot pattern; checks
                    # remain pending until a human reviews and submits the draft.
                    entries=validate_selections(a,[{'slot':slot,'id':pk,'fallback':fallback}],allow_unchecked=True)
                except (ValueError,TypeError,KeyError,RuntimeError,OSError,AttributeError): continue
                return entries[0]
            return None
        fallback_slots=[]
        for slot in slots:
            pattern=a.pattern[slot]
            found=pick(slot,pattern)
            if found is None and allow_fallback and pattern not in ('standard','application'):
                fallback_slots.append(slot);continue
            if found is None:
                missing.append({'slot':slot,'pattern':pattern});continue
            existing[slot]=found;excluded.add(found['id']);changed+=1
        # Optional fallback is applied only after all exact slots have been tried.
        for slot in fallback_slots:
            found=pick(slot,'standard',fallback=True)
            if found is None: missing.append({'slot':slot,'pattern':a.pattern[slot]});continue
            existing[slot]=found;excluded.add(found['id']);changed+=1
        missing.sort(key=lambda x:x['slot'])
        if changed:
            if d is None: d=SectionDraft(assignment=a)
            d.selections=sorted(existing.values(),key=lambda x:x['slot']);d.updated_by=request.user;d.revision+=1;d.save()
            event(a,d,request.user,'replace' if replace else 'auto_fill')
        return {'count':len(existing),'revision':d.revision if d else 0,'status':d.status if d else 'draft','missing':missing,'changed':changed,'fallback_slots':[e['slot'] for e in existing.values() if e.get('fallback')], 'selections':[{k:v for k,v in e.items() if k not in ('structured','artwork','hint')} for e in sorted(existing.values(),key=lambda x:x['slot'])]}
