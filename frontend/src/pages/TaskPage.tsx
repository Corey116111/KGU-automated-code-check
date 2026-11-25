import { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import { Link } from 'react-router-dom';
import CodeEditor from '../components/CodeEditor';
import apiClient from '../api/client';
import type { Task } from '../types';

type Language = { code: string; name: string };
type JudgeSubmission = { submission_id: string; status: string; verdict?: string | null; results: { test_id: number; verdict: string; time_ms?: number | null; memory_kb?: number | null; stderr?: string | null }[] };
const defaultLanguages = [{ code: 'python', name: 'Python' }, { code: 'cpp', name: 'C++' }, { code: 'java', name: 'Java' }, { code: 'csharp', name: 'C#' }];

export default function TaskPage() {
  const { id } = useParams();
  
  const [task, setTask] = useState<Task | null>(null);
  
  const [code, setCode] = useState('print("Hello World")\n');
  const [languages, setLanguages] = useState<Language[]>(defaultLanguages);
  const [language, setLanguage] = useState('python');
  const [submission, setSubmission] = useState<JudgeSubmission | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (id) {
      apiClient.getTasks()
        .then(tasks => {
          const foundTask = tasks.find(t => t.task_id === id);
          setTask(foundTask || null);
        })
        .catch(err => {
          console.error("Ошибка загрузки задачи:", err);
          setTask(null);
        });
    }
  }, [id]);

  useEffect(() => {
    fetch('/api/tasks/languages').then(r => r.ok ? r.json() : Promise.reject()).then(data => { if (data.length) { setLanguages(data); setLanguage(data[0].code); } }).catch(() => {});
  }, []);

  const submit = async () => {
    if (!task) return;
    setSubmitting(true); setError(''); setSubmission(null);
    try {
      const response = await fetch('/api/submissions', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ task_id: task.task_id, language_code: language, source_code: code }) });
      if (!response.ok) throw new Error(await response.text() || `Ошибка отправки: ${response.status}`);
      const created: JudgeSubmission = await response.json(); setSubmission(created);
      for (let attempt = 0; attempt < 120; attempt++) {
        await new Promise(resolve => setTimeout(resolve, 1000));
        const result = await fetch(`/api/submissions/${created.submission_id}`);
        if (!result.ok) throw new Error(`Не удалось получить результат: ${result.status}`);
        const current: JudgeSubmission = await result.json(); setSubmission(current);
        if (current.status === 'done' || current.status === 'error') break;
      }
    } catch (e) { setError(e instanceof Error ? e.message : 'Не удалось отправить решение'); }
    finally { setSubmitting(false); }
  };

  if (!task) {
    return <h1>Загрузка задачи или задача не найдена...</h1>;
  }

  return (
    <>
      <h1>{task.title}</h1>
      <p className="muted">{task.topic} · сложность {task.difficulty}</p>
      <p><Link className="btn secondary" to={`/task/${task.task_id}/edit`}>Редактировать задачу</Link></p>
      
      <div className="grid cols-2" style={{ marginTop: 16 }}>
        <CodeEditor value={code} onChange={setCode} language={languages.find(item => item.code === language)?.name ?? language} />
        
        <div>
          <div className="card">
            <h3>Действия</h3>
            <label className="muted">Язык<select value={language} onChange={e => setLanguage(e.target.value)}>{languages.map(item => <option key={item.code} value={item.code}>{item.name}</option>)}</select></label>
            <button className="btn" style={{ marginTop: 12 }} disabled={submitting || !code.trim()} onClick={submit}>
              {submitting ? 'Проверяется…' : 'Запустить проверку'}
            </button>
          </div>
          {error && <div className="card" style={{ marginTop: 16, color: 'var(--err)' }}>{error}</div>}
          {submission && <div className="card" style={{ marginTop: 16 }}><h3>Результат Judge0</h3><p><b>{submission.status === 'done' ? submission.verdict : submission.status === 'error' ? 'Ошибка проверки' : 'Ожидание / выполнение'}</b></p>{submission.status === 'error' && submission.verdict && <p style={{ color: 'var(--err)', whiteSpace: 'pre-wrap' }}>{submission.verdict}</p>}<p className="muted">Отправка: {submission.submission_id}</p>{submission.results?.map((result, index) => <div className="task-item" key={`${result.test_id}-${index}`}><div><b>Тест {result.test_id}</b><div className="muted">{result.verdict}{result.stderr ? ` · ${result.stderr}` : ''}</div></div><div className="muted">{result.time_ms ?? '—'} мс · {result.memory_kb != null ? `${(result.memory_kb / 1024).toFixed(1)} МБ` : '—'}</div></div>)}</div>}
        </div>
      </div>
    </>
  );
}
