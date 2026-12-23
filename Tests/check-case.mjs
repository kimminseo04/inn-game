import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const source = name => readFileSync(new URL('../Source/InnGame/'+name,import.meta.url),'utf8');
const game = source('InnGameMode.cpp');
const quoted = s => [...s.matchAll(/"(\w+)"/g)].map(m=>m[1]);
const required = quoted(game.match(/RequiredClues = (.*);/)[1]);
const suspects = quoted(game.match(/Suspects = (.*);/)[1]);
const culprit = game.match(/Culprit = "(\w+)"/)[1];
const ids = [...game.matchAll(/Clue\("(\w+)"/g)].map(m=>m[1]);
const positions = [...game.matchAll(/Place\(([^\n]+)/g)].map(m=>m[1]);
const reachable = new Set(positions.flatMap(quoted).filter(id=>ids.includes(id)));
const links = [...game.matchAll(/Link\("(\w+)", "(\w+)", "(\w+)"/g)];
assert.equal(links.length,2);
for (const [,speaker,clue,reveal] of links) {
  assert(positions.some(line=>quoted(line).includes(speaker)));
  assert(reachable.has(clue)); reachable.add(reveal);
}
assert(reachable.has('Tickets') && reachable.has('Seal'));
const ledger = source('InnLedger.h');
const serial = ledger.match(/Number = (\d+)/)[1];
assert.equal([...ledger.matchAll(/\{(\d+), TEXT/g)].filter(m=>m[1]===serial).length,1);
assert(source('InnCharacter.cpp').includes('AddClue("Counterfoil")'));
reachable.add('Counterfoil');
assert.deepEqual([...reachable].sort(),[...ids].sort());
assert.equal(ids.length,8);
const results = [0,0,0];
for (const who of suspects) for(let mask=0;mask<2**ids.length;mask++) {
  const choice = ids.filter((_,i)=>mask & (1<<i));
  results[choice.length!==required.length ? 0 : who===culprit && required.every(id=>choice.includes(id)) ? 2 : 1]++;
}
assert.deepEqual(results,[600,167,1]);
const interior = source('InnInterior.cpp');
const pools = [...interior.matchAll(/Pool\((-?\d+),(-?\d+),\d+,\d+,(\w+)\)/g)];
assert.deepEqual(pools.map(([,x,y,k])=>[Math.sign(+x),Math.sign(+y),k]),[[-1,-1,'Jade'],[1,-1,'Milk'],[1,1,'Blue'],[-1,1,'Rose']]);
console.log({clues:ids.length,positions:positions.length,counts:results,pools:pools.length});
