"""Evaluate only fresh independent responses, not the author's caches."""
import collections
import datetime as dt
import importlib.util
import json
from pathlib import Path
import re

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
sp=importlib.util.spec_from_file_location('independent_music',OUT/'acceptance-music.py')
a=importlib.util.module_from_spec(sp);sp.loader.exec_module(a)

def main():
    attempts=[]
    for filename in ['acceptance-music-fresh-sources.json','acceptance-music-fresh-extended.json']:
        attempts+=json.loads((OUT/filename).read_text(encoding='utf-8'))['responses']
    latest={}
    for row in attempts:
        if row.get('http_status')==200 and ('bilibili.com' not in row['url'] or row.get('response',{}).get('code')==0):
            latest[row['url']]=row
    unique={row['url'] for row in attempts}
    errors=[];checks=[];notes=[]
    grouped=collections.defaultdict(dict)
    for row in latest.values():
        if row.get('path'):grouped[row['path']][row['kind']]=row
    ledger={row['path']:row for row in json.loads((OUT/'music-ledger.json').read_text(encoding='utf-8'))['entries']}
    for path,records in grouped.items():
        if 'original_video' not in records or 'catalog_song' not in records:continue
        doc=(ROOT/path).read_text(encoding='utf-8-sig');f,_=a.fields(doc)
        primary=records['original_video']['response']['data'];song=records['catalog_song']['response'];bvid=f.get('视频ID')
        matching_pvs=[p for p in song.get('pvs',[]) if p.get('service')=='Bilibili' and bvid in a.BV.findall(p.get('url','')+p.get('extendedMetadata',{}).get('json',''))]
        result={'path':path,'primary_url':records['original_video']['url'],'catalog_url':records['catalog_song']['url'],
                'primary_title':primary.get('title'),'primary_uploader':primary.get('owner',{}),
                'catalog_id':song.get('id'),'catalog_song_type':song.get('songType'),'catalog_original_version_id':song.get('originalVersionId'),
                'bilibili_publication_day':a.metadata_day(primary),'catalog_publication_day':(song.get('publishDate') or '')[:10],
                'document_publication_day':f.get('B站投稿日期'),'document_release_field':f.get('发行日期'),
                'title_alias_match':a.norm(f.get('曲名','')) in a.names(song),
                'exact_BV_match':primary.get('bvid')==bvid,
                'matching_enabled_original_PVs':sum(p.get('pvType')=='Original' and not p.get('disabled') for p in matching_pvs)}
        result['identity_date_checks_pass']=result['title_alias_match'] and result['exact_BV_match'] and result['matching_enabled_original_PVs']==1 and f.get('B站投稿日期')==a.metadata_day(primary)
        if not result['identity_date_checks_pass']:errors.append({'path':path,'code':'fresh_exact_identity_or_date_mismatch','detail':result})
        if ledger[path].get('new_record'):
            result['official_uid_confirmed']=primary.get('owner',{}).get('mid')==36081646
            result['earliest_release_left_unasserted']=not f.get('发行日期')
            if not result['official_uid_confirmed'] or not result['earliest_release_left_unasserted']:
                errors.append({'path':path,'code':'new_official_scope_mismatch'})
        if f.get('发行日期') and not f.get('发行日期','').startswith(a.metadata_day(primary)):
            notes.append({'path':path,'kind':'inherited_release_field_not_equal_video_publication','document':f.get('发行日期'),'video_day':a.metadata_day(primary),'decision':'Do not automatically overwrite an inherited earliest-release field with a video/version date.'})
        checks.append(result)
    char=next(r['response'] for r in latest.values() if r['kind']=='official_character_profile')
    yanhe=next(r for r in char.get('result',[]) if r.get('name')=='言和')
    card=next(r['response']['data']['card'] for r in latest.values() if r['kind']=='official_character_account')
    official=next(r['response']['data']['card'] for r in latest.values() if r['kind']=='official_upload_account')
    official_checks={
        'yanhe_official_profile_links_UID406948276':yanhe.get('bilibili',{}).get('url')=='https://space.bilibili.com/406948276',
        'yanhe_official_profile_uses_female_pronoun_and_neutral_voice':'她' in yanhe.get('charter_text','') and '略带中性的声线' in yanhe.get('charter_text',''),
        'yanhe_verified_account_female':card.get('sex')=='女' and card.get('official_verify',{}).get('desc')=='言和官方账号',
        'luotianyi_UID36081646_identity':str(official.get('mid'))=='36081646' and official.get('name')=='洛天依' and 'Vsinger旗下虚拟歌手' in official.get('sign',''),
    }
    if not all(official_checks.values()):errors.append({'code':'official_character_identity','detail':official_checks})
    # Explicit factual findings from the two-way semantic source review.
    semantic_findings=[
        {'path':'music/buzhisuoyun.md','source_bvid':'BV1wW411474z','finding':'Original source second relay leg explicitly credits 猫村、言和、乐正绫; pre-remediation table/database omit 猫村. All six relay credits and planners are directly available in the original description.','priority':'P1_batch_scope'},
        {'path':'music/lianchuishenyuan.md','source_bvid':'BV1nx411m7jz','finding':'Original title and description credit human singer 文劲松 alongside 洛天依. 言和 refers to a reused PV version and must not be mis-added to this audio.','priority':'P1_batch_scope'},
        {'path':'music_non_luotianyi/wangyizhedezaoyu.md','source_bvid':'BV1Mx411j7Vm','finding':'Source title explicitly says feat.乐正龙牙; exact database song lists only 言和. Main/support role is not established merely by title; source discrepancy must remain visible.','priority':'P1_batch_scope'},
        {'path':'suspicious_music/mulanxing.md','source_bvid':'BV1Hz411b7sn','finding':'苍穹 occurs under original-song staff, not the present 乐正绫 cover. Automatic reverse-vocalist candidate rejected.','priority':'false_positive_excluded'},
        {'path':'music_non_luotianyi/c204.md','source_bvid':'BV1DV411x7KQ','finding':'Primary description directly supports 心绫之旅应援歌曲第二弹, the C204 time-machine-name origin, and specific planners/credits. The inherited purported remaster BV1s8411w7Hh currently resolves to 日常; it must remain an unverified/wrong historical link, not reinstated as proven C204 evidence.','priority':'P1_batch_scope'},
        {'path':'music/bingjiaoshaonv.md','source_bvid':'BV1z9AGeKE4Q','finding':'Primary description says 洛天依（ACE） while database labels 洛天依AI (X Studio); platform is an unresolved source conflict, not a verified project-engine value.','priority':'qualified_unresolved'},
    ]
    result={'as_of':'2026-11-29','distinct_requested_endpoints':len(unique),'response_attempts_including_failed_attempts':len(attempts),
            'valid_exact_endpoints':len(latest),'selected_music_records_with_fresh_primary_and_catalog':len(checks),
            'all_requested_endpoints_eventually_valid':set(latest)==unique,'checks':checks,'official_checks':official_checks,
            'semantic_findings':semantic_findings,'notes':notes,'errors':errors,
            'status':'fresh_exact_metadata_checks_pass_semantic_remediation_still_requires_independent_verification' if not errors else 'fail',
            'scope':'Fresh requests cover deliberately selected high-risk exact endpoints only. They do not externally verify all 12058 records, every singer role, original first-release date, lyrics, or inherited description.'}
    (OUT/'acceptance-music-external-checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k not in ['checks','semantic_findings']},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
