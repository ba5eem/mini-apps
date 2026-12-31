// Makes apps/beam/arcade.html: the Plus games that are bigger versions of library games
// (apps/color/<id>-plus.html) behind one menu, as one nano app. Games that only come as Plus games stay out of it.
// It is far too big for one code, so it travels as an animated code (tools/beam.js).
// The build runs this, so the file is never edited by hand.
const fs = require('fs'), path = require('path'), root = path.join(__dirname, '..');

// `only`, a list of ids such as ['orbit', 'snake'], makes a smaller arcade of just those games, under another name.
exports.arcade = only => {
  const dir = path.join(root, 'apps/color');
  const files = fs.readdirSync(dir).filter(f => f.endsWith('-plus.html') && (!only || only.includes(f.replace('-plus.html', '')))).sort().map(f => `color/${f}`);
  const name = !only ? 'Plus Arcade' : only.length === 2 ? 'Plus Pair' : only.length === 3 ? 'Plus Trio' : `Plus ${only.length}`, key = only ? 'arcade' + only.length : 'arcade';
  return menu(name, key, files);
};

// The biggest one: the same ten games and as many library games as one Lux code holds (tools/lux.js), for trying a
// Lux code that is nearly full. The build makes apps/lux/big-arcade.html with it. The first ten of these opened on a real iPhone, each from
// a code of its own.
const LIBRARY = ['fruitmerge', 'blockfit', 'gemswap', 'klondike', 'hillrider', 'rocksplitter', 'pocketdungeon', 'pegshot', 'fivedice', 'sungka', 'freecell', 'chess', 'eightball'];
exports.bigArcade = () => menu('Big Arcade', 'arcadeBig', [...fs.readdirSync(path.join(root, 'apps/color')).filter(f => f.endsWith('-plus.html')).sort().map(f => `color/${f}`), ...LIBRARY.map(id => `${id}.html`)]);

// `files` are games in apps/. `key` is where the menu counts how often each was played.
function menu(name, key, files) {
  const games = files.map(f => {
    const html = fs.readFileSync(path.join(root, 'apps', f), 'utf8').trim(), find = re => (html.match(re) || [])[1];
    // Each game runs in a frame of its own. A frame doesn't get the reader's mini() by itself, so it borrows the menu's.
    const page = html.replace(/^<!DOCTYPE html>/i, '<!DOCTYPE html><script>try{mini=parent.mini}catch(e){}</script>');
    if (page === html) throw new Error(`apps/${f} doesn't start with <!DOCTYPE html>`);
    return [find(/<title>([^<]+)/).replace(/ Plus$/, ''), find(/name=icon content=([^ >]+)/), find(/name=theme-color content=(#[0-9a-f]+)/i), page];
  });
  // Inside a script, text can't hold a closing script tag or the start of a comment.
  const data = JSON.stringify(games).replace(/<\//g, '<\\/').replace(/<!--/g, '<\\!--');
  return `<!DOCTYPE html><meta charset=utf-8><title>${name}</title><meta name=icon content=🕹️><meta name=theme-color content=#123><meta name=viewport content="width=device-width,user-scalable=no,viewport-fit=cover"><style>
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{margin:0;height:100%;background:#123;color:#fff;font:16px system-ui;overflow:hidden;user-select:none;-webkit-user-select:none}
#m{position:fixed;inset:0;overflow-y:auto;padding:128px 16px calc(24px + env(safe-area-inset-bottom))}
h1{margin:0;font-size:34px}
p{margin:4px 0 18px;color:#9ab}
#g{display:grid;grid-template-columns:1fr 1fr;gap:12px}
#g button{border:0;border-radius:18px;padding:16px 8px 14px;color:#fff;font:600 16px system-ui;display:grid;gap:6px;justify-items:center;box-shadow:inset 0 0 0 2px #fff2}
#g button:active{transform:scale(.96)}
#g i{font:normal 40px system-ui}
#g small{font:400 12px system-ui;opacity:.75}
iframe{position:fixed;left:0;top:0;width:100%;height:calc(100% - 48px - env(safe-area-inset-bottom));border:0;background:#000}
#b{position:fixed;left:0;right:0;bottom:0;height:calc(48px + env(safe-area-inset-bottom));padding:0 8px env(safe-area-inset-bottom);background:#012;display:none;align-items:center;gap:8px}
#b button{border:0;border-radius:12px;height:36px;padding:0 14px;background:#357;color:#fff;font:600 15px system-ui}
#b span{color:#9ab}
</style><div id=m><h1>${name}</h1><p>${games.length} games in one code. It keeps your scores.</p><div id=g></div></div><div id=b><button id=k>‹ All games</button><span id=n></span></div><script>
let G=${data},F,P={}
try{P=JSON.parse(localStorage.${key}||'{}')}catch(e){}
let show=()=>{g.innerHTML='';G.map((a,i)=>{let e=document.createElement('button');e.style.background=a[2];e.innerHTML='<i>'+a[1]+'</i>'+a[0]+'<small>'+(P[i]?'Played '+P[i]+(P[i]>1?' times':' time'):'New')+'</small>';e.onclick=()=>play(i);g.append(e)})}
let play=i=>{P[i]=(P[i]||0)+1;try{localStorage.${key}=JSON.stringify(P)}catch(e){}
F=document.createElement('iframe');F.srcdoc=G[i][3];document.body.append(F);n.textContent=G[i][0];b.style.display='flex';m.style.display='none'}
k.onclick=()=>{F.remove();F=0;b.style.display='none';m.style.display='';show()}
show()</script>`;
}

if (require.main === module) {
  fs.mkdirSync(path.join(root, 'apps/beam'), { recursive: true });
  fs.writeFileSync(path.join(root, 'apps/beam/arcade.html'), exports.arcade() + '\n');
}
