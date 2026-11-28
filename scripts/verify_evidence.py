"""Verify frozen evidence hashes and recompute key scores without API calls."""
import hashlib,json
from pathlib import Path

root=Path(__file__).resolve().parents[1]
manifest=json.loads((root/'artifacts/publication-manifest.json').read_text())
for name,hashes in manifest['files'].items():
 assert hashlib.sha256((root/'artifacts'/name).read_bytes()).hexdigest()==hashes['published_sha256'],name
freeze=json.loads((root/'artifacts/correction-final-freeze.json').read_text())
assert hashlib.sha256((root/'artifacts/correction-final-holdout.json').read_bytes()).hexdigest()==freeze['holdout_sha256']
for name,hashes in manifest['source_normalization'].items():
 assert hashlib.sha256((root/name).read_bytes()).hexdigest()==hashes['published_sha256'],name
r=json.loads((root/'artifacts/correction-final-comparison.json').read_text())
assert len(r['rows'])==12
for mode in ('pipeline','baseline'):
 positive=[c for c in r['rows'] if c['expected_root'] is not None];negative=[c for c in r['rows'] if c['expected_root'] is None]
 correct=sum(c[mode]['decision_level']=='supported' and c[mode]['root_event']==c['expected_root'] for c in positive)
 false=sum(c[mode]['decision_level']=='supported' for c in negative)
 assert correct==r['metrics'][mode]['supported_positive_correct']
 assert false==r['metrics'][mode]['supported_false_acceptances']
 assert all(c[mode]['llm_calls']<=2 for c in r['rows'])
 print(f'{mode}: {correct}/{len(positive)} correct supported roots; {false}/{len(negative)} false supported adversarial diagnoses')
print('Evidence hashes, publication source hashes and recorded metrics verified. No model calls.')
