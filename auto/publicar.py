#!/usr/bin/env python3
"""Publica UM post aprovado no Instagram via Graph API (login do Facebook).
Uso: python3 publicar.py <id-do-post>   (ids em posts.json)
Lê o token de IG_TOKEN. Imagens: URL pública em BASE_URL/<id>/NN.jpg.
Grava um registro em publicados.json para nunca publicar duas vezes."""
import json,os,sys,time,urllib.request,urllib.parse
HERE=os.path.dirname(os.path.abspath(__file__))
G="https://graph.facebook.com/v21.0"
TOKEN=os.environ.get("IG_TOKEN")
BASE=os.environ.get("BASE_URL") or open(os.path.join(HERE,"base_url.txt")).read().strip()
def call(method,path,**params):
    params["access_token"]=TOKEN
    data=urllib.parse.urlencode(params).encode()
    url=G+path
    req=urllib.request.Request(url+("?"+data.decode() if method=="GET" else ""),data=None if method=="GET" else data,method=method)
    try:
        with urllib.request.urlopen(req,timeout=120) as r: return json.load(r)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"ERRO {e.code} em {path}: {e.read().decode()[:500]}")
def ig_user():
    r=call("GET","/me/accounts",fields="name,instagram_business_account{id,username}")
    for p in r.get("data",[]):
        a=p.get("instagram_business_account")
        if a and a.get("username")=="joybarbozafotografia": return a["id"]
    for p in r.get("data",[]):
        if p.get("instagram_business_account"): return p["instagram_business_account"]["id"]
    raise SystemExit("ERRO: nenhuma conta do Instagram ligada às páginas: "+json.dumps(r)[:400])
def wait(cid):
    for _ in range(40):
        s=call("GET","/"+cid,fields="status_code").get("status_code")
        if s=="FINISHED": return
        if s in("ERROR","EXPIRED"): raise SystemExit(f"ERRO container {cid}: {s}")
        time.sleep(5)
    raise SystemExit("ERRO: container demorou demais")
def main():
    if not TOKEN: raise SystemExit("ERRO: IG_TOKEN ausente")
    if sys.argv[1]=="--story":
        name=sys.argv[2]; ig=ig_user()
        cid=call("POST",f"/{ig}/media",image_url=f"{BASE}/stories/{name}.jpg",media_type="STORIES")["id"]
        wait(cid); mid=call("POST",f"/{ig}/media_publish",creation_id=cid)["id"]
        print("STORY PUBLICADO:",name,mid); return
    if sys.argv[1]=="--teste":
        print("OK conta IG:",ig_user()); return
    pid=sys.argv[1]; posts={p["id"]:p for p in json.load(open(os.path.join(HERE,"posts.json")))}
    p=posts[pid]; logf=os.path.join(HERE,"publicados.json")
    log=json.load(open(logf)) if os.path.exists(logf) else {}
    if pid in log: print("JÁ PUBLICADO:",log[pid]); return
    ig=ig_user()
    first=p["legenda"].strip().splitlines()[0].strip()
    rec=call("GET",f"/{ig}/media",fields="caption,permalink,timestamp",limit="12").get("data",[])
    for m in rec:
        if (m.get("caption") or "").strip().startswith(first):
            print("JÁ ESTÁ NO PERFIL, nada feito:",m.get("permalink")); return
    urls=[f"{BASE}/{pid}/{i:02d}.jpg" for i in range(1,p["n"]+1)]
    if len(urls)==1:
        cid=call("POST",f"/{ig}/media",image_url=urls[0],caption=p["legenda"])["id"]
    else:
        kids=[]
        for u in urls:
            k=call("POST",f"/{ig}/media",image_url=u,is_carousel_item="true")["id"]; wait(k); kids.append(k)
        cid=call("POST",f"/{ig}/media",media_type="CAROUSEL",children=",".join(kids),caption=p["legenda"])["id"]
    wait(cid)
    mid=call("POST",f"/{ig}/media_publish",creation_id=cid)["id"]
    link=call("GET","/"+mid,fields="permalink").get("permalink")
    log[pid]={"media_id":mid,"link":link,"quando":time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    json.dump(log,open(logf,"w"),indent=1); print("PUBLICADO:",link)
if __name__=="__main__": main()
