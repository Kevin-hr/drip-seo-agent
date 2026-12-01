// StockxJersey-only official Search Console URL Inspection reader.
// Uses existing authorized_user ADC through the local CONNECT proxy. No credentials are printed.
// Usage: node gsc-api-inspect-stockxjersey.mjs <batch.json> [limit]
// Batch rows are objects {url,...}. Output stays in the requested OUT_DIR (default gsc-20261201).
import fs from 'node:fs';
import path from 'node:path';
import net from 'node:net';
import tls from 'node:tls';
import zlib from 'node:zlib';
import { fileURLToPath } from 'node:url';

const root = path.dirname(fileURLToPath(import.meta.url));
const PROXY = { host: '127.0.0.1', port: Number(process.env.GSC_PROXY_PORT ?? 7897) };
const SITE = 'sc-domain:stockxjersey.com';
const ADC = 'C:/Users/52648/AppData/Roaming/gcloud/application_default_credentials.json';
const REQ_TIMEOUT_MS = Number(process.env.GSC_REQ_TIMEOUT_MS ?? 15000);

function dechunk(buf) {
  const out = [];
  let i = 0;
  while (i < buf.length) {
    const nl = buf.indexOf('\r\n', i);
    if (nl < 0) break;
    const size = parseInt(buf.slice(i, nl).toString('latin1').split(';')[0], 16);
    if (!size) break;
    out.push(buf.slice(nl + 2, nl + 2 + size));
    i = nl + 2 + size + 2;
  }
  return Buffer.concat(out);
}

function connectTunnel(host, port) {
  return new Promise((resolve, reject) => {
    const req = net.connect({ port: PROXY.port, host: PROXY.host }, () => {
      req.write(`CONNECT ${host}:${port} HTTP/1.1\r\nHost: ${host}:${port}\r\n\r\n`);
    });
    let buf = '';
    const onData = chunk => {
      buf += chunk.toString('latin1');
      const idx = buf.indexOf('\r\n\r\n');
      if (idx < 0) return;
      const head = buf.slice(0, idx);
      if (!/^HTTP\/1\.\d 200/.test(head)) {
        reject(new Error('proxy CONNECT failed: ' + head.split('\r\n')[0]));
        req.destroy();
        return;
      }
      req.removeListener('data', onData);
      const rest = buf.slice(idx + 4);
      if (rest.length) req.unshift(Buffer.from(rest, 'latin1'));
      resolve(req);
    };
    req.on('data', onData);
    req.on('error', reject);
    req.setTimeout(REQ_TIMEOUT_MS, () => {
      req.destroy(new Error(`tunnel timeout ${REQ_TIMEOUT_MS}ms`));
      reject(new Error(`tunnel timeout ${REQ_TIMEOUT_MS}ms`));
    });
  });
}

async function httpsOverProxy(host, method, route, headers, body) {
  const socket = await connectTunnel(host, 443);
  const tlsSock = tls.connect({ socket, servername: host });
  await new Promise((res, rej) => {
    const t = setTimeout(() => rej(new Error(`tls timeout ${REQ_TIMEOUT_MS}ms`)), REQ_TIMEOUT_MS);
    tlsSock.once('secureConnect', () => { clearTimeout(t); res(); });
    tlsSock.once('error', e => { clearTimeout(t); rej(e); });
  });
  const payload = body ? Buffer.from(body) : null;
  const hdrs = { host, connection: 'close', ...headers };
  if (payload) hdrs['content-length'] = String(payload.length);
  const head = `${method} ${route} HTTP/1.1\r\n` + Object.entries(hdrs).map(([k, v]) => `${k}: ${v}`).join('\r\n') + '\r\n\r\n';
  tlsSock.write(head);
  if (payload) tlsSock.write(payload);
  const chunks = [];
  await new Promise((res, rej) => {
    const t = setTimeout(() => { tlsSock.destroy(); rej(new Error(`response timeout ${REQ_TIMEOUT_MS}ms`)); }, REQ_TIMEOUT_MS);
    tlsSock.on('data', c => chunks.push(c));
    tlsSock.on('end', () => { clearTimeout(t); res(); });
    tlsSock.on('error', e => { clearTimeout(t); rej(e); });
  });
  const raw = Buffer.concat(chunks);
  const sep = raw.indexOf('\r\n\r\n');
  const headText = raw.slice(0, sep).toString('latin1');
  let bodyBuf = raw.slice(sep + 4);
  if (/transfer-encoding:\s*chunked/i.test(headText)) bodyBuf = dechunk(bodyBuf);
  if (/content-encoding:\s*gzip/i.test(headText)) bodyBuf = zlib.gunzipSync(bodyBuf);
  return { status: Number(headText.split(' ')[1]), bodyText: bodyBuf.toString('utf8') };
}

const adc = JSON.parse(fs.readFileSync(ADC, 'utf8'));
if (adc.type !== 'authorized_user') throw new Error('Only existing authorized_user ADC is supported');
const QUOTA_PROJECT = adc.quota_project_id || '';
if (!QUOTA_PROJECT) throw new Error('ADC quota_project_id missing');

async function getToken() {
  const form = new URLSearchParams({ grant_type: 'refresh_token', client_id: adc.client_id, client_secret: adc.client_secret, refresh_token: adc.refresh_token }).toString();
  const r = await httpsOverProxy('oauth2.googleapis.com', 'POST', '/token', { 'content-type': 'application/x-www-form-urlencoded' }, form);
  const j = JSON.parse(r.bodyText);
  if (r.status !== 200) throw new Error('token HTTP ' + r.status);
  return j.access_token;
}

async function quota(token) {
  const r = await httpsOverProxy('www.googleapis.com', 'GET', '/webmasters/v3/sites/' + encodeURIComponent(SITE) + '/searchAnalytics/query', {
    authorization: 'Bearer ' + token, 'x-goog-user-project': QUOTA_PROJECT,
  }, null);
  return { httpStatus: r.status, body: r.bodyText.slice(0, 500) };
}

async function inspectOne(token, url) {
  const requestBody = JSON.stringify({ inspectionUrl: url, siteUrl: SITE, languageCode: 'en' });
  const r = await httpsOverProxy('searchconsole.googleapis.com', 'POST', '/v1/urlInspection/index:inspect', {
    authorization: 'Bearer ' + token, 'content-type': 'application/json', 'x-goog-user-project': QUOTA_PROJECT,
  }, requestBody);
  let j;
  try { j = JSON.parse(r.bodyText || '{}'); } catch { j = {}; }
  if (r.status !== 200) {
    const msg = j.error?.message || 'HTTP ' + r.status;
    return { url, error: msg, quotaExhausted: /quota|rate limit|RESOURCE_EXHAUSTED/i.test(msg), httpStatus: r.status };
  }
  const isr = j.inspectionResult?.indexStatusResult ?? {};
  if (!isr.verdict || !isr.coverageState) return { url, error: 'no verdict/coverageState in API response', httpStatus: 200 };
  return {
    url,
    verdict: isr.verdict,
    coverageState: isr.coverageState,
    indexingState: isr.indexingState ?? null,
    lastCrawlTime: isr.lastCrawlTime ?? '不适用',
    googleCanonical: isr.googleCanonical ?? '',
    userCanonical: isr.userCanonical ?? '',
    robotsTxtState: isr.robotsTxtState ?? null,
    pageFetchState: isr.pageFetchState ?? null,
    referringUrls: isr.referringUrls ?? [],
    sitemaps: isr.sitemaps ?? [],
    crawledAs: isr.crawledAs ?? null,
    source: 'gsc-api',
    apiResult: j.inspectionResult,
  };
}

const batchFile = process.argv[2];
const limit = Math.min(25, Number(process.argv[3] ?? 25));
if (!batchFile) throw new Error('usage: node gsc-api-inspect-stockxjersey.mjs <batch.json> [limit]');
const rows = JSON.parse(fs.readFileSync(path.resolve(root, batchFile), 'utf8').replace(/^\uFEFF/, ''));
const urls = rows.slice(0, limit).map(r => typeof r === 'string' ? r : r.url);
if (!urls.every(u => { try { const x = new URL(u); return x.hostname === 'www.stockxjersey.com' || x.hostname === 'stockxjersey.com'; } catch { return false; } })) {
  throw new Error('Batch contains a non-StockxJersey URL');
}

const token = await getToken();
const quotaBefore = await quota(token);
const results = [];
let succeeded = 0, failed = 0, quotaExhausted = false;
for (const u of urls) {
  try {
    const res = await inspectOne(token, u);
    if (res.error) { failed++; if (res.quotaExhausted) quotaExhausted = true; } else succeeded++;
    results.push(res);
  } catch (e) {
    failed++;
    results.push({ url: u, error: String(e?.message || e) });
  }
  if (quotaExhausted) break;
  await new Promise(r => setTimeout(r, 350));
}
const checkedAt = new Date().toISOString();
const ts = checkedAt.replace(/[-:]/g, '').replace(/\..+/, '').replace('T', 'T');
const outDir = process.env.OUT_DIR || 'gsc-20261201';
fs.mkdirSync(path.join(root, outDir), { recursive: true });
const outName = `${outDir}/batch-api-${ts}.json`;
const payload = {
  checkedAt,
  requestedUrls: urls,
  source: 'gsc-api (Search Console urlInspection.index:inspect; ADC webmasters.readonly; StockxJersey only)',
  siteUrl: SITE,
  quotaBefore,
  raw: { structuredContent: { siteUrl: SITE, count: urls.length, succeeded, failed, skipped: 0, quotaExhausted, results } },
  stoppedReason: quotaExhausted ? 'quota exhausted' : null,
};
fs.writeFileSync(path.join(root, outName), JSON.stringify(payload, null, 1));
console.log(JSON.stringify({ file: outName, checkedAt, requested: urls.length, succeeded, failed, quotaExhausted }));
