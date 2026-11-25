import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import apiClient from '../api/client';
import type { Task } from '../types';

type TestCase = { test_id?: number; input_data: string; expected_output: string; is_public: boolean };
export default function EditTaskPage() {
  const { id = '' } = useParams(); const navigate = useNavigate();
  const [task, setTask] = useState<Task | null>(null); const [tests, setTests] = useState<TestCase[]>([]);
  const [error, setError] = useState(''); const [saving, setSaving] = useState(false);
  useEffect(() => { Promise.all([apiClient.getTasks(), apiClient.getTestCases(id)]).then(([all, cases]) => { setTask(all.find(item => item.task_id === id) ?? null); setTests(cases); }).catch(() => setError('Не удалось загрузить задачу и тест-кейсы.')); }, [id]);
  const save = async () => { if (!task) return; setSaving(true); setError(''); try {
    await apiClient.updateTask(id, { title: task.title, topic: task.topic, difficulty: task.difficulty, description: task.description, time_limit: task.time_limit, memory_limit: task.memory_limit });
    for (const tc of tests) {
      const { test_id, ...payload } = tc;
      if (test_id !== undefined) await apiClient.updateTestCase(id, test_id, payload);
      else await apiClient.createTestCase(id, payload);
    }
    navigate(`/task/${id}`);
  } catch { setError('Сохранение не удалось. Проверьте доступность task-service.'); } finally { setSaving(false); } };
  if (!task) return <><h1>Редактирование задачи</h1><p>{error || 'Загрузка…'}</p></>;
  return <><h1>Редактирование задачи</h1>{error && <p style={{ color: 'var(--err)' }}>{error}</p>}
    <div className="grid cols-2"><section className="card"><h3>Условие</h3>
      <label className="muted">Название<input value={task.title} onChange={e => setTask({ ...task, title: e.target.value })} /></label>
      <label className="muted">Тема<input value={task.topic} onChange={e => setTask({ ...task, topic: e.target.value })} /></label>
      <label className="muted">Сложность<input value={task.difficulty} onChange={e => setTask({ ...task, difficulty: e.target.value })} /></label>
      <label className="muted">Условие<textarea style={{ minHeight: 220 }} value={task.description ?? ''} onChange={e => setTask({ ...task, description: e.target.value })} /></label>
      <label className="muted">Лимит времени (сек)<input type="number" value={task.time_limit ?? 20} onChange={e => setTask({ ...task, time_limit: Number(e.target.value) })} /></label>
      <label className="muted">Лимит памяти (МБ)<input type="number" value={task.memory_limit ?? 256} onChange={e => setTask({ ...task, memory_limit: Number(e.target.value) })} /></label>
    </section><section className="card"><h3>Тест-кейсы</h3>{tests.map((tc, i) => <div className="card" key={tc.test_id ?? `new-${i}`} style={{ marginBottom: 12 }}><b>Тест {i + 1}</b><label className="muted">Входные данные<textarea value={tc.input_data} onChange={e => setTests(list => list.map((x, index) => index === i ? { ...x, input_data: e.target.value } : x))} /></label><label className="muted">Ожидаемый ответ<textarea value={tc.expected_output} onChange={e => setTests(list => list.map((x, index) => index === i ? { ...x, expected_output: e.target.value } : x))} /></label>{tc.test_id !== undefined && <button className="btn secondary" onClick={async () => { await apiClient.deleteTestCase(id, tc.test_id!); setTests(list => list.filter(x => x.test_id !== tc.test_id)); }}>Удалить тест</button>}</div>)}<button className="btn secondary" onClick={() => setTests(list => [...list, { input_data: '', expected_output: '', is_public: true }])}>Добавить тест-кейс</button></section></div>
    <div style={{ marginTop: 16 }}><button className="btn" disabled={saving} onClick={save}>{saving ? 'Сохраняем…' : 'Сохранить изменения'}</button> <Link className="btn secondary" to={`/task/${id}`}>Отмена</Link></div>
  </>;
}
