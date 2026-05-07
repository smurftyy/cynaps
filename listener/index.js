const { Client, LocalAuth } = require('whatsapp-web.js');
const qrcode = require('qrcode-terminal');
const axios = require('axios');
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

client.on('ready', () => {
  console.log('WA Brain listener is ready');
});

// message_create fires for messages you send, including to yourself.
// fromMe + to === from identifies the self-chat (Me chat) reliably.
client.on('message_create', async (msg) => {
  try {
    if (!msg.fromMe || msg.to !== msg.from) return;
    if (!ALLOWED_TYPES.has(msg.type)) return;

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
