"""Rode UMA vez no seu computador para gerar o refresh token do YouTube.
1) pip install google-auth-oauthlib
2) coloque o arquivo client_secret.json (baixado do Google Cloud) nesta mesma pasta
3) python gerar_token.py  -> abre o navegador, você autoriza com a conta do canal
4) copie os 3 valores impressos para os Secrets do GitHub
"""
import json
from google_auth_oauthlib.flow import InstalledAppFlow

flow = InstalledAppFlow.from_client_secrets_file(
    "client_secret.json", scopes=["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.force-ssl"])
creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
cfg = json.load(open("client_secret.json"))["installed"]
print("\nAdicione estes Secrets no GitHub (Settings > Secrets and variables > Actions):\n")
print("YT_CLIENT_ID     =", cfg["client_id"])
print("YT_CLIENT_SECRET =", cfg["client_secret"])
print("YT_REFRESH_TOKEN =", creds.refresh_token)
