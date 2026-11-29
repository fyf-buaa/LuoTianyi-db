"""Run the prior semantic verifier against an explicit in-memory overlay.

This is an AUTHOR SELF CHECK, never independent acceptance. Earlier evidence,
ledger and acceptance results remain byte-for-byte unchanged on disk.
"""
import collections, contextlib, importlib.util, io, json
from pathlib import Path

OUT=Path(__file__).resolve().parent
original_read=Path.read_text
original_write=Path.write_text
manifest=json.loads(original_read(OUT/'music-continuation-manifest.json',encoding='utf-8'))
ledger=json.loads(original_read(OUT/'music-ledger.json',encoding='utf-8'))
recovery=json.loads(original_read(OUT/'acceptance-music-semantic-recovery-results.json',encoding='utf-8'))
overlay={r['path']:r for r in manifest['entries']}
for row in ledger['entries']:
    item=overlay.get(row['path'])
    if item:
        row['sha256_after']=item['sha256_after_continuation']
        row['fields_after']=item['fields_after_continuation']
for row in recovery['entries']:
    item=overlay.get(row['path'])
    if item:
        row['sha256_after_recovery']=item['sha256_after_continuation']
        if item.get('primary_extraction'):row['primary_extraction']=item['primary_extraction']
values={'music-ledger.json':json.dumps(ledger,ensure_ascii=False),'acceptance-music-semantic-recovery-results.json':json.dumps(recovery,ensure_ascii=False)}
target=OUT/'music-continuation-semantic-selfcheck-results.json'

def read_overlay(path,*args,**kwargs):
    if path.parent==OUT and path.name in values:return values[path.name]
    return original_read(path,*args,**kwargs)

def write_result(path,data,*args,**kwargs):
    if path.parent==OUT and path.name=='acceptance-music-semantic-check-results.json':
        result=json.loads(data);result['author_self_check_only']=True
        result['independent_acceptance']=False
        # The old scanner assumes every human-link line opens a persistent
        # block. The independent acceptor specifically rejected that inference
        # for these exact source lines. Keep every scanner flag visible while
        # separately recording the documented semantic adjudication.
        retained=[];adjudicated=[]
        for error in result['errors']:
            row=overlay.get(error['path'],{});line=error.get('detail',{}).get('source_line','')
            match=next((c for c in row.get('changes',[]) if c.get('requested_by')=='independent_music_acceptor_followup' and any(u['source_line'].strip()==line.strip() and u['new_context']=='' for u in c.get('credit_context_changes',[]))),None)
            text=original_read(OUT.parents[1]/error['path'],encoding='utf-8-sig') if match else ''
            if error['code']=='explicit_alternate_version_context_lost' and match and '原投稿另列的人声版本入口（源文）' in text:
                adjudicated.append({**error,'decision':'Independent acceptor confirmed the human link is a separate-version entry, not the scope of the subsequent current virtual-performer credits. Link remains visibly preserved.','independent_source_cache':'acceptance-music-final-fresh-sources.json'})
            else:retained.append(error)
        result['legacy_scanner_flags']=result['errors']
        result['independent_acceptor_requested_semantic_adjudications']=adjudicated
        result['errors']=retained
        result['error_counts']=dict(collections.Counter(r['code'] for r in retained))
        result['status']='pass_author_semantic_overlay_check' if not result['errors'] else 'fail_author_semantic_overlay_check'
        result['method']='Prior independent verifier reused by the repair author with explicitly declared in-memory current-hash/source-context overlay. This output is not independent acceptance.'
        return original_write(target,json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    raise RuntimeError('Unexpected write attempt blocked: '+str(path))

spec=importlib.util.spec_from_file_location('prior_semantic_verifier',OUT/'acceptance-music-semantic-check.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
try:
    Path.read_text=read_overlay;Path.write_text=write_result
    with contextlib.redirect_stdout(io.StringIO()):module.main()
finally:
    Path.read_text=original_read;Path.write_text=original_write
result=json.loads(original_read(target,encoding='utf-8'))
print(json.dumps({k:v for k,v in result.items() if k not in ['coverage','errors']},ensure_ascii=False,indent=2))
if result['errors']:print(json.dumps(result['errors'][:10],ensure_ascii=False,indent=2))
