import { useEffect, useState } from 'react';
import apiClient from '../api/client';
import type { Task } from '../types';

type Language = { code: string; name: string };
type Submission = { submission_id: string; status: string; verdict?: string | null; results: { test_id: number; verdict: string; time_ms?: number; stdout?: string; stderr?: string }[] };

const fallbackLanguages = [{ code: 'python', name: 'Python' }, { code: 'cpp', name: 'C++' }, { code: 'java', name: 'Java' }, { code: 'csharp', name: 'C#' }];

export default function TestZone() {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [languages, setLanguages] = useState<Language[]>(fallbackLanguages);
  const [taskId, setTaskId] = useState('');
  const [language, setLanguage] = useState('python');
  const [code, setCode] = useState('print("Hello, world!")\n');
  const [submission, setSubmission] = useState<Submission | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    apiClient.getTasks().then(data => { setTasks(data); if (data.length) setTaskId(data[0].task_id); }).catch(() => setError('Не удалось загрузить задания. Проверьте task-service.'));
    fetch('/api/tasks/languages').then(r => r.ok ? r.json() : Promise.reject()).then(data => { if (data.length) setLanguages(data); }).catch(() => {});
  }, []);
  const task = tasks.find(item => item.task_id === taskId);
  const submit = async () => {
    if (!taskId || !code.trim()) return;
    setBusy(true); setError(''); setSubmission(null);
    try {
      const response = await fetch('/api/submissions', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ task_id: taskId, language_code: language, source_code: code }) });
      if (!response.ok) throw new Error((await response.text()) || `Ошибка ${response.status}`);
      const created: Submission = await response.json(); setSubmission(created);
      for (let i = 0; i < 60; i++) {
        await new Promise(resolve => setTimeout(resolve, 1000));
        const result = await fetch(`/api/submissions/${created.submission_id}`);
        if (!result.ok) throw new Error(`Не удалось получить результат (${result.status})`);
        const updated: Submission = await result.json(); setSubmission(updated);
        if (updated.status === 'done' || updated.status === 'error') break;
      }
    } catch (e) { setError(e instanceof Error ? e.message : 'Не удалось отправить решение'); }
    finally { setBusy(false); }
  };
  return <>
    <h1>Тестовая зона</h1><p className="muted">Выберите любое задание из базы и отправьте решение на Judge0.</p>
    {error && <div className="card" style={{ color: 'var(--err)', marginBottom: 16 }}>{error}</div>}
    <div className="grid cols-2" style={{ marginTop: 16, alignItems: 'start' }}>
      <section className="card"><h3>Задание</h3>
        <select value={taskId} onChange={e => setTaskId(e.target.value)} disabled={!tasks.length}><option value="">{tasks.length ? 'Выберите задание' : 'В базе пока нет заданий'}</option>{tasks.map(item => <option key={item.task_id} value={item.task_id}>{item.title} · {item.topic}</option>)}</select>
        {task && <div style={{ marginTop: 18 }}><p className="muted">{task.topic} · {task.difficulty}</p><div style={{ whiteSpace: 'pre-wrap', lineHeight: 1.65 }}>{task.description}</div></div>}
      </section>
      <section className="card"><h3>Решение</h3>
        <label className="muted">Язык<select style={{ margin: '8px 0 14px' }} value={language} onChange={e => setLanguage(e.target.value)}>{languages.map(l => <option key={l.code} value={l.code}>{l.name}</option>)}</select></label>
        <textarea className="code" aria-label="Исходный код" value={code} onChange={e => setCode(e.target.value)} spellCheck={false} />
        <button className="btn" style={{ marginTop: 12 }} onClick={submit} disabled={busy || !taskId || !code.trim()}>{busy ? 'Проверяем…' : 'Отправить на проверку'}</button>
      </section>
    </div>
    {submission && <section className="card" style={{ marginTop: 16 }}><h3>Результат проверки</h3><p>Статус: <strong>{submission.status === 'done' ? submission.verdict : submission.status === 'error' ? 'Ошибка проверки' : 'В очереди / выполняется'}</strong></p>{submission.status === 'error' && submission.verdict && <p style={{ color: 'var(--err)', whiteSpace: 'pre-wrap' }}>{submission.verdict}</p>}{submission.results?.map((r, i) => <div className="task-item" key={`${r.test_id}-${i}`}><span>Тест {r.test_id}: {r.verdict}</span><span className="muted">{r.time_ms != null ? `${r.time_ms} мс` : ''}{r.stderr ? ` · ${r.stderr}` : ''}</span></div>)}</section>}
  </>;
}
