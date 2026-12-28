# ERB Rafael Link + Jarvis (versão completa)

Tudo da versão base, mais um Jarvis local com Ollama, sem API paga e sem Gemini.

## 1. Ollama
1. Instale pelo site ollama.com.
2. Baixe o modelo: `ollama pull llama3.2`
3. Deixe o Ollama aberto (ou rode `ollama serve`).

Depois de baixados programa e modelo, o Jarvis responde sem internet. A Alexa continua precisando dela.

Para levar o modelo no HD, defina a variável `OLLAMA_MODELS` (ex.: `E:\ollama-models`) antes de abrir o Ollama. Em cada PC novo, o Ollama ainda precisa ser instalado.

## 2. Executar
```bat
cd jarvis
py principal.py
```
Comandos diretos (`desligar`, `reiniciar`, `bloquear`, `aumentar volume`, `pausar mídia`...) não usam o LLM. O Jarvis nunca executa ações a partir de respostas do modelo.

Rota local (PowerShell):
```powershell
irm http://127.0.0.1:5005/jarvis -Method Post -ContentType "application/json" -Body '{"texto":"o que e Python?"}'
```

## 3. Configuração
O `config.json` é criado ao lado do programa a partir de `config.example.json`: modelo, porta, URL do Ollama, URL e PIN do servidor. Reinicie após editar.

Telegram é opcional: `"telegram_ativo": true`, com token do BotFather e o seu `telegram_chat_id`.

## 4. Gerar o .exe
Rode `jarvis\build.bat`. Saída: `jarvis\dist\ERBRafaelLinkJarvis.exe`. Copie o `.exe` (e o `config.json`, se quiser) para o HD.

## 5. Servidor e Alexa
Siga os passos abaixo. 

### 1. Servidor local
```bat
cd server
npm install
copy .env.example .env
npm start
```
Preencha o `PIN` no `.env` antes de iniciar.

### 2. Publicar no Render (grátis)
1. Suba a pasta para o GitHub.
2. No Render: **New > Web Service**, escolha o repositório.
3. Root Directory: `server`. Build: `npm install`. Start: `npm start`.
4. Em **Environment**: `PIN`, `ALEXA_SKILL_ID`, `VERIFICAR_ASSINATURA=true`.

O plano grátis hiberna sem uso; com o app aberto, as consultas o mantêm acordado. Com o PC desligado, a primeira chamada da Alexa pode falhar. A fila fica em memória e zera se o servidor reiniciar. Comandos expiram em 60 s.

### 3. Skill na Alexa
1. Em developer.amazon.com/alexa/console/ask, crie uma skill **Custom**, idioma **Português (BR)**, "Provision your own".
2. **Interaction Model > JSON Editor**: cole `alexa/interaction-model-pt-BR.json`, salve e faça o **Build**.
3. **Endpoint > HTTPS**: `https://<seu-dominio>/alexa`. Certificado: *subdomain of a domain that has a wildcard certificate* (caso do `onrender.com`).
4. Copie o Skill ID para `ALEXA_SKILL_ID`. Teste na aba **Test** (Development), com a mesma conta Amazon do seu Echo.

Exemplo: "Alexa, abrir rafael link" e depois "bloquear tela com o pin ..." (seu PIN).


## Segurança
Ver os avisos da versão base: PIN em texto puro no `config.json`; não publique esse arquivo.

## Voz e Alexa
- Instale as dependências: `py -m pip install -r requirements.txt` (dentro de `jarvis`).
- No app, clique em **Falar**. Na primeira vez o modelo de voz em português é baixado.
- Alexa: cole o novo `alexa/interaction-model-pt-BR.json`, faça o Build e publique o servidor desta pasta.
  Diga "Alexa, abrir rafael link", depois "pergunta o que é Python" e, quando pedido, "meu PIN é ...".
  Se o Jarvis demorar, diga "qual é a resposta".

## Vários computadores e várias Alexas
Cada computador tem um nome (ex.: quarto, cozinha) e cada Alexa fica ligada a um deles.
1. No app de cada PC, escreva o nome e clique em Salvar e Conectar. Use a mesma senha nos dois.
2. Clique em Ligar uma Alexa a este PC. Aparece um código de 6 números, válido por 10 minutos.
3. Na Alexa daquele cômodo: "Alexa, abrir rafael link", depois "conectar novo PC" e o código.
4. A senha é pedida só na primeira vez de cada Alexa.

No plano grátis do Render o disco é apagado quando o servidor reinicia. Se a Alexa pedir de novo
"conectar novo PC", refaça o passo 2 e 3. A senha também volta a ser pedida uma vez.
Atualizou a skill? Cole o novo interaction-model-pt-BR.json no JSON Editor e clique em Build.

## Onde ficam suas configurações
- O config.json fica em `%APPDATA%\ERBRafaelLink`. Cole isso na barra do Explorador para abrir.
- A senha e o token do Telegram ficam no Cofre de Credenciais do Windows, não no arquivo.
- Para levar o app no HD: crie um arquivo vazio `modo-portatil.txt` ao lado do `.exe`. Aí o config.json
  fica ao lado dele e a senha volta a ficar no arquivo, porque o cofre não viaja entre PCs.
- Desligar e reiniciar sempre pedem confirmação na tela, e cancelam sozinhos em 20 segundos.

## Conversas do Jarvis
A barra lateral guarda as conversas neste computador (`conversas.json`, na mesma pasta do config). A conexão e a Alexa ficam em **Conexão e Alexa**.

## Personalidade e Jarvis Code
- **Personalidade**: escolha calmo, divertido ou direto e escreva como gosta de ser tratado.
- **Jarvis Code** (chave na lateral): antes, rode `ollama pull qwen2.5-coder:7b` (download de cerca de 5 GB; o ideal é ter 8 GB de RAM ou mais).
  Confira o código antes de usar. O modelo pode errar.
