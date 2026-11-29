from entities_collect import *
urls=[]
for row in rows:
    title=row['title'].split(' (')[0].strip('《》')
    if row['file'].split('/')[0] in ['timeline','events','performances','merchandise','fanworks']:
        urls.append('https://zh.moegirl.org.cn/api.php?'+urllib.parse.urlencode({'action':'query','format':'json','prop':'extracts','explaintext':1,'titles':title,'redirects':1}))
urls+=['https://vsinger.com/api/news?page='+str(i) for i in range(1,9)]
urls+=['https://zh.moegirl.org.cn/'+urllib.parse.quote(t) for t in ['洛天依','上海禾念信息科技有限公司','上海禾念信息科技有限公司/相关活动','苍穹(平行四界)','赤羽','诗岸','海伊','星尘(平行四界)','镜音铃·连','GUMI','心华']]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool: results=list(pool.map(get,list(dict.fromkeys(urls))))
print(json.dumps({'sources':len(results),'errors':sum('error' in x for x in results)},ensure_ascii=False))
