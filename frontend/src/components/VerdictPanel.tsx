import { useState, useEffect } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';
import { appeal, directory, message, report, useData } from '../api/client';
import { Status } from '../pages/History';
import { useProfile } from '../store/useStore';
import type { Output, Submission } from '../types';

export function Console({output:r,hidden=false}:{output:Output;hidden?:boolean}) {
  return <div>
    <p className="muted">{r.verdict} · {r.time_ms ?? '—'} мс · {r.memory_kb == null ? '—' : (r.memory_kb/1024).toFixed(1)} МБ</p>
    {!hidden && <><b>Вывод программы</b><pre>{r.stdout || 'Пустой вывод'}</pre>
      {r.stderr && <pre className="danger">{r.stderr}</pre>}</>}
  </div>;
}

export default function Report() {
  const teacher = useProfile().role === 'teacher';
  const {id=''} = useParams();
  const [sub,set] = useState<Submission>();
  const [error,setError] = useState('');
  const [revision,retry] = useState(0);
  const {data:people} = useData(() => teacher ? directory() : Promise.resolve(undefined), id);
  useEffect(() => {
    set(undefined);
    setError('');
    let current = true;
    let timer:number;
    async function poll() {
      try {
        const result = await report(id);
        if (!current) return;
        set(result);
        setError('');
        if (result.status==='pending' || result.status==='running') timer=window.setTimeout(poll,1000);
      } catch(e) {if (current) {set(undefined);setError(message(e));}}
    }
    poll();
    return () => {current=false;window.clearTimeout(timer);};
  },[id,revision]);
  const passed = sub?.results.filter(r => r.verdict==='Accepted').length;
  const student = people?.students.find(s => s.user_id===sub?.student_id);
  const group = people?.groups.find(g => g.group_id===sub?.group_id);
  const subject = people?.disciplines.find(d => d.discipline_id===sub?.discipline_id);
  return <>
    <div className="row heading"><h1>{sub?.task_title || 'Отчёт о проверке'}</h1>
      {sub && <Link className="btn" to={'/task/'+sub.task_id+(teacher?'/edit':'')}><ArrowLeft/>К заданию</Link>}</div>
    {error && <p role="alert">{error} <button onClick={() => retry(n=>n+1)}>Обновить</button></p>}
    {!sub ? !error && 'Загружаем отчёт…' : <div className="stack">
      {teacher && <p>{student ? <Link to={'/history?'+new URLSearchParams({
        group:sub.group_id,discipline:sub.discipline_id,student:sub.student_id
      })}>{student.full_name}{student.username!==student.full_name && ' ('+student.username+')'}</Link> : 'Студент '+sub.student_id}
        {group && ' · '+group.name}{subject && ' · '+subject.name}</p>}
      <div className="row" aria-live="polite"><h2><Status item={sub}/></h2>
        <span>Пройдено {passed} из {sub.total ?? sub.results.length}</span></div>
      {sub.status==='error' && <p role="alert">{sub.verdict}</p>}
      {sub.results.map((r,i) => <details className="card" key={r.test_id} open={r.verdict!=='Accepted' || Boolean(r.comment)}>
        <summary>Тест {i+1} {r.is_public ? '' : '· скрытый'} · <b className={r.verdict==='Accepted'?'ok':'danger'}>{r.verdict}</b></summary>
        {r.is_public && <div className="pair"><div>Ввод<pre>{r.input_data || '—'}</pre></div><div>Ожидалось<pre>{r.expected_output || '—'}</pre></div></div>}
        {r.comment && <div className="prose"><b>Комментарий преподавателя</b><div>{r.comment}</div></div>}
        <Console output={r} hidden={!r.is_public}/>
      </details>)}
      <details className="card"><summary>Исходный код · {sub.language_code}</summary><pre>{sub.source_code}</pre></details>
      {sub.appeal ? <p>Апелляция зарегистрирована · {sub.appeal}</p> : !teacher && sub.status==='done' &&
        <details className="card"><summary>Подать апелляцию</summary>
          <form className="stack" onSubmit={async e => {
            e.preventDefault();
            try {
              await appeal(id,String(new FormData(e.currentTarget).get('comment')));
              retry(n=>n+1);
            } catch(e) {setError(message(e));}
          }}><label>Комментарий<textarea required maxLength={2000} name="comment"/></label><button>Отправить апелляцию</button></form>
        </details>}
    </div>}
  </>;
}
