"""Independent whole-batch verification of the P1 semantic recovery."""
import collections
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import re

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
sp=importlib.util.spec_from_file_location('independent_music',OUT/'acceptance-music.py')
a=importlib.util.module_from_spec(sp);sp.loader.exec_module(a)


def all_sections(text):
    matches=list(re.finditer(r'^### ([^\n]+)\s*$',text,re.M))
    return [(m.group(1).strip(),text[m.end():matches[i+1].start() if i+1<len(matches) else len(text)].strip()) for i,m in enumerate(matches)]


def normalize(text):
    return '\n'.join(line.rstrip() for line in text.replace('\r\n','\n').strip().splitlines())


def quote(text):
    return '\n'.join('> '+line if line else '>' for line in text.splitlines())


def explicit_contexts(desc):
    """Recognize only anchored section markers, never incidental song lists."""
    state=('', '')
    output=[]
    for line in desc.splitlines():
        clean=line.strip().strip('—-#【】[]()（） \t').strip()
        if re.fullmatch(r'(?:(?:原曲|原版|原|翻调|翻唱)\s*(?:staff|stf)(?:列表)?)[：: ]*',clean,re.I):
            state=('original' if clean.startswith(('原曲','原版','原')) else 'current',line.strip())
        elif re.fullmatch(r'(?:staff|stf|staff列表|制作人员|制作组)[：: ]*',clean,re.I):
            state=('current',line.strip())
        elif re.match(r'^(?:人声本家|人聲本家|人声版|人本)(?:[：:\s].*)?$',clean,re.I):
            state=('human',line.strip())
        elif re.match(r'^(?:SV本家|VC本家|Vocaloid本家|Vocaloid本|SV|VC)(?:[：:\s].*)?$',clean,re.I):
            state=('current',line.strip())
        output.append(state)
    return output


def main():
    ledger=json.loads((OUT/'music-ledger.json').read_text(encoding='utf-8'))['entries']
    rows=[r for r in ledger if r['external_review']=='identity_and_original_video_cross_checked']
    with gzip.open(OUT/'music-originals.jsonl.gz','rt',encoding='utf-8') as f:
        originals={r['path']:r for r in map(json.loads,f)}
    report=json.loads((OUT/'acceptance-music-semantic-recovery-results.json').read_text(encoding='utf-8'))
    records={r['path']:r for r in report['entries']}
    cache={}
    with gzip.open(OUT/'music-bilibili-metadata.jsonl.gz','rt',encoding='utf-8') as f:
        for item in map(json.loads,f):
            if item.get('status')=='ok':cache[item['bvid']]=item['response']['data']
    for filename in ['acceptance-music-fresh-sources.json','acceptance-music-fresh-extended.json']:
        for item in json.loads((OUT/filename).read_text(encoding='utf-8'))['responses']:
            if item.get('http_status')==200 and item.get('response',{}).get('code')==0 and item.get('response',{}).get('data',{}).get('bvid'):
                cache[item['response']['data']['bvid']]=item['response']['data']
    errors=[];counts=collections.Counter();coverage=[]
    def issue(path,code,detail):errors.append({'path':path,'code':code,'detail':detail})
    if set(records)!={r['path'] for r in rows} or len(records)!=len(report['entries']):
        issue('*','recovery_coverage','Must cover every accepted music document exactly once.')
    for row in rows:
        path=row['path'];text=(ROOT/path).read_text(encoding='utf-8-sig');raw=(ROOT/path).read_bytes();old=originals[path]['content'];record=records.get(path,{})
        history=a.section(text,'原导入线索（未逐项核实）')
        source=a.section(text,'原投稿署名与版本信息（来源限定）')
        if not history or '它们不属于上述指定投稿已核对的事实' not in history:
            issue(path,'history_not_visible_or_not_qualified','Distinct old content needs visible explicit unverified scope.')
        if not source or '不据此宣称演唱全阵容已穷尽' not in source:
            issue(path,'primary_summary_scope_missing','Source statements must be distinguished from complete-current-roster proof.')
        f,_=a.fields(text)
        if '演唱全阵容与主辅分工未逐项确认' not in f.get('核验状态','') or '数据库列示的歌手可能只是主源阵容的子集' not in a.section(text,'核验说明'):
            issue(path,'whole_roster_still_claimed','Required conservative relation/singer scope is absent.')
        if hashlib.sha256(raw).hexdigest()!=record.get('sha256_after_recovery') or hashlib.sha256(raw).hexdigest()!=row.get('sha256_after'):
            issue(path,'recovery_final_hash','Recovery record or final ledger differs from actual bytes.')
        expected=[];excluded=[]
        supplied_excluded=[{'section':r['section'],'text':r['text']} for r in record.get('excluded_biography_template_lines',[])]
        remaining_exclusions=collections.Counter((r['section'],r['text']) for r in supplied_excluded)
        for heading,body in all_sections(old):
            if heading=='基本信息':continue
            kept=[]
            for line in body.splitlines():
                is_bio=(heading=='演唱者' and line.startswith('- **')) or (heading=='创作团队' and line.startswith('- **P主/作者**'))
                if remaining_exclusions[(heading,line)] and not is_bio:
                    issue(path,'disallowed_unique_content_exclusion',{'heading':heading,'line':line})
                if remaining_exclusions[(heading,line)] and is_bio:
                    excluded.append({'section':heading,'text':line})
                    remaining_exclusions[(heading,line)]-=1
                else:kept.append(line)
            content='\n'.join(kept).strip()
            if content:expected.append({'heading':heading,'body':content})
        supplied=[{'heading':r['heading'],'body':r['body']} for r in record.get('original_sections_preserved',[])]
        if expected!=supplied:
            issue(path,'original_unique_sections_not_exactly_recovered',{'expected_section_names':[r['heading'] for r in expected],'actual_section_names':[r['heading'] for r in supplied]})
        if any(remaining_exclusions.values()) or collections.Counter((r['section'],r['text']) for r in excluded)!=collections.Counter((r['section'],r['text']) for r in supplied_excluded):
            issue(path,'excluded_biography_log_incomplete','Every logged exclusion must match a permitted original template line, and every other original word must be visibly preserved.')
        for original in expected:
            rendered='> 原段落：'+original['heading']+'\n>\n'+quote(original['body'])
            if normalize(rendered) not in normalize(history):issue(path,'recovered_section_not_visible',original['heading'])
            counts['original_unique_sections_visible']+=1
            if original['heading']=='歌词':counts['original_lyrics_sections_visible']+=1
        for item in record.get('original_sections_preserved',[]):
            if hashlib.sha256(item['body'].encode()).hexdigest()!=item['sha256']:issue(path,'preserved_section_log_hash',item['heading'])
        for item in record.get('excluded_biography_template_lines',[]):
            if hashlib.sha256(item['text'].encode()).hexdigest()!=item['sha256']:issue(path,'excluded_template_log_hash',item['section'])
        counts['excluded_template_lines_traceable']+=len(excluded)
        for url in row.get('source_urls',[]):
            if url not in text:issue(path,'original_source_url_not_visible',url)
        primary=cache.get(f.get('视频ID'),{})
        if record.get('primary_bvid')!=f.get('视频ID') or not primary:
            issue(path,'primary_extraction_identity','Exact primary cache is missing or wrong.')
        desc=primary.get('desc','');primary_lines=[line.strip() for line in desc.splitlines()];line_contexts=explicit_contexts(desc)
        extracted=record.get('primary_extraction',{})
        for credit in extracted.get('credit_lines',[]):
            rawline=credit.get('source_line','').strip();rendered=credit.get('text','').strip()
            if rawline not in primary_lines:issue(path,'credit_not_in_primary_description',rawline)
            if rendered!=rawline:issue(path,'credit_prefix_or_role_was_cut',{'source':rawline,'rendered':rendered})
            if rendered not in source:issue(path,'primary_credit_not_visible',rendered)
            context=credit.get('context','')
            if context and context not in desc:issue(path,'invented_credit_context',context)
            if context and context not in source:issue(path,'credit_context_not_visible',context)
            positions=[index for index,line in enumerate(primary_lines) if line==rawline]
            relevant=[line_contexts[index] for index in positions]
            if relevant and all(kind in ['human','original'] for kind,marker in relevant) and not context:
                issue(path,'explicit_alternate_version_context_lost',{'source_line':rawline,'expected_markers':sorted({marker for kind,marker in relevant})})
            if context and positions:
                # A general STAFF heading starts a new attribution block; a
                # previously mentioned unrelated song's VC-version link must
                # not continue to label all later current-song credits.
                valid_context=False
                for index in positions:
                    for previous in range(index,-1,-1):
                        if primary_lines[previous]==context:
                            intervening=primary_lines[previous+1:index]
                            if not any(re.fullmatch(r'[【\[ ]*(?:STAFF|STF|Staff列表)[】\] ：:]*',line,re.I) for line in intervening):valid_context=True
                if not valid_context:issue(path,'stale_context_crosses_STAFF_reset',{'context':context,'source_line':rawline})
            counts['primary_credit_lines_independently_mapped']+=1
        if extracted.get('credit_lines'):counts['documents_with_primary_credit_lines']+=1
        coverage.append({'path':path,'original_sections_checked':len(expected),'excluded_template_lines_checked':len(excluded),'primary_credit_lines_checked':len(extracted.get('credit_lines',[])),'sha256':hashlib.sha256(raw).hexdigest()})
        counts['documents_checked']+=1
    known={
        'music/buzhisuoyun.md':['猫村','原投稿第二棒署名'],
        'music/lianchuishenyuan.md':['文劲松','PV画面使用的旧版歌手不并入本次音轨演唱字段'],
        'music_non_luotianyi/wangyizhedezaoyu.md':['客演署名（原投稿标题）','乐正龙牙','主唱/辅助人声分工待核实'],
        'music_non_luotianyi/c204.md':['应援歌曲第二弹','时间机器名称','历史导入参考链接，可能错误或对应其他版本，未作当前事实证据'],
        'suspicious_music/mulanxing.md':['来源上下文：原曲staff'],
    }
    for path,phrases in known.items():
        text=(ROOT/path).read_text(encoding='utf-8-sig')
        for phrase in phrases:
            if phrase not in text:issue(path,'known_semantic_defect_not_explicitly_addressed',phrase)
    for path in ['music/neijuanrensheng.md','music_non_luotianyi/guanyunideshikonglvxing.md','music_non_luotianyi/xingseyuezhang.md']:
        text=(ROOT/path).read_text(encoding='utf-8-sig')
        if '版本待核' not in text and '署名冲突' not in text and '不一致' not in text:
            issue(path,'human_title_description_ambiguity_not_visible','Source title and human-performer credit need explicit unresolved/version scope.')
    result={'as_of':'2026-11-29','independent_author_recovery_code_run_or_imported':False,'counts':dict(counts),'errors':errors,
            'error_counts':dict(collections.Counter(r['code'] for r in errors)),'coverage':coverage,
            'status':'pass_bounded_semantic_recovery' if not errors else 'fail_pending_corrections',
            'scope':'Every affected document and preserved section checked against the original archive, all excluded template lines mapped, and extracted credit lines checked against primary raw metadata. This verifies truthful retention and source scope, not every historical claim or complete vocalist roster.'}
    (OUT/'acceptance-music-semantic-check-results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k not in ['coverage','errors']},ensure_ascii=False,indent=2))
    print(json.dumps(errors[:15],ensure_ascii=False,indent=2))

if __name__=='__main__':main()
