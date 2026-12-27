// Servidor do ERB Rafael Link: recebe a Alexa e guarda comandos para o PC buscar.
require('dotenv').config();
const express = require('express');
const crypto = require('crypto');
const { SkillRequestSignatureVerifier, TimestampVerifier } = require('ask-sdk-express-adapter');

const { PORT = 3000, PIN, ALEXA_SKILL_ID } = process.env;
const VERIFICAR = process.env.VERIFICAR_ASSINATURA !== 'false';
if (!/^[1-9]\d{3}$/.test(PIN || '')) {
  console.error('Defina PIN com 4 dígitos (sem zero inicial) no .env');
  process.exit(1);
}

const COMANDOS = ['desligar computador', 'reiniciar computador', 'bloquear tela',
  'pausar musica', 'aumentar volume', 'diminuir volume', 'mutar'];
const VALIDADE_MS = 60_000; // comando velho não é executado quando o PC voltar
let fila = [];

// Bloqueio contra tentativa e erro: 5 falhas = 5 minutos, por origem
const falhas = new Map();
function conferirPin(pin, origem) {
  const f = falhas.get(origem) || { n: 0, ate: 0 };
  if (Date.now() < f.ate) return false;
  const a = Buffer.from(String(pin || ''));
  const b = Buffer.from(PIN);
  if (a.length === b.length && crypto.timingSafeEqual(a, b)) {
    falhas.delete(origem);
    return true;
  }
  f.n += 1;
  if (f.n >= 5) { f.n = 0; f.ate = Date.now() + 5 * 60_000; }
  falhas.set(origem, f);
  return false;
}

const falar = (texto, encerrar = true, sessionAttributes = {}) => ({
  version: '1.0',
  sessionAttributes,
  response: {
    outputSpeech: { type: 'PlainText', text: texto },
    ...(encerrar ? {} : { reprompt: { outputSpeech: { type: 'PlainText', text: 'Pode falar.' } } }),
    shouldEndSession: encerrar,
  },
});

// Valor canônico do slot (resolve sinônimos, ex.: "travar tela" -> "bloquear tela")
function lerSlot(intent, nome) {
  const slot = intent.slots?.[nome];
  const r = slot?.resolutions?.resolutionsPerAuthority?.[0];
  return r?.status?.code === 'ER_SUCCESS_MATCH' ? r.values[0].value.name : slot?.value;
}

// Perguntas ao Jarvis: o PC responde em /respostas
const respostas = new Map();
const AUTORIZADO = { autorizado: true };

async function entregar(id) {
  if (!respostas.has(id)) return falar('Não há pergunta pendente.', false, AUTORIZADO);
  for (let i = 0; i < 22; i += 1) { // cerca de 5 s; a Alexa desiste perto de 8 s
    const texto = respostas.get(id);
    if (texto) {
      respostas.delete(id);
      return falar(texto, false, AUTORIZADO);
    }
    await new Promise((ok) => setTimeout(ok, 250));
  }
  return falar('Ainda estou pensando. Diga: qual é a resposta.', false, { ...AUTORIZADO, id });
}

function perguntar(pergunta) {
  const id = crypto.randomUUID();
  fila.push({ id, tipo: 'pergunta', pergunta, criado: Date.now() });
  respostas.set(id, null);
  if (respostas.size > 20) respostas.delete(respostas.keys().next().value);
  return entregar(id);
}

function tratar(corpo) {
  const req = corpo.request;
  if (req.type === 'LaunchRequest') {
    return falar('Rafael Link pronto. Diga o comando e a senha.', false);
  }
  if (req.type !== 'IntentRequest') return { version: '1.0', response: {} };

  const { intent } = req;
  const sessao = corpo.session?.attributes || {};
  switch (intent.name) {
    case 'PerguntarJarvisIntent': {
      const pergunta = lerSlot(intent, 'pergunta');
      if (!pergunta) return falar('Qual é a pergunta?', false, sessao);
      if (!sessao.autorizado) return falar('Antes, diga: minha senha é, e os números.', false, { pergunta });
      return perguntar(pergunta);
    }
    case 'RespostaIntent':
      if (!sessao.autorizado) return falar('Faça primeiro uma pergunta.', false);
      return entregar(sessao.id);
    case 'ExecutarComandoIntent':
    case 'ValidarPinIntent': {
      const comando = (lerSlot(intent, 'comando') || sessao.comando || '').toLowerCase();
      const pin = lerSlot(intent, 'pin');
      if (comando && !COMANDOS.includes(comando)) {
        return falar('Não conheço esse comando. Tente bloquear tela.', false);
      }
      if (!pin) return falar('Qual é a senha? Diga: minha senha é, e os números.', false, { comando });
      if (!conferirPin(pin, 'alexa')) return falar('Senha incorreta. Comando bloqueado.');
      if (!comando) {
        return sessao.pergunta ? perguntar(sessao.pergunta) : falar('Senha correta.', false, AUTORIZADO);
      }
      fila.push({ id: crypto.randomUUID(), comando, criado: Date.now() });
      fila = fila.slice(-10);
      return falar(`Certo. Enviando o comando ${comando} ao computador.`);
    }
    case 'AMAZON.HelpIntent':
      return falar('Diga, por exemplo: bloquear tela com a senha, e os quatro números.', false);
    case 'AMAZON.StopIntent':
    case 'AMAZON.CancelIntent':
      return falar('Tudo bem. Até logo.');
    default:
      return falar('Não entendi. Diga o comando e a senha.', false);
  }
}

const app = express();
app.set('trust proxy', 1); // necessário atrás do proxy do Render

app.use(express.static(require('path').join(__dirname, 'public'))); // site de download

// Corpo bruto: a assinatura da Amazon é calculada sobre o texto original
app.post('/alexa', express.text({ type: '*/*', limit: '100kb' }), async (req, res) => {
  try {
    if (VERIFICAR) {
      await new SkillRequestSignatureVerifier().verify(req.body, req.headers);
      await new TimestampVerifier().verify(req.body);
    }
    const corpo = JSON.parse(req.body);
    const skillId = corpo.context?.System?.application?.applicationId;
    if (ALEXA_SKILL_ID && skillId !== ALEXA_SKILL_ID) return res.sendStatus(403);
    res.json(await tratar(corpo));
  } catch (erro) {
    console.warn('Requisição Alexa recusada:', erro.message);
    res.sendStatus(400);
  }
});

// O cliente Windows busca os comandos; ao entregar, a fila é limpa
app.get('/comandos/pendentes', (req, res) => {
  if (!conferirPin(req.get('X-Pin'), req.ip)) return res.status(401).json({ erro: 'não autorizado' });
  const comandos = fila.filter((c) => Date.now() - c.criado < VALIDADE_MS);
  fila = [];
  res.json({ comandos });
});

app.post('/respostas', express.json({ limit: '20kb' }), (req, res) => {
  if (!conferirPin(req.get('X-Pin'), req.ip)) return res.status(401).json({ erro: 'não autorizado' });
  const { id, texto } = req.body || {};
  if (respostas.has(id)) respostas.set(id, String(texto).slice(0, 600));
  res.json({ ok: true });
});

app.listen(PORT, () => console.log(`Servidor na porta ${PORT}`));
