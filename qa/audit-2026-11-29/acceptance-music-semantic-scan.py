"""Independent bidirectional vocalist and description-preservation risk scan."""
import collections
import gzip
import importlib.util
import json
from pathlib import Path
import re

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
spec=importlib.util.spec_from_file_location('independent_music',OUT/'acceptance-music.py')
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)

def main():
    ledger=json.loads((OUT/'music-ledger.json').read_text(encoding='utf-8'))['entries']
    with gzip.open(OUT/'music-originals.jsonl.gz','rt',encoding='utf-8') as f:
        originals={r['path']:r['content'] for r in map(json.loads,f)}
    meta={}
    with gzip.open(OUT/'music-bilibili-metadata.jsonl.gz','rt',encoding='utf-8') as f:
        for r in map(json.loads,f):
            if r.get('status')=='ok':meta[r['bvid']]=r['response']['data']
    aliases={**a.SINGERS,'心华':'member:xin-hua','星塵':'member:xing-chen','初音未来':'member:miku','初音未來':'member:miku',
             '猫村':'other:nekomura-iroha','猫村いろは':'other:nekomura-iroha','Nekomura Iroha':'other:nekomura-iroha',
             '神威がくぽ':'other:gackpo','神威乐步':'other:gackpo','鏡音リン':'other:rin','镜音铃':'other:rin','鏡音レン':'other:len','镜音连':'other:len',
             '鏡音レン':'other:len','KAITO':'other:kaito','MEIKO':'other:meiko','VY1':'other:vy1','VY2':'other:vy2','IA':'other:ia',
             '重音テト':'other:teto','重音Teto':'other:teto','重音teto':'other:teto','v flower':'other:flower','v_flower':'other:flower',
             '乐正龙牙':'member:yue-zheng-long-ya','徵羽摩柯':'member:zheng-yu-mo-ke'}
    def find(text):
        refs=set()
        for name,ref in aliases.items():
            match=bool(re.search(r'(?<![A-Za-z0-9])'+re.escape(name)+r'(?![A-Za-z0-9])',text,re.I)) if name.isascii() else name in text
            if match:refs.add(ref)
        return refs
    reverse=[];title_reverse=[];descriptions=[];other_versions=[]
    seen=set();counts=collections.Counter()
    for row in ledger:
        if row['external_review']!='identity_and_original_video_cross_checked':continue
        path=row['path'];old=originals[path];text=(ROOT/path).read_text(encoding='utf-8-sig');f,_=a.fields(text)
        data=meta.get(f.get('视频ID'),{});claimed,_=a.claimed_singers(f.get('演唱',''))
        old_sections=re.findall(r'^### (.+)$',old,re.M)
        info={'path':path,'entity':row['entity'],'bvid':f.get('视频ID'),'singers':f.get('演唱'),'original_section_names':old_sections,
              'original_background_characters':len(a.section(old,'歌曲背景')),'lyrics_present_in_original':'歌词' in old_sections,
              'original_source_urls':row.get('source_urls',[])}
        descriptions.append(info)
        if info['lyrics_present_in_original']:counts['lyrics_sections_removed']+=1
        if info['original_background_characters']>=150:counts['long_specific_backgrounds_replaced']+=1
        source=a.section(old,'来源')
        oldbvs=set(a.BV.findall(source))-{f.get('视频ID')}
        for bv in oldbvs:
            d=meta.get(bv,{})
            if d and a.norm(f.get('曲名','')) in a.norm(d.get('title','')):
                other_versions.append({'path':path,'entity':row['entity'],'removed_bvid':bv,'removed_video_title':d.get('title'),
                                       'retained_bvid':f.get('视频ID'),'current_primary_title':data.get('title')})
        if row['entity'] in seen:continue
        seen.add(row['entity'])
        title_extra=find(data.get('title',''))-claimed
        if title_extra:title_reverse.append({'path':path,'entity':row['entity'],'bvid':f.get('视频ID'),'current_singers':f.get('演唱'),
                                            'extra_recognized_singers':sorted(title_extra),'source_title':data.get('title')})
        for line in data.get('desc','').splitlines():
            if not re.search(r'(?:演唱|歌姬|歌手|翻唱|Vocal(?:ist)?|歌唱)',line,re.I):continue
            if re.search(r'原staff|原版staff|原曲staff|本家staff',line,re.I):continue
            extra=find(line)-claimed
            if extra:
                reverse.append({'path':path,'entity':row['entity'],'bvid':f.get('视频ID'),'current_singers':f.get('演唱'),
                                'extra_recognized_singers':sorted(extra),'source_credit_line':line,'source_title':data.get('title')})
    result={'as_of':'2026-11-29','affected_verified_documents':len(descriptions),'affected_verified_entities':len(seen),
            'counts':dict(counts),'primary_credit_reverse_omission_candidates':reverse,'primary_title_reverse_omission_candidates':title_reverse,
            'removed_other_version_BV_candidates':other_versions,'description_replacement_coverage':descriptions,
            'scope':'Automatic reverse-direction candidates require semantic review; original-staff mentions and human dedications may not be actual additional singers. This report does not assert all candidates are defects.'}
    (OUT/'acceptance-music-semantic-risks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k!='description_replacement_coverage'},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
