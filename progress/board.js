// The board: from GitHub's list of issues and pull requests, and the comments on them, to the page.
// Used in the browser with the newest lists, and by .github/progress/update.mjs of the branch main, which renews the saved copy in the page. Titles and texts are written by other people, so everything shown goes through esc.
const board = (() => {
  const repo = 'https://github.com/primorLee/Game2Sim', lead = login => /^(primorLee|xdotej)$/i.test(login)
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c])
  const has = (i, name) => i.labels.some(l => l.name === name), task = p => /^\s*\[task\]/i.test(p.title) || has(p, 'accepted')
  const propose = name => `${repo}/issues/new?template=propose-task.md&title=${encodeURIComponent(`[Proposal] ${name ? name + ': ' : ''}`)}`
  const theirs = login => `${repo}/issues?q=${encodeURIComponent('author:' + login)}`

  // The words on the pills. "Needs review" is our turn. "Incomplete" and "Needs changes" are the turn of the author: parts are missing, or one of us has answered.
  // The automatic check (.github/gate.py of the branch main) knows whose turn it is, and says it with the labels "needs review" and "incomplete". It leaves drafts alone, and it has not been everywhere yet, so without its labels the last word decides on a proposal, and the label "revise" on a pull request.
  // While a proposal has a pull request, only the pull request counts. The proposal is "Open" then, until we confirm it.
  const own = /^(proposed|needs review|incomplete)$/ // labels that nobody has to put on by hand
  const turn = (i, theirs) => !i.draft && has(i, 'needs review') ? 'Needs review' : !i.draft && has(i, 'incomplete') ? 'Incomplete' : theirs ? 'Needs changes' : ''
  const asked = (i, theirs, pull) => has(i, 'accepted') ? 'Accepted' : has(i, 'claimed') ? 'Claimed' : has(i, 'deferred') ? 'Deferred' : pull ? 'Open' : turn(i, theirs) || 'Needs review'
  const pulled = (i, theirs) => i.pull_request.merged_at ? 'Merged' : has(i, 'deferred') ? 'Deferred' : /Incomplete|changes/.test(turn(i, theirs)) ? turn(i, theirs) : has(i, 'in-review') ? 'In review' : i.draft ? 'Draft' : 'Needs review'
  const steps = ['Deferred', 'Draft', 'Incomplete', 'Needs changes', 'Needs review', 'In review', 'Merged']
  const rank = t => t.ask && t.ask.says === 'Deferred' ? -1 : (t.pull ? 20 * steps.indexOf(t.pull.says) : 0) + (t.ask ? /Claimed|Accepted/.test(t.ask.says) ? 15 : 5 : 0)

  // "[Proposal] Stardew Valley: water and harvest one field" is a game and a part of it
  const split = (title, games) => {
    const t = title.replace(/^\s*\[\w+\]\s*/, '')
    for (const g of [...games].sort((a, b) => b.name.length - a.name.length)) {
      const m = t.match(new RegExp('^' + g.name.toLowerCase().match(/[a-z0-9]+/g).join('[^a-z0-9]*') + '(?![a-z0-9])[\\s.:—–-]*(.*)$', 'i'))
      if (m) return [g.name, m[1], g.icon]
    }
    const m = t.match(/^(.+?)(?::|\s[—–-])\s+(.+)$/); return m ? [m[1], m[2], ''] : ['Another game', t, '']
  }

  // The picture to show of a text: the one that its author calls "robot at work", as we ask for it, or else the first one. Of a text with only a video the saved copy has a still
  const first = s => {
    let one = '', clip = ''
    for (const m of (s || '').matchAll(/!\[([^\]]*)\]\(\s*<?(https:[^)\s>]+)|<img\b[^>]*>|(?:^|\s)(https:\/\/github\.com\/user-attachments\/assets\/[\w-]+)/g)) {
      const url = m[2] || (m[0].match(/\bsrc=["'](https:[^"']+)["']/) || [])[1]
      if (url && /at[\s_-]work/i.test(m[2] ? m[1] : m[0])) return url
      if (url) one = one || url; else if (m[3]) clip = clip || 'clip ' + m[3]
    }
    return one || clip
  }
  // when a text got its picture: a better one often comes with an edit
  const posted = (i, had) => had && (first(had.body) === first(i.body) ? had.posted : i.updated_at)
  const basic = s => ((s || '').match(/ability[^\n]{0,60}basic manipulation/i) || [''])[0]
  const note = c => ({ id: c.id, n: +c.issue_url.split('/').pop(), who: c.user.login, at: c.created_at, body: c.body || '' })
  // What the saved copy keeps of GitHub's lists, in the same shape: of a text only its picture and the words that the board looks for, and of an entry also when its text got that picture
  const save = (at, issues, comments, before) => {
    const had = new Map(before.map(i => [i.number, i])), show = u => !u ? '' : u.startsWith('clip ') ? u.slice(5) : `![](${u})`, lines = l => l.filter(Boolean).join('\n')
    return {
      at, heard: comments.map(c => c.updated_at).sort().pop() || at,
      items: issues.map(i => ({ number: i.number, title: i.title, state: i.state, draft: !!i.draft, user: { login: i.user.login, avatar_url: i.user.avatar_url }, labels: i.labels.map(l => ({ name: l.name })), created_at: i.created_at, updated_at: i.updated_at, posted: posted(i, had.get(i.number)), ...(i.pull_request ? { pull_request: { merged_at: i.pull_request.merged_at } } : {}),
        body: lines([...(i.pull_request ? new Set((i.body || '').match(/(?:#|issues\/)\d+\b/g) || []) : []), show(first(i.body)), basic(i.body)]) })),
      notes: comments.map(note).map(c => ({ ...c, body: lines([show(first(c.body)), (c.body.match(/^[\s*_>-]*points[\s*_]*:.*@.*$/im) || [''])[0]]) })),
    }
  }

  // One task for every open proposal, with its pull request. A pull request belongs to the first proposal of the same person that it names, and one marked as a task goes first, because a small fix may name the proposal too.
  // A merged one without the mark has to carry the name of the game, or a longer word of it, in its title.
  const read = (items, notes, games, built, have) => {
    const asks = items.filter(i => !i.pull_request && /^\s*\[proposal\]/i.test(i.title)), used = new Set(), tasks = [...built], time = Date.parse, plain = s => s.toLowerCase().replace(/[^a-z0-9]/g, '')
    const home = p => { for (const [, n] of (p.body || '').matchAll(/(?:#|issues\/)(\d+)\b/g)) { const a = asks.find(a => a.number === +n && a.user.login === p.user.login); if (a) return a } }
    const far = p => p.pull_request.merged_at ? 2 : p.draft ? 0 : 1, called = a => { const game = split(a.title, games)[0]; return [game, ...(game.match(/[a-z\d]{5,}/gi) || [])].map(plain) }
    const fits = (p, a) => task(p) || !p.pull_request.merged_at || called(a).some(w => plain(p.title).includes(w))
    const pulls = items.filter(i => i.pull_request && (i.pull_request.merged_at || i.state === 'open')).map(p => ({ p, a: home(p) })).sort((x, y) => task(y.p) - task(x.p) || far(y.p) - far(x.p) || y.p.number - x.p.number)
    const add = (from, ask, pull, again) => {
      const [game, part, icon] = split(from.title, games), { login, avatar_url } = from.user, both = [ask, pull].filter(Boolean), talk = notes.filter(c => both.some(i => i.number === c.n))
      const last = who => Math.max(0, ...talk.filter(c => who(c.who)).map(c => time(c.at))), ours = last(lead), answer = Math.max(last(w => w === login), ask && pull ? time(pull.created_at) : 0)
      const says = ask && asked(ask, ours > answer || (!ours && !answer && has(ask, 'revise')), pull)
      const back = ours && answer > ours // its author has written after us. The automatic check sees a change of the files too
      const posts = [...both.map(i => [first(i.body), i.posted || i.created_at]), ...talk.filter(c => c.who === login).map(c => [first(c.body), c.at])]
      tasks.push({
        first: from.number, game, icon, part: part.charAt(0).toUpperCase() + part.slice(1), name: login, link: `https://github.com/${encodeURIComponent(login)}`, people: [{ login, face: avatar_url }],
        ask: ask && { says, number: ask.number, href: `${repo}/issues/${ask.number}`, at: ask.created_at }, pull: pull && { says: pulled(pull, has(pull, 'revise') && !back), number: pull.number, href: `${repo}/pull/${pull.number}`, at: pull.pull_request.merged_at || pull.created_at },
        worth: again ? 0 : basic(from.body) ? 3 : 6, answered: !!ours || both.some(i => i.labels.some(l => !own.test(l.name))),
        posts: posts.filter(p => p[0]).map(([url, at]) => ({ url, at, fresh: have[from.number] !== url })).sort((a, b) => a.url.startsWith('clip ') - b.url.startsWith('clip ') || time(b.at) - time(a.at)), // a still of a video only if there is no picture
      })
    }
    for (const a of asks) {
      const { p } = pulls.find(x => x.a === a && fits(x.p, a)) || {}
      if (a.state !== 'open' && !(p && p.pull_request.merged_at)) continue
      if (p) used.add(p).add(a)
      add(a, a, p)
    }
    // the rest: a task without a proposal, or a further level of one that has its pull request already. That is still one task, and brings no more points
    for (const { p, a } of pulls) if (!used.has(p) && /^\s*\[task\]/i.test(p.title)) add(p, null, p, used.has(a))
    // the games with the most progress come first, and the tasks of one game stay together
    const groups = new Map(); for (const t of tasks.sort((a, b) => rank(b) - rank(a) || a.first - b.first)) { if (!groups.has(t.game)) groups.set(t.game, []); groups.get(t.game).push(t) }
    return [...groups.values()]
  }

  // The day is in the page, and page.js turns it into "13 h ago"
  const stamp = iso => iso ? `<time datetime="${esc(iso)}">${new Date(iso).toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'Asia/Shanghai' })}</time>` : ''
  const ago = ms => { const m = Math.max(1, Math.floor(ms / 6e4)), d = Math.floor(m / 1440); return m < 60 ? `${m} min ago` : m < 2880 ? `${Math.floor(m / 60)} h ago` : `${d} days ago` }

  // The first letter of the name, and the picture over it. Pictures we saved load at once, and others (class far) let the letter show until they are there.
  const face = ({ login, face }, pics) => { const own = pics.faces[login], far = /^https:\/\/avatars\.githubusercontent\.com\//.test(face || '') ? face + (face.includes('?') ? '&' : '?') + 's=112' : ''; return `<i class="face" aria-hidden="true">${esc(login.charAt(0).toUpperCase())}${own || far ? `<img src="${esc(own || far)}" alt="" width="56" height="56"${own ? '' : ' class="far"'}>` : ''}</i>` }
  const faces = (t, pics) => t.people.map(p => face(p, pics)).join('')
  const pills = t => [t.ask, t.pull].filter(Boolean).map(s => s.says.toLowerCase().replace(' ', '-'))
  const state = (kind, s) => `<span class="cell"><span class="kind">${kind}</span>${s ? `<a class="is ${s.says.toLowerCase().replace(' ', '-')}" href="${esc(s.href)}">${s.says}${s.number ? ` <span>#${s.number}</span>` : ''}</a>${stamp(s.at)}` : '<span class="none" aria-label="none yet">–</span>'}</span>`
  // Of every picture in shots/ there is a small copy in small/, at the size of the page. The large one is for the large view, and for screens that can show more
  const view = (t, pics, seen, lazy) => { const s = shot(t, pics, seen); return s ? `<a class="view" href="${esc((t.pull || t.ask).href)}"><img src="${esc(s.src.replace(/^shots\//, 'small/'))}" alt="${esc(`${t.game}: ${t.part}`)}" width="720" height="405" ${lazy ? 'loading="lazy"' : 'fetchpriority="high"'}></a>` : `<span class="view">${t.posts.length ? 'Picture on GitHub' : 'No picture yet'}</span>` }
  const line = (t, pics, seen) => `<li data-pills="${pills(t).join(' ')}">${view(t, pics, seen, true)}<div class="task"><a class="pic${t.people.length > 1 ? ' two-of-us' : ''}" href="${esc(t.link)}" tabindex="-1" aria-hidden="true">${faces(t, pics)}</a><div><p>${esc(t.part)}</p><a class="name" href="${esc(t.link)}">${esc(t.name)}</a></div></div><div class="states">${state('Proposal', t.ask)}${state('Pull request', t.pull)}</div></li>`
  const table = (groups, pics, seen) => groups.map(g => `<section class="entry">${pics.icons[g[0].icon] ? `<img src="${pics.icons[g[0].icon]}" alt="" width="176" height="176" loading="lazy">` : `<i aria-hidden="true">${esc(g[0].game.charAt(0).toUpperCase())}</i>`}<h3>${esc(g[0].game)}</h3><ul>${g.map(t => line(t, pics, seen)).join('')}</ul></section>`).join('')

  // The newest picture of a task. One that the saved copy does not have comes from where its author put it, as soon as it has loaded there (seen), and until then the last one that we have stays.
  // We fetch such pictures only after one of us has answered the proposal, so that a stranger cannot put any picture on this page.
  const shot = (t, pics, seen) => { for (const p of t.posts) { if (!p.fresh) return pics.shots[t.first] && { src: pics.shots[t.first], at: p.at, t }; if (seen.has(p.url)) return { src: p.url, at: p.at, t } } return t.posts.length && pics.shots[t.first] && { src: pics.shots[t.first], at: t.posts[0].at, t } }
  const wanted = groups => groups.flat().filter(t => t.answered && t.posts.length && t.posts[0].fresh && /^https:\/\/(raw\.githubusercontent\.com|user-images\.githubusercontent\.com|github\.com\/user-attachments\/assets|huggingface\.co)\//.test(t.posts[0].url)).map(t => ({ first: t.first, url: t.posts[0].url }))
  // The four large pictures at the top: merged tasks first, then those we have confirmed, the latest first, and one for each person. Our own tasks stay in the table.
  const grade = t => t.pull && t.pull.says === 'Merged' ? 2 : t.ask && /Claimed|Accepted/.test(t.ask.says) ? 1 : 0
  const shots = (groups, pics, seen) => {
    const met = new Set(), list = groups.flat().filter(t => t.first).map(t => shot(t, pics, seen)).filter(Boolean).sort((a, b) => grade(b.t) - grade(a.t) || Date.parse(b.at) - Date.parse(a.at))
    return list.filter(({ t }) => !met.has(t.name) && met.add(t.name)).slice(0, 4).map(({ at, t }) => `<li>${view(t, pics, seen)}${grade(t) > 1 ? '<em>Merged</em>' : ''}<b><a href="${esc((t.pull || t.ask).href)}">${esc(t.game)}</a></b><p>${esc(t.part)}</p><span class="by">${faces(t, pics)}<span>${esc(t.name)}</span>${stamp(at)}</span></li>`).join('')
  }

  // AUTHORSHIP.md, Points. An accepted task gives its author 6, or 3 for basic manipulation, and a small fix gives 1 once it is merged, 3 at most in all.
  // What the lists do not show (the other authors of a task, reviews, work on the framework) one of us writes into a comment, on the proposal or on the pull request: "Points: @name 6, @other 2". The last number for a person in a task counts, also in place of the points above.
  const score = (items, notes, groups, close) => {
    const all = new Map(), of = (login, face) => { const k = login.toLowerCase(); if (!all.has(k)) all.set(k, { login, face, points: 0, early: 0, pending: 0, fixes: 0, yes: 0, asks: 0 }); return all.get(k) }
    const give = (p, n, at) => { p.points += n; if (Date.parse(at) < close) p.early += n; if (n > 2) p.built = true }, worth = new Map(), main = new Map(), said = new Map(), merged = new Map(items.filter(i => i.pull_request && i.pull_request.merged_at).map(i => [i.number, i.pull_request.merged_at]))
    for (const t of groups.flat()) if (t.first) {
      if (t.pull) { worth.set(t.pull.number, t.worth); if (t.ask) main.set(t.ask.number, t.pull.number) }
      if (lead(t.name) || !t.ask || /deferred|merged/.test(pills(t))) continue
      const p = of(t.name, t.people[0].face); if (!grade(t)) p.asks++; else if (t.pull) p.pending += t.worth; else p.yes++ // only a proposal that we have confirmed can bring points
    }
    for (const c of [...notes].sort((a, b) => Date.parse(a.at) - Date.parse(b.at))) { const m = lead(c.who) && c.body.match(/^[\s*_>-]*points[\s*_]*:(.*)$/im), n = main.get(c.n) || c.n; for (const [, login, k] of m ? m[1].matchAll(/@([a-z\d](?:[a-z\d-]*[a-z\d])?)[\s:*_=+]+(\d+)/gi) : []) said.set(n + '@' + login.toLowerCase(), { login, n: +k, at: merged.get(n) || c.at }) }
    for (const i of items) if (merged.has(i.number) && !lead(i.user.login) && !said.has(i.number + '@' + i.user.login.toLowerCase())) { const p = of(i.user.login, i.user.avatar_url), at = merged.get(i.number); if (task(i) || worth.has(i.number)) give(p, worth.get(i.number) ?? 6, at); else if (p.fixes++ < 3) give(p, 1, at) }
    for (const { login, n, at } of said.values()) if (!lead(login)) give(of(login), n, at)
    return [...all.values()].filter(p => p.points || p.pending || p.yes || p.asks).sort((a, b) => b.points - a.points || b.pending - a.pending || b.yes - a.yes || b.asks - a.asks)
  }
  // The bar behind a name: what it has. Until the first task is merged nobody has any, and the bar shows what the open pull requests of confirmed proposals can bring.
  const ranks = (list, pics) => { const some = list.some(p => p.points), most = Math.max(18, ...list.map(p => some ? p.points : p.pending)), share = n => n ? `max(52px,${(100 * n / most).toFixed(1)}%)` : '0'; return list.map(p => { const title = p.built && (p.points >= 18 || p.early >= 8) ? 'Core contributor' : p.points >= 6 || p.early >= 4 ? 'Co-author' : ''; return `<li><a href="${theirs(p.login)}" style="--has:${share(p.points)};--may:${share(some ? 0 : p.pending)}">${face(p, pics)}<span class="nick">${esc(p.login)}${title ? `<em>${title}</em>` : ''}</span><span class="sum">${p.points ? `<b>${p.points} ${p.points > 1 ? 'points' : 'point'}</b>` : ''}${p.pending ? `<span>${p.pending} pending</span>` : ''}${p.points || p.pending ? '' : `<span>${p.yes ? p.yes + ' claimed' : p.asks > 1 ? p.asks + ' proposals' : '1 proposal'}</span>`}</span></a></li>` }).join('') }

  // a button for each word on the pills that matters, with the number of rows that carry it, and a way down to the games that are left
  const free = (groups, games, taken) => { const on = new Set(groups.map(g => g[0].game)); return games.filter(g => !on.has(g.name) && !taken.includes(g.icon)) }
  const chips = (groups, now, left) => ['', 'Merged', 'Claimed', 'In review', 'Needs review', 'Needs changes', 'Incomplete'].map(name => { const k = name.toLowerCase().replace(' ', '-'), n = groups.flat().filter(t => !k || pills(t).includes(k)).length; return !n && /^In/.test(name) ? '' : `<button type="button" data-k="${k}" aria-pressed="${k === now}">${name || 'All'} <b>${n}</b></button>` }).join('') + (left ? `<a href="#free">Still free <b>${left} ↓</b></a>` : '')
  const crowd = (groups, pics) => { const met = new Map(); for (const p of groups.flat().flatMap(t => t.people)) if (!met.has(p.login)) met.set(p.login, p); return [...met.values()].map(p => `<li><a href="${theirs(p.login)}" title="${esc(p.login)}" aria-label="${esc(p.login)}">${face(p, pics)}</a></li>`).join('') + `<li class="many">${met.size} people</li>` }
  const open = (left, pics) => left.map(g => `<li><a href="${esc(propose(g.name.replace(/’/g, "'")))}">${pics.icons[g.icon] ? `<img src="${pics.icons[g.icon]}" alt="" width="176" height="176" loading="lazy">` : `<i aria-hidden="true">${esc(g.name.charAt(0))}</i>`}<span>${esc(g.name)}</span></a></li>`).join('') + `<li><a href="${esc(propose(''))}"><i aria-hidden="true">+</i><span>Another game</span></a></li>`

  // the two rounds: how much of each is over
  const rounds = (list, now) => list.map(([name, day, from, to], k) => { const a = Date.parse(from), b = Date.parse(to), left = Math.floor((b - now) / 864e5), part = Math.min(1, Math.max(0, (now - a) / (b - a))); return `<li><a href="${repo}/blob/main/AUTHORSHIP.md#rounds"><i><s style="width:${(part * 100).toFixed(1)}%"></s></i><b>${name}: merged by ${day}</b> <span>${now > b ? (k < list.length - 1 ? 'Closed' : 'Closed. Later tasks go into the next version') : left > 1 ? left + ' days left' : left ? '1 day left' : 'Last day'}</span></a></li>` }).join('')

  // All parts of the page that follow the lists. facts: the games, those that are taken, what we built ourselves, and the rounds. pics: the icons, the faces, for each task the picture that we have saved (shots), and where that one came from (have).
  const parts = ({ items, notes }, { games, taken, built, when }, pics, seen = new Set(), kind = '') => {
    const groups = read(items, notes, games, built, pics.have), left = free(groups, games, taken), people = score(items, notes, groups, Date.parse(when[0][3]))
    return { groups, people, html: { crowd: crowd(groups, pics), shots: shots(groups, pics, seen), points: ranks(people, pics), chips: chips(groups, kind, left.length), table: table(groups, pics, seen), open: open(left, pics) } }
  }
  // and with the two that follow the clock, as of the time of the saved copy
  const still = (saved, facts, pics) => { const all = parts(saved, facts, pics), now = Date.parse(saved.at); return { ...all, html: { ...all.html, rounds: rounds(facts.when, now), fresh: 'As of ' + new Date(now).toLocaleDateString('en-US', { month: 'long', day: 'numeric', timeZone: 'Asia/Shanghai' }) } } }

  return { repo, esc, posted, note, save, ago, wanted, rounds, parts, still }
})()
