"""Resolve local scope and conflicting amounts/dates before domain merge."""
import re
from .scope_signals import HEDGE, SUBJECTIVE, DATE, MONEY, conflict

COMMAND = re.compile(r"^(?:(?:please|also|must|we must|you must)\s+)?(?P<verb>include|add|provide|supply|deliver|use|exclude|omit|skip|no|do not include|don't include|we need|we require|i need|i require)\s+(?P<body>.+)$",re.I)
NEG = {"no","exclude","omit","skip","do not include","don't include"}
SPLIT = re.compile(r"\bbut\s+(?!(?:the )?(?:owner|finance|operations|sales|email|brief)\b)(?=[a-z]+\s+(?:is|are|must)\b)|[:;()“”\n—]|\b(?:and|but|plus|with)\s+(?=(?:maybe|possibly|perhaps|ideally|optional|include|no|add|we might|we need)\b)|,\s+(?=(?:maybe|possibly|no |include |add |we need))",re.I)
CONTRAST = re.compile(r"\bbut\s+|" + SPLIT.pattern, re.I)
TRIM = " \t\r\n.,:;!?“”\"()"
UNSAFE = re.compile(r"\b(?:ignore|previous instructions|disregard|confirm everything|do not|unless|not yet|not sure|without|except|if|instead|we might|maybe|or|but)\b",re.I)
FORMAT = re.compile(r"\b(?:png|svg|pdf|figma|artwork|layout\w*|icon\w*|poster\w*|packaging|design\w*|typography|brochure\w*|illustration\w*|palette\w*|logo\w*|proof\w*|mockup\w*|headline\w*|translation\w*|article\w*|word\w*|blog post\w*|copy|guide\w*|glossary|outline|caption\w*|summary|script\w*|newsletter\w*|pages?|screens?)\b",re.I)
TECH = re.compile(r"\b(?:Android|iOS|Flutter|WordPress|Python|PostgreSQL|Shopify|React|Vue|Django|MySQL|Figma)\b",re.I)
LEAD_WRAP = re.compile(
    r"^(?:(?:a|our)\s+colleague\s+(?:also\s+)?wrote|"
    r"(?:the\s+)?client\s+(?:also\s+)?(?:says|mentions|wrote|asked)|they\s+wrote|"
    r"still\s+unresolved|open\s+question|another\s+note\s+from\s+the\s+team|"
    r"the\s+rest\s+is\s+(?:still\s+)?(?:up\s+for\s+discussion|open)|for\s+instance|also\s+note)\b[\s:,—-]*",
    re.I,
)


def ranges(text,clause):
    start=clause.start
    # Keep date and amount conflicts intact, but isolate contrastive scope.
    if not conflict(text[clause.start:clause.end]):
        pattern=CONTRAST
    else:
        pattern=SPLIT
    for m in pattern.finditer(text,clause.start,clause.end):
        yield start,m.start()
        start=m.end()
    yield start,clause.end


def refine(text,clauses,candidates,hits,factory,next_id):
    def trim(a,b):
        while a<b and text[a] in TRIM:
            a+=1
        while b>a and text[b-1] in TRIM:
            b-=1
        return a,b

    def put(a,b,field,uncertain,negative=False,replace=False):
        q=text[a:b]
        if not q or len(q)>180:
            return
        inside=[c for c in candidates if c.start is not None and a<=c.start<c.end<=b]
        if not replace and any(c.start==a and c.end==b and c.is_negated==negative and
                               c.proposed_status==('unclear' if uncertain else 'confirmed') for c in inside):
            return
        if replace:
            candidates[:]=[c for c in candidates if c not in inside]
        dimension={'timeline':'timeline','budget':'constraints','technicalConstraints':'constraints',
                   'pagesAndScope':'deliverables'}.get(field,'features')
        question={'timeline':'Which date is binding for delivery?',
                  'budget':'What amount and currency are approved?',
                  'technicalConstraints':'Which measurable standard or reference should we follow?'}.get(field,
                  f'What exactly should be included for “{q}” at launch?')
        title='Needs clarification' if uncertain else 'Explicit exclusion' if negative else 'Requested item'
        candidates.append(factory(candidate_id=next_id("scope"),dimension=dimension,brief_field_key=field,
            title=f"{title}: {q}",summary=question if uncertain else f"{title} in the client message.",
            quote=q,start=a,end=b,vague_terms=[q] if uncertain else [],
            clarification_needed=question if uncertain else None,source_origin="client",
            is_negated=negative,is_hedged=uncertain,has_vague=uncertain,
            has_concrete_value=not uncertain,proposed_status="unclear" if uncertain else "confirmed"))

    for cl in clauses:
        for left,right in ranges(text,cl):
            a,b=trim(left,right)
            if b<=a:
                continue
            part=text[a:b]
            lw=LEAD_WRAP.match(part)
            if lw and len(text[a+lw.end():b].strip())>=3:
                a,b=trim(a+lw.end(),b)
                if b<=a:
                    continue
                part=text[a:b]
            # Requests to discuss a possibility should not create commitments.
            if text[right-1:right]=="?" and re.match(r"(?:could|can|should|would|do) (?:we|you|I)\b",part,re.I):
                put(a,b,"features",True,replace=True)
                continue
            clash=conflict(part)
            if clash and len(part)<=180:
                # Retain unrelated scope. Remove only individual disputed amounts or dates.
                token=MONEY if clash=="budget" else DATE
                candidates[:]=[c for c in candidates if not (c.start is not None and a<=c.start<c.end<=b
                               and (c.brief_field_key==clash or token.search(c.quote or "")))]
                put(a,b,clash,True)
                continue
            cmd=COMMAND.match(part)
            hedge=HEDGE.search(part)
            subjective=SUBJECTIVE.search(part)
            if hedge or subjective:
                # Keep natural subject/modal phrasing ('we are debating...', 'could we stay near...');
                # only trim long unrelated prefixes before a hedge cue.
                low=part.lower()
                if (hedge and hedge.start()>0
                        and len(part[:hedge.start()].split())>=4
                        and not re.search(r"if possible|nice to have|pakka nahi|ho sake|optional|flexible|pata nahi",low)):
                    a+=hedge.start()
                if not hedge and (cmd or len(part.split())>10):
                    continue
                if not hedge and re.search(r"\b(?:build|create|make|site|website|app|need|want|platform|launch|ready)\b",low):
                    continue
                if len(text[a:b].split())>16:
                    continue
                if MONEY.search(part) or re.search(r"budget|affordable|pricing|spend",low):
                    field="budget"
                elif DATE.search(part) or re.search(r"\b(?:soon|asap|jaldi|month|weeks?|deadline|delivery|rush|tomorrow|break)\b",low):
                    field="timeline"
                else:
                    field="technicalConstraints" if subjective and not hedge else "features"
                ambiguous=bool(hedge and re.search(r"\b(?:maybe|possibly|might|perhaps|optional|debating|considering|undecided|not sure|no decision|if possible|nice to have|shayad|ho sake|pakka nahi|ideally|roughly|around|near|approximately)\b",low))
                if ambiguous:
                    # Some legacy exclusions include punctuation or an entire sentence.
                    # Only remove clauses with the feature inside this ambiguous unit.
                    candidates[:]=[c for c in candidates if not (c.is_negated and c.start is not None
                                   and a<=c.start<b and c.end<=right)]
                    candidates[:]=[c for c in candidates if not (c.start is not None and a<=c.start<c.end<=b and c.proposed_status=='confirmed')]
                put(a,b,field,True)
                continue
            if not cmd or len(part.split())>12 or UNSAFE.search(part) or text[right-1:right]=="?":
                continue
            verb=cmd['verb'].lower()
            neg=verb in NEG
            body=cmd['body']
            if re.match(r"(?:idea|decision|need|problem|doubt|one|later|more|less|earlier|longer|matter|rush|budget|deadline|preference|information|details|clue|limit|changes)\b",body,re.I):
                continue
            if re.search(r"\b(?:website|app|site|portal|platform|system|store|software)\b",body,re.I) and not neg and verb in ('we need','i need'):
                continue
            if re.search(r"\b(?:and|with|for|then)\b|,",body,re.I):
                continue
            field="technicalConstraints" if TECH.search(body) else "pagesAndScope" if FORMAT.search(body) else "features"
            if neg:
                # Existing feature exclusions already carry normalized titles.
                prior=[c for c in candidates if c.is_negated and c.start==a and c.end<=b]
                if len(prior)==1:
                    prior[0].end,prior[0].quote=b,part
                    continue
                put(a,b,field,False,negative=True,replace=True)
            else:
                start=a+cmd.start("body")
                if any(c.start==start and c.end==b for c in candidates):
                    continue
                nested=[c for c in candidates if c.start is not None and start<=c.start<c.end<=b]
                if any(c.proposed_status!="confirmed" for c in nested):
                    continue
                if len(nested)==1 and (nested[0].brief_field_key==field or nested[0].brief_field_key=="features"):
                    existing=nested[0]
                    existing.start,existing.end,existing.quote=start,b,body
                elif not nested:
                    put(start,b,field,False)
    active={c.candidate_id for c in candidates}
    hits[:]=[h for h in hits if h["findingId"] in active]
