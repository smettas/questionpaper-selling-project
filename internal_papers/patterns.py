"""Internal template definitions, independent of public exam builders."""
PHYSICS = ['standard']*5 + ['assertion_reason','multiple_statements','statements_or_matching','application','graph']
CHEMISTRY = ['standard']*5 + ['assertion_reason','multiple_statements','matching','application','graph']
BIOLOGY = ['standard']*10 + ['assertion_reason']*2 + ['multiple_statements']*2 + ['matching']*2 + ['application']*2 + ['graph_or_diagram']*2
MATH = ['standard']*5 + ['assertion_reason','multiple_statements','statements_or_matching','application','graph_or_diagram']
WEEKLY_PC = ['standard']*25 + ['assertion_reason']*4 + ['multiple_statements']*5 + ['matching']*3 + ['application']*4 + ['graph_or_diagram']*4
WEEKLY_BIO = ['standard']*23 + ['assertion_reason']*5 + ['multiple_statements']*5 + ['matching']*4 + ['application']*4 + ['graph_or_diagram']*4
DAILY_PCB = [('physics','physics',PHYSICS),('chemistry','chemistry',CHEMISTRY),('biology','biology',BIOLOGY)]
DAILY_PCM = [('physics','physics',PHYSICS),('chemistry','chemistry',CHEMISTRY),('mathematics','mathematics',MATH)]
WEEKLY = [('physics','physics',WEEKLY_PC),('chemistry','chemistry',WEEKLY_PC),('botany','biology',WEEKLY_BIO),('zoology','biology',WEEKLY_BIO)]
TEMPLATES = {'odt_pcb':('ODT PCB',30,DAILY_PCB),'odt_pcm':('ODT PCM',30,DAILY_PCM),'sit':('SIT',30,DAILY_PCB),'nmt':('NMT',180,WEEKLY),'oct':('OCT',180,WEEKLY)}
# Fixed, distributed NEET-style positions (one-based within each section).
# Retain the existing weekly quotas, but interleave special types with MCQs.
_WEEKLY_POSITIONS_PC = (2,4,6,9,11,13,15,18,20,22,24,27,29,31,33,36,38,40,43,45)
_WEEKLY_POSITIONS_BIO = (2,4,6,8,10,12,14,16,18,20,22,24,26,28,30,32,34,36,38,40,42,44)
_WEEKLY_CYCLE_PC = ('assertion_reason','application','multiple_statements','graph_or_diagram','matching','multiple_statements','assertion_reason','graph_or_diagram','application','multiple_statements','matching','assertion_reason','graph_or_diagram','multiple_statements','application','matching','assertion_reason','multiple_statements','graph_or_diagram','application')
_WEEKLY_CYCLE_BIO = ('assertion_reason','multiple_statements','matching','application','graph_or_diagram','multiple_statements','assertion_reason','matching','graph_or_diagram','application','assertion_reason','multiple_statements','matching','graph_or_diagram','application','multiple_statements','assertion_reason','matching','application','graph_or_diagram','multiple_statements','assertion_reason')

def weekly_pattern(code, key):
    if code not in ('nmt','oct'):
        raise ValueError('Not a weekly template')
    # Stable, different ordering for each subject and exam template.
    shift = {'physics':0,'chemistry':3,'botany':1,'zoology':6}[key] + (2 if code=='oct' else 0)
    bio = key in ('botany','zoology')
    positions = _WEEKLY_POSITIONS_BIO if bio else _WEEKLY_POSITIONS_PC
    cycle = _WEEKLY_CYCLE_BIO if bio else _WEEKLY_CYCLE_PC
    shift %= len(cycle)
    types = cycle[shift:] + cycle[:shift]
    result = ['standard']*45
    for pos, kind in zip(positions, types):
        result[pos-1] = kind
    return result

def sections(code):
    offset=0
    result=[]
    for key,subject,pattern in TEMPLATES[code][2]:
        result.append({'key':key,'subject':subject,'start':offset+1,'count':len(pattern),'pattern':weekly_pattern(code,key) if code in ('nmt','oct') else list(pattern)})
        offset+=len(pattern)
    return result
