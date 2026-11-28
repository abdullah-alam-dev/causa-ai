"""Proof checks, not a statistical entailment model.

Lexical similarity is never evidence of semantic support. A fact must preserve a
complete assertion, entity order, modality, negation, quantities and time scope.
General paraphrases/causal explanations require model reasoning and remain inferences.
"""
import re
from decimal import Decimal, DecimalException
from fractions import Fraction

UNITS={
    'ns':('time',Decimal('0.000000001')),'us':('time',Decimal('.000001')),
    'ms':('time',Decimal('.001')),'millisecond':('time',Decimal('.001')),'milliseconds':('time',Decimal('.001')),
    's':('time',Decimal(1)),'second':('time',Decimal(1)),'seconds':('time',Decimal(1)),
    'min':('time',Decimal(60)),'minutes':('time',Decimal(60)),
    'B':('bytes',Decimal(1)),'bytes':('bytes',Decimal(1)),
    'KB':('bytes',Decimal(1000)),'MB':('bytes',Decimal(1000000)),
    'KiB':('bytes',Decimal(1024)),'MiB':('bytes',Decimal(1048576)),
    'GB':('bytes',Decimal(1000000000)),'GiB':('bytes',Decimal(1073741824)),
    '%':('percent',Decimal(1))}
QUANTITY=re.compile(r'(?<![\w.])(-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)\s*('+ '|'.join(sorted(UNITS,key=len,reverse=True))+r')?(?!\w)')
NON_OBSERVED=re.compile(r'\b(example|documentation|training|hypothetical|simulation|rehearsal|dry.run|synthetic sample|test fixture)\b',re.I)
UNCERTAIN=re.compile(r'\b(may|might|could|possibly|perhaps|alleged|unconfirmed|suspected)\b',re.I)
NEGATED=re.compile(r"\b(no|not|never|neither|without|unchanged|absent)\b|n't\b",re.I)


def statements(text):
    # A record is the provenance unit. Splitting clauses can detach modality,
    # attribution or context from the assertion being quoted.
    return [text.strip()] if text.strip() else []


def context(record):
    declared=record.get('context','observed')
    if declared!='observed' or '?' in record.get('text','') or NON_OBSERVED.search(record.get('text','')): return 'non-observational'
    if UNCERTAIN.search(record.get('text','')): return 'uncertain'
    return 'observed'


def canonical(text):
    """Typed exact tokens: raw text cannot impersonate a numeric token.

    Only quantities normalize. No tense/role/negation/paraphrase inference.
    Fractions preserve arbitrary input precision within a bounded exponent.
    """
    result=[];end=0
    for m in QUANTITY.finditer(text.strip()):
        value=Decimal(m.group(1))
        if abs(value.as_tuple().exponent)>1000 or len(value.as_tuple().digits)>4000:
            raise ValueError('Quantity exceeds verification budget')
        dim,factor=UNITS.get(m.group(2),('scalar',Decimal(1)))
        result.extend([('text',text.strip()[end:m.start()]),('quantity',dim,Fraction(value)*Fraction(factor))])
        end=m.end()
    result.append(('text',text.strip()[end:]))
    return tuple(result)


def support(claim,source):
    """Whole-record preservation, never semantic entailment certification."""
    if not isinstance(claim,str) or not isinstance(source,str) or not claim.strip():return False,0.0
    try:
        valid=canonical(claim)==canonical(source)
        return valid,1.0 if valid else 0.0
    except (DecimalException,ValueError,TypeError,OverflowError):return False,0.0


def integrity(claims,events):
    lookup={e['id']:e for e in events}; checked=[]
    for item in claims:
        c=item if isinstance(item,dict) else {}
        refs=c.get('citations',[]); refs=refs if isinstance(refs,list) else []
        text=c.get('text',''); text=text if isinstance(text,str) else ''
        valid=bool(refs) and all(isinstance(r,str) and r in lookup for r in refs)
        reliable=valid and all(context(lookup[r])=='observed' for r in refs)
        supported=reliable and all(support(text,lookup[r]['text'])[0] for r in refs)
        reason='Whole source record preserved (provenance only; semantic support requires review)' if supported else 'Not verified: invalid citation, unreliable context, or assertion meaning/order/quantity/scope not preserved'
        checked.append(dict(text=text,citations=refs,valid_citations=valid,supported=bool(supported),semantic_coverage=1.0 if supported else 0.0,category='verified_source_excerpt' if supported else 'unverified',reason=reason))
    return dict(claims=checked,total=len(checked),valid=sum(c['valid_citations'] for c in checked),supported=sum(c['supported'] for c in checked),unsupported=sum(not c['supported'] for c in checked))


def hazards(events):
    return [dict(event_id=e['id'],kind=context(e),reason='Source context is not an observed assertion') for e in events if context(e)!='observed']
