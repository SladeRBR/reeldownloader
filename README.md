# ReelDownloader

Projeto inicial de site Flask para tentar baixar Reels públicos do Instagram.

## Publicar no Render

1. Crie uma conta no GitHub e no Render.
2. No GitHub, crie um repositório público chamado `reeldownloader`.
3. Extraia este ZIP e envie todos os arquivos e a pasta `templates` para o repositório.
4. No Render, escolha **New +** > **Blueprint** (ou **Web Service**) e conecte o repositório.
5. Se usar Blueprint, o Render lê `render.yaml`. Se criar Web Service manualmente:
   - Runtime: Python
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn app:app --bind 0.0.0.0:$PORT --timeout 120`
6. Aguarde o deploy e abra o endereço `onrender.com` fornecido.

## Limitações importantes

- O serviço tenta obter a melhor combinação de vídeo e áudio que o yt-dlp consegue acessar.
- O Instagram muda seus mecanismos com frequência e pode bloquear requisições automatizadas, exigir login ou não disponibilizar o arquivo. Portanto, não há garantia de que todo Reel funcione.
- Não contorna contas privadas, autenticação, paywalls ou outras proteções.
- O plano gratuito do Render pode suspender o serviço quando inativo e tem limites de uso. Para um site público com tráfego real, será necessário avaliar custos, limites e armazenamento.
- Este projeto é um ponto de partida. Antes de abrir ao público, adicione limites de requisições, proteção contra abuso, monitoramento e uma política de privacidade.
- Use apenas para conteúdos próprios ou cujo download você tenha autorização para fazer.
