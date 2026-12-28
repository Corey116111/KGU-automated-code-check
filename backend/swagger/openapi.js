const sections = [
  ['/api/auth', 'Авторизация'],
  ['/api/users', 'Пользователи'],
  ['/api/disciplines', 'Дисциплины'],
  ['/api/tasks/journal', 'Задания журнала'],
  ['/api/tasks', 'Банк заданий'],
  ['/api/submissions/journal', 'Электронный журнал'],
  ['/api/submissions', 'Запуск и проверка решений'],
  ['/api/', 'Группы и преподаватели'],
];

function tag(path) {
  if (path === '/health') return 'Состояние сервисов';
  if (path.includes('/test-cases')) return 'Тест-кейсы';
  if (path.endsWith('/integrity')) return 'Античит';
  if (path.endsWith('/assignments')) return 'Назначения';
  return sections.find(([prefix]) => path.startsWith(prefix))?.[1] ?? 'Прочее';
}

export function merge(documents) {
  const spec = {
    openapi: '3.1.0',
    info: {
      title: 'КГУ · Практикум по программированию',
      version: '1.0',
      description: 'Начните с POST /api/auth/login. Нажмите Try it out, выберите пример для своей роли и нажмите Execute. Браузер сохранит сессию для всех разделов. Проверить вход можно через GET /api/auth/me.',
    },
    servers: [{url: '/'}],
    paths: {},
    components: {schemas: {}},
  };
  for (const [service, source] of documents) {
    // FastAPI generates identical names (e.g. HTTPValidationError) in each service.
    const doc = JSON.parse(JSON.stringify(source), (_, value) =>
      typeof value === 'string' ? value.replace(/^#\/components\/schemas\//, '$&' + service + '.') : value);
    for (const [name, schema] of Object.entries(doc.components?.schemas ?? {})) {
      spec.components.schemas[service + '.' + name] = schema;
    }
    for (const [path, methods] of Object.entries(doc.paths)) {
      const url = path === '/health' ? '/health/' + service : path;
      const target = spec.paths[url] ??= {};
      for (const [method, operation] of Object.entries(methods)) {
        if (target[method]) throw new Error('Duplicate operation ' + method + ' ' + url);
        operation.operationId = service + '.' + operation.operationId;
        operation.tags = [tag(path)];
        operation['x-service'] = service;
        if (path === '/health') operation.summary = service;
        // The browser sends the HttpOnly cookie itself.
        if (operation.parameters) {
          operation.parameters = operation.parameters.filter(p => p.in !== 'cookie' || p.name !== 'kgu_session');
        }
        if (path === '/api/auth/login' && method === 'post') {
          operation.requestBody.content['application/json'].examples = Object.fromEntries(
            ['student', 'teacher', 'admin'].map(username => [username, {value: {username, password: username + '123'}}])
          );
        }
        target[method] = operation;
      }
    }
  }
  return spec;
}
