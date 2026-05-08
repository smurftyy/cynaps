const { Client, LocalAuth } = require('whatsapp-web.js');
const qrcode = require('qrcode-terminal');
const axios = require('axios');
const fs = require('fs');
require('dotenv').config();

const PIPELINE_URL = process.env.PIPELINE_URL || 'http://localhost:8000/ingest';
const ALLOWED_TYPES = new Set(['chat', 'image', 'document', 'ptt', 'video']);

const isLinux = process.platform === 'linux';

const client = new Client({
  authStrategy: new LocalAuth(),
  puppeteer: {
    args: isLinux ? ['--no-sandbox', '--disable-setuid-sandbox'] : []
  }
});

client.on('qr', (qr) => {
  qrcode.generate(qr, { small: true });
});

async function syncBacklog() {
  try {
    const chats = await client.getChats();
    const meChat = chats.find(c => c.isMe);
    if (!meChat) return console.log('Me chat not found for backlog sync');

    const tsFile = './last_sync.json';
    let lastTs = 0;
    if (fs.existsSync(tsFile)) {
      lastTs = JSON.parse(fs.readFileSync(tsFile)).timestamp;
    }

    const messages = await meChat.fetchMessages({ limit: 100 });
    const missed = messages.filter(m => m.timestamp > lastTs && m.fromMe);

    console.log(`Backlog: ${missed.length} missed messages to process`);

    for (const msg of missed) {
      if (!ALLOWED_TYPES.has(msg.type)) continue;
      let media = null;
      if (msg.hasMedia) {
        const raw = await msg.downloadMedia();
        media = raw ? { mimetype: raw.mimetype, data: raw.data, filename: raw.filename } : null;
      }
      await axios.post(PIPELINE_URL, {
        body: msg.body,
        timestamp: msg.timestamp,
        hasMedia: msg.hasMedia,
        type: msg.type,
        media
      });
    }

    const latest = messages[messages.length - 1]?.timestamp || lastTs;
    fs.writeFileSync(tsFile, JSON.stringify({ timestamp: latest }));
    console.log('Backlog sync complete');
  } catch (e) {
    console.error('Backlog sync error:', e.message);
  }
}

client.on('ready', async () => {
  console.log('WA Brain listener is ready');
  await syncBacklog();
});

// message_create fires for messages you send, including to yourself.
// fromMe + to === from identifies the self-chat (Me chat) reliably.
client.on('message_create', async (msg) => {
  console.log('MSG DEBUG:', {
    fromMe: msg.fromMe,
    from: msg.from,
    to: msg.to,
    type: msg.type,
    body: msg.body?.slice(0, 50)
  });

  if (!msg.fromMe || !msg.to.endsWith('@lid')) return;
  if (!ALLOWED_TYPES.has(msg.type)) return;

  try {

    let media = null;
    if (msg.hasMedia) {
      try {
        const raw = await msg.downloadMedia();
        media = raw ? { mimetype: raw.mimetype, data: raw.data, filename: raw.filename ?? null } : null;
      } catch (mediaErr) {
        console.warn('Media download failed, proceeding without media:', mediaErr.message);
      }
    }

    const payload = {
      body: msg.body,
      timestamp: msg.timestamp,
      hasMedia: msg.hasMedia,
      type: msg.type,
      media,
    };

    const response = await axios.post(PIPELINE_URL, payload);
    const { course, confidence } = response.data || {};
    console.log('Pipeline response:', { course, confidence });
  } catch (error) {
    console.error('Failed to forward message:', error.message);
  }
});

client.initialize();
