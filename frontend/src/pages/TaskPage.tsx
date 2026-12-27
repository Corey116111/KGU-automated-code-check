import { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { Clock3, Cpu, History, Play, Send } from 'lucide-react';
import * as api from '../api/client';
import { useProfile } from '../store/useStore';
import type { Language, Output, Task } from '../types';
import CodeEditor from '../components/CodeEditor';
import { Console } from '../components/VerdictPanel';

export default function TaskPage() {
  const {id=''} = useParams();
  const {data,error,reload} = api.useData(() => Promise.all([api.task(id),api.languages()]));
  if (error) return <p role="alert">{error} <button onClick={reload}>Повторить</button></p>;
  if (!data) return <p>Загружаем задание…</p>;
  const [task,all] = data;
  const options = task.allowed_languages.length
    ? all.filter(language => task.allowed_languages.some(allowed => allowed.code === language.code))
    : all;
  return <Workspace key={task.task_id} task={task} options={options}/>;
}

function Workspace({task:t,options}:{task:Task;options:Language[]}) {
  const student = useProfile().user_id;
  const navigate = useNavigate();
  const prefix = 'draft:'+student+':'+t.task_id+':';
  const [lang,choose] = useState(options.find(l => l.code === localStorage.getItem(prefix+'lang'))?.code || options[0]?.code || '');
  const [code,setCode] = useState(() => localStorage.getItem(prefix+lang) || '');
  const [stdin,setInput] = useState(t.test_cases[0]?.input_data || '');
  const [output,setOutput] = useState<Output>();
  const [busy,setBusy] = useState('');
  const [error,setError] = useState('');
  const due = api.deadline(t);
  const expired = due > 0 && due <= Date.now();
  async function send(check:boolean) {
    setBusy(check ? 'Отправляем…':'Выполняем…');
    setError('');
    setOutput(undefined);
    try {
      const body = api.solution(t.task_id,lang,code);
      if (check) {
        const created = await api.submit(body);
        navigate('/history/'+created.submission_id);
      } else setOutput(await api.run(body,stdin));
    } catch(e) {setError(api.message(e));}
    finally {setBusy('');}
  }
  return <>
    <div className="row heading"><h1>{t.title}</h1><Link className="btn" to={'/history?task='+t.task_id}><History/>Мои попытки</Link></div>
    <div className="columns work">
      <section className="statement">
        <div className="actions muted">{t.discipline_name} · {t.topic} · {api.difficulty[t.difficulty] || t.difficulty}<Clock3/>{t.time_limit} с <Cpu/>{t.memory_limit} МБ</div>
        {!!due && <p>{expired?'Срок сдачи истёк':'Сдать до '+api.date(due)}</p>}
        <p className="prose">{t.description}</p>
        {t.test_cases.map((c,i) => <div key={c.test_id} className="sample">
          <h3>Пример {i+1}</h3>
          <div className="pair"><div>Ввод<pre>{c.input_data || '—'}</pre></div><div>Вывод<pre>{c.expected_output || '—'}</pre></div></div>
          <button disabled={!!busy} onClick={() => {setInput(c.input_data);setOutput(undefined);}}>Подставить ввод</button>
        </div>)}
        <p className="muted">{t.test_count ? 'Всего тестов: '+t.test_count+' · скрытых: '+(t.test_count-t.test_cases.length) : 'Тестов пока нет. Доступен запуск со своим вводом.'}</p>
      </section>
      <section className="ide">
        {!options.length && <p role="status">Для этой задачи пока недоступен ни один из разрешённых языков.</p>}
        <div className="row"><select aria-label="Язык" value={lang} disabled={!!busy} onChange={e => {
          choose(e.target.value);
          localStorage.setItem(prefix+'lang',e.target.value);
          setCode(localStorage.getItem(prefix+e.target.value) || '');
          setOutput(undefined);
        }}>{options.map(l => <option value={l.code} key={l.code}>{l.name}</option>)}</select>
          <div className="actions"><button disabled={!!busy || expired || !code.trim() || !lang} onClick={() => send(false)}><Play/>Запустить</button>
          <button className="primary" disabled={!!busy || expired || !t.test_count || !code.trim() || !lang} onClick={() => send(true)}><Send/>Отправить</button></div>
        </div>
        <CodeEditor value={code} onChange={v => {setCode(v);localStorage.setItem(prefix+lang,v);}}/>
        <div className="console">
          <label>Входные данные<textarea rows={3} value={stdin} onChange={e => setInput(e.target.value)}/></label>
          <div aria-live="polite">{busy && <p>{busy}</p>}{error && <p role="alert">{error}</p>}{output && <Console output={output}/>}</div>
        </div>
      </section>
    </div>
  </>;
}
