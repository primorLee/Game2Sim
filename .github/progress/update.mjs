// node .github/progress/update.mjs FOLDER    renews the saved copy in the progress board, https://game2sim.com/progress/. FOLDER is progress/ of the branch gh-pages.
// The page asks GitHub by itself when somebody opens it. The copy is what it shows before that, and where GitHub cannot be reached. The pictures and the faces come from here too, because many people cannot reach the hosts where the authors put them.
// A new picture comes in only after one of us has answered its author, so that a stranger cannot put any picture on the page.
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path'; import { execFileSync } from 'node:child_process'; import { fileURLToPath } from 'node:url'
const at = f => path.join(process.argv[2], f), here = path.dirname(fileURLToPath(import.meta.url)), temp = path.join(process.env.RUNNER_TEMP || os.tmpdir(), 'picture'), start = new Date().toISOString()
const board = new Function(fs.readFileSync(at('board.js'), 'utf8') + ';return board')(), page = fs.readFileSync(at('index.html'), 'utf8')
const json = v => JSON.stringify(v).replace(/</g, '\\u003c'), data = id => JSON.parse(page.match(new RegExp(`<script type="application/json" id="${id}">(.*?)</script>`, 's'))[1]), facts = data('facts'), pics = data('pics'), before = data('saved')
// The automatic check has a round after almost everything that happens. Then a copy that is younger than half an hour stays, because GitHub builds the site only about ten times an hour.
if (process.env.GITHUB_EVENT_NAME === 'workflow_run' && Date.now() - Date.parse(before.at) < 18e5) { console.log('the copy is younger than half an hour'); process.exit() }

const get = async (url, headers) => {
  for (let n = 1; ; n++) try {
    const r = await fetch(url, { headers, signal: AbortSignal.timeout(6e4) }); if (r.ok) return r
    throw Object.assign(new Error(`${r.status} from ${url}`), { final: r.status < 500 })
  } catch (e) { if (n === 3 || e.final) throw e; await new Promise(f => setTimeout(f, 5e3 * n)) }
}
const all = async what => {
  const list = []
  for (let n = 1; ; n++) { const got = await (await get(`https://api.github.com/repos/primorLee/Game2Sim/${what}sort=created&direction=asc&per_page=100&page=${n}`, { authorization: `Bearer ${process.env.GITHUB_TOKEN}`, accept: 'application/vnd.github+json' })).json(); list.push(...got); if (got.length < 100) return list }
}
// One picture, in the sizes that the page needs: files has a width for each copy. If it cannot be had, the page keeps the one before, and the next run tries again.
// Behind an address with a commit in it, or of an upload, there is always the same picture. Behind any other address, and that of a face, there can be a new one, so those are asked every time.
const fixed = url => /\/[\da-f]{40}\/|\/user-attachments\/|^https:\/\/user-images\./.test(url)
const bring = async (url, files) => {
  const list = Object.entries(files).map(([file, width]) => ({ file, width, made: `${temp}-${width}.webp` }))
  if (!fixed(url) || !list.every(c => fs.existsSync(at(c.file)))) try {
    const parts = []; let size = 0
    for await (const p of (await get(url)).body) { if ((size += p.length) > 3e7) throw new Error('more than 30 MB'); parts.push(p) }
    fs.writeFileSync(temp, Buffer.concat(parts)); execFileSync('python3', [path.join(here, 'small.py'), temp, ...list.flatMap(c => [c.made, String(c.width)])], { stdio: 'pipe', timeout: 6e4 })
    for (const { file, made } of list) if (!fs.existsSync(at(file)) || !fs.readFileSync(at(file)).equals(fs.readFileSync(made))) { fs.mkdirSync(path.dirname(at(file)), { recursive: true }); fs.copyFileSync(made, at(file)); console.log('new:', file, 'from', url) }
  } catch (e) { console.log('::warning::No picture from', url, String(e.stderr || e.message).trim().split('\n').pop()); return false }
  return true
}

// The games, as catalog.csv has them. A new one shows the first letter of its name until somebody gives it an icon.
const [head, ...rows] = fs.readFileSync(path.join(here, '../../catalog.csv'), 'utf8').trim().split(/\r?\n/).map(l => [...l.matchAll(/(?:^|,)("(?:[^"]|"")*"|[^,]*)/g)].map(m => m[1].replace(/^"|"$/g, '').replace(/""/g, '"').trim())), [id, name, status] = ['id', 'game', 'status'].map(k => head.indexOf(k))
facts.games = rows.map(r => facts.games.find(g => g.icon === r[id]) || { name: r[name], icon: r[id] }); facts.taken = rows.filter(r => r[status] !== 'open').map(r => r[id])

const saved = board.save(start, await all('issues?state=all&'), await all('issues/comments?'), before.items), { groups, people } = board.parts(saved, facts, pics)
const hash = s => { let h = 7; for (const c of s) h = (h * 31 + c.charCodeAt(0)) >>> 0; return h.toString(36) }
const again = groups.flat().filter(t => t.first && t.posts.length && !t.posts[0].fresh && !fixed(t.posts[0].url)).map(t => ({ first: t.first, url: t.posts[0].url }))
for (const { first, url } of [...board.wanted(groups), ...again]) { const name = `${first}-${hash(url)}.webp`; if (await bring(url, { ['shots/' + name]: 960, ['small/' + name]: 440 })) { pics.shots[first] = 'shots/' + name; pics.have[first] = url } }
for (const [login, face] of new Map([...people, ...groups.flat().flatMap(t => t.people)].map(p => [p.login, p.face]))) if (/^[\w-]+$/.test(login) && /^https:\/\/avatars\.githubusercontent\.com\//.test(face || '')) { const file = `people/${login}.webp`; if (await bring(face + (face.includes('?') ? '&' : '?') + 's=112', { [file]: 112 })) pics.faces[login] = file }

if (json([{ ...saved, at: 0 }, facts, pics]) === json([{ ...before, at: 0 }, data('facts'), data('pics')])) { console.log('the lists are as before'); process.exit() }
let html = page
const put = (from, to, what) => { const a = html.indexOf(from) + from.length, b = html.indexOf(to, a); if (a < from.length || b < 0) throw new Error('the page has no ' + from); html = html.slice(0, a) + what + html.slice(b) }
for (const [k, v] of Object.entries(board.still(saved, facts, pics).html)) put(`<!--${k}-->`, `<!--/${k}-->`, v)
for (const [k, v] of Object.entries({ facts, saved, pics })) put(`<script type="application/json" id="${k}">`, '</script>', json(v))
fs.writeFileSync(at('index.html'), html)
console.log(saved.items.length, 'issues and pull requests,', saved.notes.length, 'comments,', groups.flat().length, 'tasks,', Object.keys(pics.shots).length, 'pictures')
