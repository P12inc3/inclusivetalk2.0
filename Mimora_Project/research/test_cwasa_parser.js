const fs = require('fs');
const vm = require('vm');

const code = fs.readFileSync('app/public/cwa/allcsa.js', 'utf8');
// Extract from HNSDefs start up to the end of Ham4HMLGen
const startIdx = code.indexOf('// -------- HNSDefs.js --------');
const endIdx = code.indexOf('// -------- HMLBuilder.js --------');
const slice = code.slice(startIdx, endIdx);

const sandbox = {
  window: {},
  navigator: { userAgent: 'Node' },
  console: console,
  getCWAEnv: function() { return this.cwaenv; },
  cwaenv: {
    map: {},
    add: function(obj, name) { this.map[name] = obj; },
    get: function(name) {
      if (name === 'Logger') {
        return {
          get: () => ({
            debug: () => {},
            trace: () => {},
            info: () => {},
            warn: () => {}
          })
        };
      }
      return this.map[name];
    }
  }
};
sandbox.window = sandbox;
sandbox.self = sandbox;

vm.createContext(sandbox);
vm.runInContext(slice, sandbox);

const HNSDefs = sandbox.cwaenv.map['HNSDefs'];
const HamLexer = sandbox.cwaenv.map['HamLexer'];
const Ham4Parser = sandbox.cwaenv.map['Ham4Parser'];

function validateTags(tags) {
  let hamStr = '';
  for (const t of tags) {
    const ch = HNSDefs.hamMap[t];
    if (!ch) return { ok: false, err: `Unknown tag: ${t}` };
    hamStr += ch;
  }
  const lexer = new HamLexer(hamStr, Ham4Parser.tokenNames);
  const parser = new Ham4Parser(lexer);
  const root = parser.hamsinglesign().getTree();
  const err = parser.checkErrors();
  if (err) return { ok: false, err: err.errText };
  return { ok: true };
}

// Test several complex multi-finger & two-handed sign tag lists!
const tests = {
  D_hand: ['hampinch12open', 'hamdoublebent', 'hammiddlefinger', 'hamringfinger', 'hampinky', 'hamextfingeru', 'hampalml', 'hamchest', 'hamlrbeside', 'hammoveo', 'hamsmallmod'],
  E_claw: ['hamflathand', 'hamthumbacrossmod', 'hamindexfinger', 'hamfingerbendmod', 'hammiddlefinger', 'hamfingerbendmod', 'hamringfinger', 'hamfingerbendmod', 'hampinky', 'hamfingerbendmod', 'hamextfingeru', 'hampalmd', 'hamchest', 'hamlrbeside', 'hammoved', 'hamsmallmod'],
  K_hand: ['hamfinger23spread', 'hamthumbacrossmod', 'hammiddlefinger', 'hamfingerstraightmod', 'hamthumb', 'hamfingerstraightmod', 'hamextfingeru', 'hampalmd', 'hamchest', 'hamlrbeside', 'hammoveu', 'hamsmallmod'],
  I_pinky: ['hamfist', 'hamthumbacrossmod', 'hampinky', 'hamextfingeru', 'hampalmd', 'hamchin', 'hamlrbeside', 'hamcircleo', 'hamsmallmod'],
  Y_shaka: ['hamfist', 'hamthumboutmod', 'hampinky', 'hamextfingerul', 'hampalml', 'hamear', 'hamlrbeside', 'hamnodding', 'hamsmallmod'],
  ILY_plane: ['hamfinger2', 'hamthumboutmod', 'hampinky', 'hamextfingeruo', 'hampalmd', 'hamshoulders', 'hamlrbeside', 'hammoveuo'],
  W_three: ['hamfinger23spread', 'hamthumbacrossmod', 'hamringfinger', 'hamextfingeru', 'hampalml', 'hamchin', 'hamlrbeside', 'hammovei', 'hamsmallmod', 'hamrepeatfromstart'],
  Open8_feel: ['hamflathand', 'hamthumboutmod', 'hammiddlefinger', 'hamfingerbendmod', 'hamextfingeru', 'hampalml', 'hamchest', 'hamlrbeside', 'hammoveu', 'hamsmallmod'],
  Asymm_work: ['hamparbegin', 'hamfist', 'hamthumbacrossmod', 'hamextfingero', 'hampalml', 'hamplus', 'hamflathand', 'hamextfingeror', 'hampalmu', 'hamparend', 'hampalm', 'hamlrbeside', 'hammoved', 'hamsmallmod', 'hamrepeatfromstart'],
  Replace_open: ['hamsymmlr', 'hampinchall', 'hamextfingeru', 'hampalmu', 'hamchest', 'hamlrbeside', 'hamparbegin', 'hammoveu', 'hamsmallmod', 'hamreplace', 'hamfinger2345', 'hamthumboutmod', 'hamparend'],
};

if (process.argv[2] === '--all') {
  let passed = 0, failed = 0, total = 0;
  for (const sl of ['rsl', 'ksl', 'asl']) {
    const lines = fs.readFileSync(`data/${sl}/signs.jsonl`, 'utf8').trim().split('\n');
    for (const line of lines) {
      total++;
      const r = JSON.parse(line);
      const m = r.transcription.match(/<hamnosys_manual>([\s\S]*?)<\/hamnosys_manual>/);
      const manual = m ? m[1] : r.transcription;
      const tags = [...manual.matchAll(/<([a-zA-Z0-9_]+)\s*\/>/g)].map(x => x[1]);
      const res = validateTags(tags);
      if (res.ok) passed++;
      else {
        failed++;
        if (failed <= 20) console.log('FAIL:', sl, r.id, r.gloss, res.err, tags.join(' '));
      }
    }
  }
  console.log(`Validated ${total} catalog signs: ${passed} PASSED, ${failed} FAILED`);
  if (failed > 0) process.exit(1);
} else if (process.argv[2]) {
  const items = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  let passed = 0;
  let failed = 0;
  for (const item of items) {
    const m = item.sigml.match(/<hamnosys_manual>([\s\S]*?)<\/hamnosys_manual>/);
    const manual = m ? m[1] : item.sigml;
    const tags = [...manual.matchAll(/<([a-zA-Z0-9_]+)\s*\/>/g)].map(x => x[1]);
    const res = validateTags(tags);
    if (res.ok) {
      passed++;
    } else {
      failed++;
      console.log('FAIL:', item.gloss, res.err, tags.join(' '));
    }
  }
  console.log(`Validated ${items.length} SiGML items: ${passed} PASSED, ${failed} FAILED`);
  if (failed > 0) process.exit(1);
} else {
  for (const [name, tags] of Object.entries(tests)) {
    console.log(name.padEnd(15), validateTags(tags));
  }
}
