"""Add five missing recent official uploads, with publication/version scope."""
import datetime as dt
import hashlib
import importlib.util
import json
from pathlib import Path

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
sp=importlib.util.spec_from_file_location('enrich',OUT/'music-enrich.py')
e=importlib.util.module_from_spec(sp)
sp.loader.exec_module(e)


def main():
    ledger=json.loads((OUT/'music-ledger.json').read_text(encoding='utf-8'))
    existing={r['path'] for r in ledger['entries']}
    songs=e.songs()
    cache=e.metadata()
    choices={
        1061110:('dianliang-qiyu-shike-2026','点亮奇遇时刻','洛天依与OPPO Reno17系列联动主题曲。该合作及曲名由官方投稿简介直接说明。','',{}),
        1059000:('jianmian-shi-zuibang-de-shi-2026','见面是最棒的事！','洛天依与徵羽摩柯的合唱舞台投稿。官方简介称这是在武汉的特别演出，不能将视频公开日当作歌曲初版首发日。','creator:kevinz',{'作词':'Kevinz','作曲':'Kevinz','调教':'一只大水母 / 玖蝶'}),
        1058365:('shei-ting-2026','谁听','《三体》20周年主题曲；该用途和洛天依演唱由官方投稿标题、简介直接说明。','',{}),
        1045606:('zhong-mian-2026','终冕','洛天依原创故事企划《终冕》的主题曲，官方简介署名出品方为Vsinger。','',{'作词':'果汁凉菜','作曲':'iKz_茶壶','编曲':'绛舞乱丸','调教':'哈士奇P'}),
        1026251:('difu-meishijia-2026','地府美食家','官方《冰火歌会》歌曲投稿；简介注明收录于洛天依十四周年纪念专辑《四重奏》。专辑发行日尚未在本条单独核实。','',{'作词':'诶姆','作曲':'诶姆','编曲':'郑子文ZIIN','调教':'流绪','混音':'郑子文ZIIN'}),
    }
    candidates=json.loads((OUT/'music-recent-official-candidates.json').read_text(encoding='utf-8'))
    new=[]
    for song_id,(slug,title,summary,creator,credits) in choices.items():
        candidate=next(r for r in candidates if r['id']==song_id)
        item=cache[candidate['bvid']]
        data=item['response']['data']
        song=songs[song_id]
        assert data['owner']['mid']==36081646
        assert e.norm(title) in e.norm(data['title'])
        day=dt.datetime.fromtimestamp(data['pubdate'],e.audit.TZ).date().isoformat()
        assert day==candidate['date'][:10] and day<='2026-11-29'
        # Keep a corroborated vocalist family; voicebank platform is attributed
        # to VocaDB rather than inferred from generic 'AI' in an upload title.
        refs=[]
        voicebanks=[]
        supporting=[]
        for a in song.get('artists',[]):
            if 'Vocalist' not in a.get('categories',''):
                continue
            if a.get('isSupport'):
                supporting.append(a['name'])
                continue
            artist=a.get('artist')
            assert artist
            ref=e.singer_ref(artist['name'])
            assert ref
            refs.append(ref)
            voicebanks.append(artist['name']+' ('+artist['artistType']+')')
        assert 'core:luo-tian-yi' in refs
        path=ROOT/'music'/(slug+'.md')
        relative=path.relative_to(ROOT).as_posix()
        if relative in existing:
            continue
        assert not path.exists()
        bvid=candidate['bvid']
        video='https://www.bilibili.com/video/'+bvid+'/'
        fields={
            '曲名':title,'P主':creator,'演唱':', '.join(dict.fromkeys(refs)),
            '发行日期':'','B站投稿日期':day,'首发平台':'','发布平台':'bilibili',
            '引擎':'','声库记录（VocaDB）':'; '.join(voicebanks),'风格':'','标签':'官方投稿, 2026',
            **credits,'视频ID':bvid,'播放量':str(data['stat']['view']),
            '播放量查询时间':item['checked_at'],'官方投稿账号':'洛天依 / UID 36081646',
            '核验状态':'作品、演唱与官方投稿已交叉核实；初版发行日和未署名职务待核',
        }
        text=f'# music:{slug}\n## {title}\n\n### 基本信息\n| 字段 | 值 |\n|------|----|\n'
        text+=''.join(f'| {key} | {value} |\n' for key,value in fields.items())
        text+='\n### 歌曲背景\n\n'+summary+'\n\n'
        text+='### 核验说明\n\n核验截止日期为2026-11-29。官方投稿账号UID、曲名、演唱和视频投稿日期已与VocaDB原投稿记录交叉比对。B站投稿日期不自动等于歌曲首次发行日；声库平台为VocaDB收录值，尚未用官方工程信息逐项核实。未查明字段保持空缺。\n'
        if supporting:
            text+='\nVocaDB另列辅助演唱署名：'+ '、'.join(supporting)+'；其具体参与方式待官方制作名单进一步确认，不等同于主唱。\n'
        text+='\n### 来源\n\n'+f'- [洛天依官方投稿]({video})\n- [bilibili投稿元数据]({item["source_url"]})\n- [VocaDB作品记录]({candidate["vocadb_url"]})\n'
        path.write_text(text,encoding='utf-8',newline='')
        row={
            'path':relative,'absolute_path':str(path.resolve()),'entity':'music:'+slug,'new_record':True,
            'sha256_before':None,'sha256_after':hashlib.sha256(path.read_bytes()).hexdigest(),
            'structural_review':'complete','external_review':'identity_and_official_video_cross_checked',
            'changed':True,'fields':{},'fields_after':fields,'source_urls':[video,item['source_url'],candidate['vocadb_url']],
            'evidence_urls':[video,item['source_url'],candidate['vocadb_url']],'evidence_accessed_at':item['checked_at'],
            'source_publication_date':day,'video_ids':[bvid],'issues':[],
            'changes':[{'field':'new_record','old':None,'new':relative,'reason':'Missing recent official upload corroborated by official UID, work title, vocalists, publication day and original PV database link.','evidence_urls':[video,item['source_url'],candidate['vocadb_url']]}],
            'unresolved_fields':['首次发行日期','未署名制作职务','曲风','声库平台的官方工程确认'],
            'substantive_fact_change':True,'structural_change':False,'status_only_change':False,
        }
        ledger['entries'].append(row)
        new.append({'path':relative,'title':title,'bvid':bvid,'source_publication_date':day})
    e.audit.dump(OUT/'music-ledger.json',ledger)
    e.audit.dump(OUT/'music-new-records.json',new)
    print(json.dumps(new,ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
