// Node stand-in for the OPFS VFS: same functions, backed by files under $OPFS_DIR/relate/<name>/.
import fs from 'node:fs';
import path from 'node:path';
export const OPFS_SLOT_COUNT = 64;
const handles = [];
const stash = (h) => { handles.push(h); return handles.length - 1; };
const take = (id) => { const h = handles[id]; if (!h) throw new Error(`OPFS handle ${id} is closed`); return h; };
function open(file) {
  if (!fs.existsSync(file)) fs.writeFileSync(file, '');
  return { fd: fs.openSync(file, 'r+') };
}
export async function prepareOpfs(name) {
  const dir = path.join(process.env.OPFS_DIR, 'relate', name);
  fs.mkdirSync(dir, { recursive: true });
  const catalog = open(path.join(dir, 'catalog'));
  const slots = [];
  for (let i = 0; i < OPFS_SLOT_COUNT; i++) slots.push(open(path.join(dir, `slot-${String(i).padStart(2, '0')}`)));
  return { catalog: stash(catalog), slots: slots.map(stash) };
}
export function slotSize(id) { return fs.fstatSync(take(id).fd).size; }
export function slotTruncate(id, len) { fs.ftruncateSync(take(id).fd, len); }
export function slotFlush(id) { fs.fsyncSync(take(id).fd); }
export function slotClose(id) { const h = handles[id]; handles[id] = undefined; if (h) fs.closeSync(h.fd); }
export function slotRead(id, memory, ptr, len, at) { return fs.readSync(take(id).fd, new Uint8Array(memory.buffer, ptr, len), 0, len, at); }
export function slotWrite(id, memory, ptr, len, at) { return fs.writeSync(take(id).fd, new Uint8Array(memory.buffer, ptr, len), 0, len, at); }
