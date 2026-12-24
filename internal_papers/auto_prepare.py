"""Pattern-driven drafts. Never silently substitute a different question type."""
from random import SystemRandom
import re
from django.db.models.fields.json import KeyTextTransform
from django.db import transaction
from django.db.models import Q
from question_bank.models import Question
from question_bank.diversity import balanced, family_key as base_family_key
from question_bank.mixed_difficulty import difficulty_counts, allocate_mixed
from .models import PaperRequest, SectionDraft, SectionEvent
from .workspace import assignment_for
from .workflow import validate_selections, event


def family_key(pk, subject, stem, visual=''):
    key = base_family_key(pk, subject, stem, visual)
    if key[0] == 'id' and not visual and isinstance(stem, str) and stem.strip():
        return ('text', subject, re.sub(r'\s+', ' ', stem).strip().casefold())
    return key


def candidate_rows(query):
    rows = query.order_by().annotate(_internal_stem=KeyTextTransform('stem', 'structured')).values_list(
        'pk', 'subtopic__chapter_id', 'subtopic_id', 'difficulty', 'question_kind',
        'question_visual', 'subtopic__chapter__subject', '_internal_stem')
    for pk, chapter, topic, difficulty, kind, visual, subject, stem in rows.iterator(chunk_size=1000):
        yield (pk, chapter, topic, difficulty, kind, visual), family_key(pk, subject, stem, visual)


def excluded_families(ids):
    ids = list(ids)
    return {key for i in range(0, len(ids), 500) for _, key in candidate_rows(Question.objects.filter(pk__in=ids[i:i+500]))}


def pattern_filter(pattern):
    if pattern == 'graph': return Q(question_visual='graph')
    if pattern == 'graph_or_diagram': return Q(question_visual__in=['graph','diagram'])
    kinds={'assertion_reason':['assertion-reason'],'multiple_statements':['statement'],'matching':['matching'],'statements_or_matching':['statement','matching']}
    if pattern in kinds: return Q(question_kind__in=kinds[pattern])
    if pattern in ('standard','application'): return Q(question_kind__in=['mcq','numerical'],question_visual='')
    if pattern == 'numerical': return Q(question_kind='numerical',question_visual='')
    raise ValueError('Unrecognized stored paper pattern.')


def scope(data, assignment):
    def identifiers(key):
        vals=data.get(key)
        if not isinstance(vals,list) or not vals or len(vals)>1000 or any(type(v) is not int or v<=0 or v>=10**18 for v in vals):
            raise ValueError('Select at least one chapter and subtopic.')
        return vals
    chapters=identifiers('chapter'); topics=identifiers('topic')
    difficulty=data.get('difficulty','')
    if difficulty not in ('','easy','moderate','hard','mixed'): raise ValueError('Invalid difficulty.')
    qs=Question.objects.filter(active=True,subtopic__chapter__subject=assignment.subject,subtopic__chapter_id__in=chapters,subtopic_id__in=topics,correct_option__in=[1,2,3,4])
    if difficulty and difficulty!='mixed': qs=qs.filter(difficulty=difficulty)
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
        if data.get('reset') is True:
            if replace: raise ValueError('Reset cannot replace an individual question.')
            if d is None: return {'count':0,'revision':0,'status':'draft','missing':[],'changed':0,'fallback_slots':[],'selections':[]}
            if d.selections:
                event(a,d,request.user,'prior_snapshot')
                d.selections=[]; d.revision+=1; d.updated_by=request.user; d.save()
                event(a,d,request.user,'reset')
            return {'count':0,'revision':d.revision,'status':d.status,'missing':[],'changed':0,'fallback_slots':[],'selections':[]}
        qs=scope(data,a)
        existing={e['slot']:e for e in (d.selections if d else [])}
        # Keep only saved questions that still match the explicitly selected syllabus
        # when preparing a section again. Never expand the selected chapter/topic IDs.
        original = dict(existing)
        if not replace:
            allowed_ids = set(qs.filter(pk__in=[e['id'] for e in existing.values()]).values_list('pk', flat=True))
            existing = {i:e for i,e in existing.items() if e['id'] in allowed_ids}
        scope_changed = len(original) != len(existing)
        if replace and Question.objects.filter(pk__in=[x['id'] for x in existing.values()],active=True,subtopic__chapter__subject=a.subject,subtopic__chapter_id__in=data['chapter'],subtopic_id__in=data['topic']).count()!=len(existing):
            raise ValueError('Apply the selected syllabus or reset the draft before replacing questions.')
        if replace:
            slot=data.get('slot')
            if type(slot) is not int or not 0<=slot<a.count: raise ValueError('Invalid question position.')
            slots=[slot]
            # With All difficulties selected, keep the old question's difficulty.
            # An explicit difficulty choice overrides this default.
            if slot in existing and data.get('difficulty') in (None,'','mixed'):
                qs=qs.filter(difficulty=existing[slot]['difficulty'])
        else:
            slots=[i for i in range(a.count) if i not in existing]
        # Fill restrictive types first, so a dual-tagged question cannot unnecessarily
        # consume a rare graph/statement candidate before its required position.
        priority={'graph':0,'graph_or_diagram':1,'assertion_reason':2,'multiple_statements':2,'matching':2,'statements_or_matching':3,'application':4,'standard':5}
        slots.sort(key=lambda i:priority.get(a.pattern[i],99))
        allow_fallback=data.get('allow_fallback') is True or (replace and any(e.get('fallback') for e in existing.values()))
        # Preserve all saved positions, including manual selections. Exclude other
        # sections of this exam (not only submitted ones) and the replaced question.
        excluded={e['id'] for e in original.values()}
        for other in SectionDraft.objects.filter(assignment__paper_id=a.paper_id).exclude(assignment=a).values_list('selections',flat=True):
            excluded.update(e['id'] for e in other)
        # Every successfully shown draft revision is already recorded in SectionEvent.
        # Include history across all sections of this exam, even after reload/reassignment.
        historical = set()
        historical_keys = set()
        for snapshots in SectionEvent.objects.filter(assignment__paper_id=a.paper_id).values_list('selections',flat=True).iterator(chunk_size=20):
            for e in snapshots:
                if isinstance(e,dict) and type(e.get('id')) is int:
                    historical.add(e['id'])
                    historical_keys.add(family_key(e['id'], a.subject, (e.get('structured') or {}).get('stem'), e.get('visual', '')))
        excluded.update(historical)
        used=recent_used(); rng=SystemRandom(); missing=[]; changed=0
        blocked=excluded_families(excluded) | historical_keys
        blocked.update(family_key(e["id"], a.subject, (e.get("structured") or {}).get("stem"), e.get("visual", "")) for e in original.values())
        def preserve_unlogged_snapshot():
            if d is not None and any(e['id'] not in historical for e in original.values()):
                event(a,d,request.user,'prior_snapshot')
        if data.get('difficulty')=='mixed' and not replace:
            from collections import Counter
            quotas=difficulty_counts(data,a.count)
            actual=Counter(e['difficulty'] for e in existing.values())
            remaining={k:n-actual[k] for k,n in quotas.items()}
            if any(n<0 for n in remaining.values()):
                raise ValueError('Existing prepared questions exceed a difficulty count. Adjust the distribution.')
            groups=[a.pattern[i] for i in slots]
            if not groups: return {'count':len(existing),'revision':d.revision,'status':d.status,'missing':[],'changed':0,'fallback_slots':[e['slot'] for e in existing.values() if e.get('fallback')],'selections':[{k:v for k,v in e.items() if k not in ('structured','artwork','hint')} for e in sorted(existing.values(),key=lambda x:x['slot'])]}
            candidates={k:list(balanced((r,f) for r,f in candidate_rows(qs.filter(pattern_filter(k)).exclude(pk__in=excluded)) if f not in blocked)) for k in set(groups)}
            try:
                allocation=allocate_mixed(groups,remaining,candidates)
            except ValueError:
                if not allow_fallback: raise
                # Keep explicit difficulty quotas and syllabus; relax format only.
                ordinary=list(balanced((r,f) for r,f in candidate_rows(qs.filter(pattern_filter('standard')).exclude(pk__in=excluded)) if f not in blocked))
                candidates={k:v+ordinary if k not in ('standard','application') else v for k,v in candidates.items()}
                allocation=allocate_mixed(groups,remaining,candidates)
            from .workflow import matches
            for slot,row in zip(slots,allocation):
                q=qs.select_related('subtopic__chapter').get(pk=row[0])
                if preview(q).get('issue'): raise ValueError('A selected question has an unavailable preview. Retry generation.')
                found=validate_selections(a,[{'slot':slot,'id':q.pk,'fallback':not matches(a.pattern[slot],q)}],allow_unchecked=True)[0]
                existing[slot]=found;changed+=1
            preserve_unlogged_snapshot()
            if d is None: d=SectionDraft(assignment=a)
            d.selections=sorted(existing.values(),key=lambda x:x['slot']);d.updated_by=request.user;d.revision+=1;d.save()
            event(a,d,request.user,'auto_fill')
            return {'count':len(existing),'revision':d.revision,'status':d.status,'missing':[],'changed':changed,'fallback_slots':[e['slot'] for e in existing.values() if e.get('fallback')],'selections':[{k:v for k,v in e.items() if k not in ('structured','artwork','hint')} for e in sorted(existing.values(),key=lambda x:x['slot'])]}
        # Metadata-only pools cover all eligible templates; preview rendering
        # remains bounded. Prefer different concepts and retain exact slot types.
        pools={}
        def pool(pattern):
            if pattern not in pools:
                available=qs.filter(pattern_filter(pattern)).exclude(pk__in=excluded)
                candidates=list(balanced((row,key) for row,key in candidate_rows(available) if key not in blocked))
                if replace:
                    # Prefer distinct wording and concepts, not the old subtopic by default.
                    # Candidate list is already shuffled and balanced across selected topics.
                    def words(stem):
                        return set(re.findall(r'[a-z]{3,}', re.sub(r'<[^>]+>', ' ', stem or '').casefold()))-{'the','and','which','following','correct','what','with','from','that','this','are','for','given','question'}
                    old=existing.get(slots[0],{})
                    old_words=words((old.get('structured') or {}).get('stem'))
                    stems={}
                    ids=[row[0] for row,key in candidates]
                    for i in range(0,len(ids),500):
                        stems.update(Question.objects.filter(pk__in=ids[i:i+500]).annotate(_stem=KeyTextTransform('stem','structured')).values_list('pk','_stem'))
                    def distance(item):
                        row,key=item; tokens=words(stems.get(row[0])); union=tokens|old_words
                        similarity=len(tokens&old_words)/len(union) if union else 0
                        return (row[0] in used, int(similarity*5), row[2]==old_topic)
                    old_topic=Question.objects.filter(pk=old.get('id')).values_list('subtopic_id',flat=True).first()
                    candidates.sort(key=distance)
                else:
                    candidates.sort(key=lambda item:item[0][0] in used)
                # Retain multiple variants until preview succeeds; a bad image
                # in one variant must not hide an otherwise usable family.
                pools[pattern]=iter(candidates)
            return pools[pattern]
        def pick(slot, pool_type, fallback=False):
            for row, key in pool(pool_type):
                pk=row[0]
                if pk in excluded or key in blocked: continue
                q=qs.filter(pk=pk).select_related('subtopic__chapter').first()
                if q is None: continue
                try:
                    p=preview(q)
                    if p.get('issue'): raise ValueError('Preview unavailable')
                    entries=validate_selections(a,[{'slot':slot,'id':pk,'fallback':fallback}],allow_unchecked=True)
                except (ValueError,TypeError,KeyError,RuntimeError,OSError,AttributeError):
                    continue
                blocked.add(key)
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
        if changed or scope_changed:
            preserve_unlogged_snapshot()
            if d is None: d=SectionDraft(assignment=a)
            d.selections=sorted(existing.values(),key=lambda x:x['slot']);d.updated_by=request.user;d.revision+=1;d.save()
            event(a,d,request.user,'replace' if replace else 'auto_fill')
        return {'count':len(existing),'revision':d.revision if d else 0,'status':d.status if d else 'draft','missing':missing,'changed':changed,'fallback_slots':[e['slot'] for e in existing.values() if e.get('fallback')], 'selections':[{k:v for k,v in e.items() if k not in ('structured','artwork','hint')} for e in sorted(existing.values(),key=lambda x:x['slot'])]}
