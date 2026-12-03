"""Score English predictions after mapping option keys to canonical Chinese identities.
Uses the combined test.jsonl by default; use --test eligible.jsonl for the optional check-passed subset. Prediction JSONL: {"id":"sda_...","labels":{"question_id":"exact English option key"}}.
"""
import argparse,json
from pathlib import Path
from score_predictions import read_rows,score

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--test',type=Path,default=Path(__file__).parent/'test.jsonl');p.add_argument('--predictions',required=True,type=Path);p.add_argument('--output',type=Path);a=p.parse_args()
 rows=read_rows(a.test);pred=read_rows(a.predictions);mappings={};normalized=[]
 for r in rows:
  maps=json.loads(r['label_mapping_json']);reverse={q:{x['en']:x['zh'] for x in pairs} for q,pairs in maps.items()};mappings[r['id']]=reverse
  req=json.loads(r['request_json']);gold=json.loads(r['reference_labels_json'])
  for q,spec in req['questions'].items():spec['criteria']={reverse[q][k]:v for k,v in spec['criteria'].items()}
  normalized.append({**r,'request_json':json.dumps(req,ensure_ascii=False),'reference_labels_json':json.dumps({q:reverse[q][label] for q,label in gold.items()},ensure_ascii=False)})
 normalized_pred=[]
 for r in pred:
  if r['id'] not in mappings:raise ValueError('Unknown prediction ID: '+r['id'])
  reverse=mappings[r['id']];normalized_pred.append({'id':r['id'],'labels':{q:(reverse.get(q,{}).get(label,'__INVALID_ENGLISH_OPTION__') if isinstance(label,str) else label) for q,label in r['labels'].items()}})
 result=score(normalized,normalized_pred);result['option_identity']='Normalized to Chinese source identities via one-to-one per-question label mapping; compare only identical paired IDs.'
 text=json.dumps(result,ensure_ascii=False,indent=2)+'\n'
 if a.output:a.output.write_text(text)
 else:print(text)
if __name__=='__main__':main()
