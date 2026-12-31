// เพิ่มหรือแทนที่จดหมายหนึ่งซองใน index.html โดยเข้ารหัสด้วยชื่อเล่น
// ใช้: node add-letter.js letter.json [index.html]
// letter.json: {"name":"ชื่อหน้าซอง","nicks":["ชื่อเล่น"],"msg":"ข้อความ","from":"จาก ..."}
// อย่า commit letter.json เพราะเป็นข้อความที่ยังไม่เข้ารหัส
const fs = require('fs'), c = require('crypto');
const [src, page = __dirname + '/index.html'] = process.argv.slice(2);
const { name, nicks, msg, from } = JSON.parse(fs.readFileSync(src, 'utf8'));
if (!name || !nicks?.length || !msg || !from) throw Error('ต้องมี name, nicks, msg, from');
const clean = s => s.normalize('NFC').toLowerCase().replace(/[\s\u200b-\u200d]/g, '');
const salt = c.randomBytes(16);
const boxes = nicks.map(n => {
  if (!clean(n)) throw Error('ชื่อเล่นว่าง');
  const iv = c.randomBytes(12);
  const a = c.createCipheriv('aes-256-gcm', c.pbkdf2Sync(clean(n), salt, 600000, 32, 'sha256'), iv);
  const data = Buffer.concat([a.update(JSON.stringify({ msg, from })), a.final(), a.getAuthTag()]);
  return { iv: iv.toString('base64'), data: data.toString('base64') };
});
const html = fs.readFileSync(page, 'utf8'), re = /const LETTERS = \[\n([\s\S]*?)\];/;
const old = html.match(re)[1].split('\n').filter(Boolean).map(l => JSON.parse(l.replace(/,$/, '')));
const item = { name, salt: salt.toString('base64'), boxes }, i = old.findIndex(l => l.name === name);
if (i < 0) old.push(item); else old[i] = item;
const lines = old.map(l => JSON.stringify(l).replace(/</g, '\\u003c') + ',\n').join('');
fs.writeFileSync(page, html.replace(re, () => `const LETTERS = [\n${lines}];`));
