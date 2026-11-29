# Postagem automática no YouTube Shorts (GitHub Actions)

## Como funciona
Cada vídeo fica numa pasta `videos/<nome>/` com:
- `video.mp4` (até 100 MB)
- `meta.json` (título, descrição, tags, visibilidade)
- `legenda.srt` (opcional, legenda CC em português)

Quando uma pasta nova entra no repositório, o GitHub Actions posta o vídeo no seu canal pela API oficial do YouTube
e registra o link em `postados/<nome>.json`. Vídeos já postados não são enviados de novo.

## Configuração (uma vez só, ~5 min)
### 1. Google Cloud — criar a chave
1. https://console.cloud.google.com → aceite os termos (não precisa ativar o teste grátis nem cartão).
2. Crie um projeto chamado `youtube-shorts-autopost`.
3. Menu → APIs e serviços → Biblioteca → **YouTube Data API v3** → Ativar.
4. Menu → Google Auth Platform (Tela de consentimento OAuth) → Começar:
   nome do app `Shorts Autopost`, seu e-mail, público **Externo**, aceite e Criar.
   Em **Público-alvo**, clique em **Publicar app** (assim a chave não expira em 7 dias).
5. Clientes → Criar cliente → tipo **Aplicativo da Web**, nome `github`.
   Em **URIs de redirecionamento autorizados** adicione: `https://developers.google.com/oauthplayground`
   → Criar. Copie o **ID do cliente** e a **Chave secreta do cliente**.

### 2. Gerar o refresh token (no navegador)
1. Abra https://developers.google.com/oauthplayground
2. Engrenagem (canto superior direito) → marque **Use your own OAuth credentials** → cole o ID do cliente e a chave secreta.
3. Em "Input your own scopes" cole:
   `https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.force-ssl`
   → **Authorize APIs** → escolha a conta do canal → (aviso "app não verificado": Avançado → Acessar) → Permitir.
4. **Exchange authorization code for tokens** → copie o **Refresh token**.

### 3. GitHub — guardar as chaves
Repositório → Settings → Secrets and variables → Actions:
- aba **Secrets** → New repository secret: `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`
- aba **Variables** → New repository variable: `YT_API_ATIVA` = `true`

### 4. Postar o que já está no repositório
Aba **Actions** → "Postar no YouTube Shorts" → **Run workflow**.

## Limites
- GitHub Actions: ilimitado (repositório público).
- API do YouTube: cota diária por projeto (a documentação atual cita 100 envios/dia).
- Projetos não verificados podem ter vídeos travados como privados; se acontecer, é preciso pedir a auditoria do YouTube
  (formulário "YouTube API Services – Audit and Quota Extension").
- Agendar: em `meta.json`, `"agendar_para": "2026-12-01T18:00:00-03:00"`.
