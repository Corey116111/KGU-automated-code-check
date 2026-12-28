// Run from the repository root with Node 22+ after docker compose up --wait.
import assert from 'node:assert/strict';
import test from 'node:test';

const base = 'http://127.0.0.1:8080';
const ports = {'user-manage': 8002, 'task-service': 8000, 'submission-service': 8001};

test('Every published operation is present and all schema references resolve', async () => {
  const spec = await (await fetch(base + '/openapi.json')).json();
  const ids = new Set();
  for (const [service, port] of Object.entries(ports)) {
    const source = await (await fetch('http://127.0.0.1:' + port + '/openapi.json')).json();
    for (const [path, methods] of Object.entries(source.paths)) {
      const url = path === '/health' ? '/health/' + service : path;
      for (const method of Object.keys(methods)) {
        const op = spec.paths[url][method];
        assert.equal(op['x-service'], service);
        assert(!ids.has(op.operationId));
        ids.add(op.operationId);
      }
    }
    assert.equal((await fetch(base + '/health/' + service)).status, 200);
  }
  JSON.stringify(spec, (key, value) => {
    if (key === '$ref') assert(value.slice(2).split('/').reduce((obj, k) => obj[k], spec), value);
    return value;
  });
  console.log(ids.size, 'operations');
});

test('A single student session works across services and logout revokes it', async () => {
  const login = await fetch(base + '/api/auth/login', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({username: 'student', password: 'student123'}),
  });
  assert.equal(login.status, 200);
  const headers = {cookie: login.headers.get('set-cookie').split(';')[0]};
  try {
    for (const path of ['/api/auth/me', '/api/tasks', '/api/submissions/journal/me']) {
      assert.equal((await fetch(base + path, {headers})).status, 200, path);
    }
    assert.equal((await fetch(base + '/api/users', {headers})).status, 403);
  } finally {
    assert.equal((await fetch(base + '/api/auth/logout', {method: 'POST', headers})).status, 204);
  }
  assert.equal((await fetch(base + '/api/tasks', {headers})).status, 401);
});
