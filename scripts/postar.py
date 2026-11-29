"""Posta no YouTube cada pasta videos/<nome>/ (video.mp4 + meta.json) que ainda não tem postados/<nome>.json."""
import json, os, glob, datetime, sys
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

creds = Credentials(
    None,
    refresh_token=os.environ["YT_REFRESH_TOKEN"],
    client_id=os.environ["YT_CLIENT_ID"],
    client_secret=os.environ["YT_CLIENT_SECRET"],
    token_uri="https://oauth2.googleapis.com/token",
    scopes=["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.force-ssl"],
)
yt = build("youtube", "v3", credentials=creds)
os.makedirs("postados", exist_ok=True)

pendentes = []
for pasta in sorted(glob.glob("videos/*/")):
    nome = os.path.basename(os.path.dirname(pasta))
    if os.path.exists(f"postados/{nome}.json"):
        continue
    if not (os.path.exists(pasta + "video.mp4") and os.path.exists(pasta + "meta.json")):
        print(f"[pulando] {nome}: faltam video.mp4 ou meta.json"); continue
    pendentes.append((nome, pasta))

if not pendentes:
    print("Nenhum vídeo novo para postar."); sys.exit(0)

for nome, pasta in pendentes:
    meta = json.load(open(pasta + "meta.json", encoding="utf-8"))
    titulo = meta["titulo"]
    desc = meta.get("descricao", "")
    if "#shorts" not in (titulo + desc).lower():
        desc += "\n#shorts"
    body = {
        "snippet": {
            "title": titulo[:100], "description": desc, "tags": meta.get("tags", []),
            "categoryId": str(meta.get("categoria", 24)),
            "defaultLanguage": "pt-BR", "defaultAudioLanguage": "pt-BR",
        },
        "status": {
            "privacyStatus": meta.get("visibilidade", "public"),
            "selfDeclaredMadeForKids": False,
            "containsSyntheticMedia": meta.get("conteudo_sintetico", True),
        },
    }
    if meta.get("agendar_para"):
        body["status"]["privacyStatus"] = "private"
        body["status"]["publishAt"] = meta["agendar_para"]
    print(f"Enviando {nome}...")
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(pasta + "video.mp4", chunksize=8 * 1024 * 1024, resumable=True))
    resp = None
    while resp is None:
        st, resp = req.next_chunk()
        if st: print(f"  {int(st.progress() * 100)}%")
    vid = resp["id"]
    # legenda (CC) opcional: videos/<nome>/legenda.srt
    if os.path.exists(pasta + "legenda.srt"):
        try:
            yt.captions().insert(part="snippet",
                body={"snippet": {"videoId": vid, "language": "pt-BR", "name": "Português", "isDraft": False}},
                media_body=MediaFileUpload(pasta + "legenda.srt", mimetype="application/octet-stream")).execute()
            print("  legenda enviada")
        except Exception as e:
            print("  legenda não enviada:", e)
    url = f"https://youtube.com/shorts/{vid}"
    print("  Postado:", url)
    json.dump({"nome": nome, "titulo": titulo, "id": vid, "url": url,
               "quando": datetime.datetime.utcnow().isoformat() + "Z"},
              open(f"postados/{nome}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
