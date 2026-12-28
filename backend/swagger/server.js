import { createServer } from 'node:http';
import { readFileSync } from 'node:fs';
import { merge } from './openapi.js';

const services = ['user-manage', 'task-service', 'submission-service'];
const assets = new Map([
  ['/docs', ['text/html; charset=utf-8', 'index.html']],
  ['/swagger-ui.css', ['text/css', 'node_modules/swagger-ui-dist/swagger-ui.css']],
  ['/swagger-ui-bundle.js', ['text/javascript', 'node_modules/swagger-ui-dist/swagger-ui-bundle.js']],
]);

async function specification(service) {
  const response = await fetch('http://' + service + ':8000/openapi.json', {signal: AbortSignal.timeout(5000)});
  if (!response.ok) throw new Error(service + ' returned ' + response.status);
  return [service, await response.json()];
}

createServer(async (req, res) => {
  const path = req.url.split('?')[0];
  const send = (status, body, type = 'application/json') => {
    res.writeHead(status, {'Content-Type': type});
    res.end(body);
  };
  try {
    if (path === '/' || path === '/docs/') {
      res.writeHead(302, {Location: '/docs'}).end();
      return;
    }
    if (assets.has(path)) {
      const [type, file] = assets.get(path);
      return send(200, readFileSync(file), type);
    }
    res.setHeader('Cache-Control', 'no-store');
    if (path === '/openapi.json') {
      return send(200, JSON.stringify(merge(await Promise.all(services.map(specification)))));
    }

    const health = services.find(name => path === '/health/' + name);
    if (!health && !path.startsWith('/api/')) return send(404, '{}');
    const service = health ?? ({tasks: 'task-service', submissions: 'submission-service'}[path.split('/')[2]]
      ?? 'user-manage');
    if (!services.includes(service)) return send(404, '{}');
    const headers = new Headers();
    for (const key of ['content-type', 'accept']) {
      if (req.headers[key]) headers.set(key, req.headers[key]);
    }
    const session = req.headers.cookie?.split(/;\s*/).find(c => c.startsWith('kgu_session='));
    if (session) headers.set('cookie', session);
    const response = await fetch('http://' + service + ':8000' + (health ? '/health' : req.url), {
      method: req.method, headers, redirect: 'manual', duplex: 'half',
      body: ['GET', 'HEAD'].includes(req.method) ? undefined : req,
    });
    const body = Buffer.from(await response.arrayBuffer());
    const cookies = response.headers.getSetCookie();
    if (cookies.length) res.setHeader('Set-Cookie', cookies);
    send(response.status, body, response.headers.get('content-type') ?? 'application/json');
  } catch (error) {
    console.error(error);
    send(502, JSON.stringify({detail: 'Не удалось получить ответ от сервиса. Проверьте docker compose ps.'}));
  }
}).listen(8080, '0.0.0.0');
