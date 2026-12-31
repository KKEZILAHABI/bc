// Generates the dashboard's copy of the API contract from ../contracts/openapi.json:
//   src/api/schema.ts            TypeScript types (openapi-typescript)
//   src/test/contract-examples.json  the example response of every endpoint
// `--check` fails if either file is out of date (run it in CI and before a PR).
// The generated files are committed, so the Docker build (context: stream_4/) never needs ../contracts.
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import openapiTS, { astToString } from 'openapi-typescript';

const here = dirname(fileURLToPath(import.meta.url));
const specPath = resolve(here, '../../contracts/openapi.json');
const spec = JSON.parse(readFileSync(specPath, 'utf8'));
const check = process.argv.includes('--check');

const header = '// GENERATED from contracts/openapi.json by `npm run gen:contract`. Do not edit.\n';
const types = header + astToString(await openapiTS(spec));

const examples = {};
for (const [path, ops] of Object.entries(spec.paths)) {
  for (const [method, op] of Object.entries(ops)) {
    const ok = op.responses?.['200'] ?? op.responses?.['202'];
    const ex = ok?.content?.['application/json']?.example;
    if (ex !== undefined) examples[`${method.toUpperCase()} ${path}`] = ex;
  }
}
const exampleText = JSON.stringify({ version: spec.info.version, examples }, null, 2) + '\n';

const outputs = [
  [resolve(here, '../src/api/schema.ts'), types],
  [resolve(here, '../src/test/contract-examples.json'), exampleText],
];
let stale = false;
for (const [file, text] of outputs) {
  const current = existsSync(file) ? readFileSync(file, 'utf8') : '';
  if (current === text) continue;
  if (check) {
    console.error(`Out of date: ${file}. Run npm run gen:contract.`);
    stale = true;
  } else {
    writeFileSync(file, text);
    console.log(`Wrote ${file}`);
  }
}
if (stale) process.exit(1);
if (check) console.log(`Contract v${spec.info.version}: dashboard types and examples are up to date.`);
