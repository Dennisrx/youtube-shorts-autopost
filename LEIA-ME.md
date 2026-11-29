# Postagem automática no YouTube Shorts via GitHub Actions

## Como funciona
Você cria um **Release** no GitHub e anexa o vídeo `.mp4` + o `meta.json` (título, descrição, tags).
O GitHub Actions baixa os dois arquivos e envia para o seu canal pela API oficial do YouTube.
O link do Short fica registrado em `postados/<tag>.json`.

Usar Releases evita o limite de 100 MB por arquivo do git (anexos de release aceitam até 2 GB).

## Configuração (uma vez só)
1. **Google Cloud** (console.cloud.google.com): crie um projeto → "APIs e serviços" → ative **YouTube Data API v3**.
2. "Tela de consentimento OAuth": tipo Externo, adicione seu e-mail como **usuário de teste**.
   Depois clique em **Publicar app** (senão o token expira em 7 dias).
3. "Credenciais" → Criar credencial → **ID do cliente OAuth** → tipo **App para computador** → baixe o JSON e renomeie para `client_secret.json`.
4. No seu PC: `pip install google-auth-oauthlib` e rode `python scripts/gerar_token.py` na pasta onde está o `client_secret.json`. Autorize com a conta do canal.
5. No GitHub: crie um repositório (pode ser privado) e envie estes arquivos. O arquivo `COLOCAR_EM_.github-workflows_postar-youtube.yml` precisa ficar em `.github/workflows/postar-youtube.yml` (no site: Add file → Create new file, digite esse caminho como nome e cole o conteúdo). Depois, e em **Settings → Secrets and variables → Actions** crie:
   `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN` (valores impressos no passo 4).

## Postar um vídeo
GitHub → **Releases → Draft a new release** → tag (ex.: `o-andar-de-cima`) → anexe o `.mp4` e o `meta.json` → **Publish release**.
Acompanhe na aba **Actions**.

## Limites reais
- GitHub Actions: ilimitado em repositório público; 2.000 min/mês grátis em privado (cada postagem gasta ~1–2 min).
- API do YouTube: cota diária por projeto. A documentação atual cita 100 envios por dia (as versões antigas falavam em ~6 por dia).
- Projetos não verificados podem ter os vídeos travados como **privados**. Para publicar como público pela API pode ser preciso passar pela auditoria do YouTube (formulário "Audit and Quota Extension"). Teste com o primeiro vídeo.
- Agendar: em `meta.json` use `"agendar_para": "2026-12-01T18:00:00-03:00"`.
