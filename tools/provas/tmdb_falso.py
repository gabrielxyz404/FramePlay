# TMDB de mentira para as provas: títulos e cartazes inventados
import json,re
from urllib.parse import urlparse,parse_qs
A='/tmp/vid/art/'
F=[('orbita','A Última Órbita',878),('mare','Maré de Inverno',18),('vidro','Cidade de Vidro',53),('ecos','Vale dos Ecos',12),('dunas','Rota das Dunas',12),('ambar','Código Âmbar',9648),('comboio','Comboio das Nove',80),('baloes','Quinze Balões',10751)]
S=[('floresta','Floresta Azul',10765),('norte','Luzes do Norte',18),('palco','Último Ato',35),('fantasmas','Chá com Fantasmas',35),('vidro','Cidade de Vidro: Noites',80),('comboio','Linha Nove',18)]
H={'access-control-allow-origin':'*','content-type':'application/json'}
pedidos=[]
def item(l,i,tv,pag=1):
    k,n,g=l[i%len(l)]; ident=(9000 if tv else 1000)+pag*100+i
    n=n if pag==1 and i<len(l) else '%s %d'%(n,pag*10+i)
    d={'id':ident,'poster_path':'/%s-p.jpg'%k,'backdrop_path':'/%s-w.jpg'%k,'genre_ids':[g],'overview':'Uma noite, uma escolha e um regresso que ninguém esperava.','adult':False,'vote_count':900-i,'media_type':'tv' if tv else 'movie'}
    d.update({'name':n,'first_air_date':'2025-03-0%d'%(i%9+1)} if tv else {'title':n,'release_date':'2026-05-0%d'%(i%9+1)}); return d
def responde(route,estado={}):
    u=urlparse(route.request.url); q={k:v[0] for k,v in parse_qs(u.query).items()}; p=u.path[2:]
    pedidos.append((p,q))
    if estado.get('morto'): return route.abort()
    tv=bool(re.search(r'/tv(/|$)',p)); l=S if tv else F
    def ok(o): route.fulfill(status=200,headers=H,body=json.dumps(o))
    m=re.match(r'/(movie|tv)/(\d+)$',p)
    if m:
        n=int(m[2]); pag=(n%1000)//100; i=n%100; d=item(l,i,tv,pag); k=l[i%len(l)][0]
        d.update({'genres':[{'id':d['genre_ids'][0],'name':'x'}],'vote_average':8.1,'external_ids':{'imdb_id':'' if i==7 else 'tt%07d'%n,'wikidata_id':'Q%d'%n},'runtime':118,'watch/providers':{'results':{'LU':{'link':'https://www.themoviedb.org/movie/%d/watch?locale=LU'%n,'flatrate':[{'provider_id':8,'provider_name':'Netflix'},{'provider_id':1796,'provider_name':'Netflix Standard with Ads'},{'provider_id':337,'provider_name':'Disney Plus'}],'rent':[{'provider_id':2,'provider_name':'Apple TV Store'}]},'PT':{}}},'episode_run_time':[45],'in_production':True,'last_air_date':'2026-10-01',
          'images':{'posters':[{'iso_639_1':None,'width':2000,'file_path':'/%s-c.jpg'%k}]},'videos':{'results':[{'site':'YouTube','type':'Trailer','key':'abcdefghijk','iso_639_1':'en','official':True,'name':'Trailer'}]}})
        c={'cast':[{'name':'Ana Teste','character':'Rita'},{'name':'Rui Teste','roles':[{'character':'Leo'}]}],'crew':[{'name':'Eva Teste','job':'Director'}]}
        d['credits']=d['aggregate_credits']=c
        if tv:
            d['seasons']=[{'season_number':s,'episode_count':6} for s in (0,1,2)]; d['created_by']=[{'name':'Eva Teste'}]
            for s in (0,1,2):
                if 'season/%d'%s in q.get('append_to_response',''): d['season/%d'%s]={'episodes':[{'episode_number':e,'name':'Capítulo %d'%e,'air_date':'2025-0%d-0%d'%(s+1,e),'still_path':'/%s-w.jpg'%k} for e in range(1,7)]}
        return ok(d)
    m=re.match(r'/find/tt0*(\d+)',p)
    if m:
        n=int(m[1]); return ok({'movie_results':[{'id':n}] if n<9000 else [],'tv_results':[{'id':n}] if n>=9000 else []})
    if p=='/search/person': return ok({'results':[{'id':5,'name':'Ana Teste','known_for_department':'Acting'}] if 'ana' in q['query'].lower() else []})
    if p.startswith('/person'): return ok({'cast':[item(F,2,False),item(S,1,True)],'crew':[]})
    pag=int(q.get('page',1))
    if p.startswith('/search'): return ok({'results':[x for x in (item(l,i,tv) for i in range(len(l))) if q['query'].lower() in (x.get('title') or x.get('name')).lower()]})
    des=3 if 'cinemas' in p or 'with_release_type' in q or 'air_date.gte' in q else 5 if 'top_rated' in p else 0
    r=[item(l,(i+des)%20,tv,pag) for i in range(20)] if pag<4 else []
    if 'with_genres' in q: r=r[::2]
    ok({'page':pag,'results':r})
def imagem(route): route.fulfill(status=200,headers={'access-control-allow-origin':'*','content-type':'image/jpeg'},body=open(A+route.request.url.split('/')[-1],'rb').read())
