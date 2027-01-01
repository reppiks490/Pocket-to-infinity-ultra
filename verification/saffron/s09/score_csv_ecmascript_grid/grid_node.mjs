import {readFileSync} from 'node:fs';
import {exportCsv,canonical} from './score_csv.mjs';
const a=JSON.parse(readFileSync(0,'utf8'));
if(Array.isArray(a))process.stdout.write(JSON.stringify(a.map(canonical)));
else process.stdout.write(await exportCsv(a));
