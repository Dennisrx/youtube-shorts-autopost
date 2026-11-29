"""Envia o .mp4 da pasta de entrada para o YouTube usando OAuth (refresh token nos Secrets)."""
import json, os, sys, glob, datetime
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

pasta, tag = sys.argv[1], sys.argv[2]
video = glob.glob(os.path.join(pasta, "*.mp4"))[0]
meta = json.load(open(os.path.join(pasta, "meta.json"), encoding="utf-8"))

creds = Credentials(
    None,
    refresh_token=os.environ["YT_REFRESH_TOKEN"],
    client_id=os.environ["YT_CLIENT_ID"],
    client_secret=os.environ["YT_CLIENT_SECRET"],
    token_uri="https://oauth2.googleapis.com/token",
    scopes=["https://www.googleapis.com/auth/youtube.upload"],
)
yt = build("youtube", "v3", credentials=creds)

titulo = meta["titulo"]
if "#shorts" not in titulo.lower() and "#shorts" not in meta.get("descricao", "").lower():
    meta["descricao"] = meta.get("descricao", "") + "\n#shorts"

body = {
    "snippet": {
        "title": titulo[:100],
        "description": meta.get("descricao", ""),
        "tags": meta.get("tags", []),
        "categoryId": str(meta.get("categoria", 24)),  # 24 = Entretenimento
        "defaultLanguage": "pt-BR",
        "defaultAudioLanguage": "pt-BR",
    },
    "status": {
        "privacyStatus": meta.get("visibilidade", "public"),  # public | unlisted | private
        "selfDeclaredMadeForKids": False,
        "containsSyntheticMedia": meta.get("conteudo_sintetico", True),
    },
}
if meta.get("agendar_para"):  # ex.: "2026-12-01T18:00:00-03:00" (exige visibilidade private)
    body["status"]["privacyStatus"] = "private"
    body["status"]["publishAt"] = meta["agendar_para"]

req = yt.videos().insert(part="snippet,status", body=body,
                         media_body=MediaFileUpload(video, chunksize=8 * 1024 * 1024, resumable=True))
resp = None
while resp is None:
    status, resp = req.next_chunk()
    if status:
        print(f"Enviando... {int(status.progress() * 100)}%")
vid = resp["id"]
url = f"https://youtube.com/shorts/{vid}"
print("Postado:", url)

os.makedirs("postados", exist_ok=True)
with open(os.path.join("postados", f"{tag}.json"), "w", encoding="utf-8") as f:
    json.dump({"tag": tag, "titulo": titulo, "id": vid, "url": url,
               "quando": datetime.datetime.utcnow().isoformat() + "Z"}, f, ensure_ascii=False, indent=2)
