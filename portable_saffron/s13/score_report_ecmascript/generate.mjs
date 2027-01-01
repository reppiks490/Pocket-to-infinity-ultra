import {readFileSync} from 'node:fs';
import {renderReport} from './render_report.mjs';
process.stdout.write(await renderReport(JSON.parse(readFileSync('example.json','utf8'))));
