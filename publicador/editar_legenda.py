"""Corrige a legenda de um post já publicado no Facebook e no YouTube (o Instagram não permite editar legenda pela API).

Uso (no GitHub Actions, workflow editar-legenda.yml): python3 publicador/editar_legenda.py edicoes/ARQUIVO.json
Arquivo: {"facebook": "<id do vídeo ou post>", "youtube": "<id do vídeo>", "legenda": "..."}
Grava o resultado em "resultado" no próprio arquivo.
"""
import json, os, sys, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from publicar import API, chamar, ErroMeta, YouTube

arq = sys.argv[1]
ed = json.load(open(arq, encoding="utf-8"))
res, falhou = {}, False

if ed.get("facebook"):
    tok = os.environ["META_TOKEN"]
    fid = ed["facebook"]
    for campo in ("description", "message"):  # vídeo/reel usa description; post usa message
        try:
            chamar("POST", f"{API}/{fid}", dados={campo: ed["legenda"], "access_token": tok})
            res["facebook"] = f"ok ({campo})"
            break
        except ErroMeta as e:
            res["facebook"] = f"erro: {str(e)[:300]}"
    falhou |= not res["facebook"].startswith("ok")

if ed.get("youtube"):
    try:
        yt = YouTube(os.environ["YT_CLIENT_ID"], os.environ["YT_CLIENT_SECRET"], os.environ["YT_REFRESH_TOKEN"])
        h = {"Authorization": f"Bearer {yt.token}"}
        v = chamar("GET", "https://www.googleapis.com/youtube/v3/videos?part=snippet&id=" + ed["youtube"], cabecalhos=h)
        sn = v["items"][0]["snippet"]
        sn["description"] = ed["legenda"][:4900]
        corpo = {"id": ed["youtube"], "snippet": {k: sn[k] for k in ("title", "description", "categoryId", "tags", "defaultLanguage") if k in sn}}
        chamar("PUT", "https://www.googleapis.com/youtube/v3/videos?part=snippet", corpo=json.dumps(corpo).encode(),
               cabecalhos={**h, "Content-Type": "application/json; charset=UTF-8"})
        res["youtube"] = "ok"
    except Exception as e:
        res["youtube"] = f"erro: {str(e)[:300]}"
        falhou = True

print(json.dumps(res, ensure_ascii=False))
ed["resultado"] = res
json.dump(ed, open(arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
sys.exit(1 if falhou else 0)
