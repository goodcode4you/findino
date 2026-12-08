// Nimmt alle Sätze aus tools/saetze.json bei ElevenLabs auf und legt sie in www/audio ab.
// Läuft auf GitHub (Workflow «Stimmen aufnehmen»). Den Schlüssel liest es aus dem Secret ELEVENLABS_API_KEY.
// Bereits aufgenommene, unveränderte Sätze werden nicht nochmals aufgenommen, damit das Gratis-Kontingent reicht.
import fs from 'node:fs';

const KEY = process.env.ELEVENLABS_API_KEY;
if (!KEY) { console.error('Das Secret ELEVENLABS_API_KEY fehlt im Repository.'); process.exit(1); }

const API = 'https://api.elevenlabs.io/v1';
const H = { 'xi-api-key': KEY, 'Content-Type': 'application/json' };
const PH = JSON.parse(fs.readFileSync('tools/saetze.json', 'utf8'));
const dir = 'www/audio';
fs.mkdirSync(dir, { recursive: true });
const read = f => { try { return JSON.parse(fs.readFileSync(f, 'utf8')); } catch { return {}; } };
let map = read(`${dir}/clips.json`);
const old = read(`${dir}/stimme.json`);

const want = (process.env.VOICE || 'Will').trim();
const model = process.env.MODEL || 'eleven_multilingual_v2';
const force = process.env.FORCE === 'true';

const vr = await fetch(`${API}/voices`, { headers: H });
if (!vr.ok) { console.error('Stimmen konnten nicht geladen werden:', vr.status, (await vr.text()).slice(0, 300)); process.exit(1); }
const voices = (await vr.json()).voices || [];
console.log('Verfügbare Stimmen:', voices.map(v => v.name).join(', '));
const voice = voices.find(v => v.voice_id === want)
  || voices.find(v => v.name.toLowerCase().startsWith(want.toLowerCase()))
  || voices.find(v => /^(will|liam|chris|brian|eric)/i.test(v.name))
  || voices[0];
if (!voice) { console.error('Keine Stimme gefunden.'); process.exit(1); }
console.log(`Stimme: ${voice.name} (${voice.voice_id}), Modell: ${model}`);

const changed = force || old.voice_id !== voice.voice_id || old.model !== model;
if (changed) map = {};
const oldTexts = changed ? {} : (old.texte || {});
const lang = id => /^(fr_|fox_fr)/.test(id) ? 'fr' : /^(en_|fox_en)/.test(id) ? 'en' : 'de';

try {
  const s = await (await fetch(`${API}/user/subscription`, { headers: H })).json();
  if (s && s.character_limit != null) console.log(`Kontingent: ${s.character_count} von ${s.character_limit} Credits verbraucht.`);
} catch {}

let n = 0, fail = 0, chars = 0;
const texts = {};
for (const [id, text] of Object.entries(PH)) {
  if (map[id] && oldTexts[id] === text && fs.existsSync(`${dir}/${map[id]}`)) { texts[id] = text; continue; }
  const l = lang(id);
  const body = {
    text,
    model_id: l === 'de' ? model : 'eleven_flash_v2_5',
    voice_settings: { stability: 0.45, similarity_boost: 0.8, style: 0.35, use_speaker_boost: true },
  };
  if (body.model_id === 'eleven_flash_v2_5') body.language_code = l;
  const r = await fetch(`${API}/text-to-speech/${voice.voice_id}?output_format=mp3_44100_64`, { method: 'POST', headers: H, body: JSON.stringify(body) });
  if (!r.ok) {
    fail++;
    const t = await r.text();
    console.error(`Fehler bei ${id}: ${r.status} ${t.slice(0, 300)}`);
    if (r.status === 401 || /quota|credit|unusual|limit/i.test(t)) break;
    continue;
  }
  fs.writeFileSync(`${dir}/${id}.mp3`, Buffer.from(await r.arrayBuffer()));
  map[id] = `${id}.mp3`; texts[id] = text; n++; chars += text.length;
  console.log(`✓ ${text}`);
}
fs.writeFileSync(`${dir}/clips.json`, JSON.stringify(map, null, 1));
fs.writeFileSync(`${dir}/stimme.json`, JSON.stringify({ voice_id: voice.voice_id, voice: voice.name, model, erstellt: new Date().toISOString(), texte: texts }, null, 1));
console.log(`${n} Sätze neu aufgenommen (${chars} Zeichen), ${fail} Fehler, ${Object.keys(map).length} von ${Object.keys(PH).length} vorhanden.`);
if (fail && !n) process.exit(1);
