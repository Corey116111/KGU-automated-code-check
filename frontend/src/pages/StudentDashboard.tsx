import { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { ArrowDownAZ, ArrowUpAZ, CodeXml, Plus, Search, X } from 'lucide-react';
import { history, tasks, useData } from '../api/client';
import TaskCard from '../components/TaskCard';
import { useProfile } from '../store/useStore';
import { BankActions } from './TeacherDashboard';

export default function StudentDashboard({bank = false}: {bank?:boolean}) {
  const group = useProfile().group || 'Мои задания';
  const [params, setParams] = useSearchParams();
  const q = params.get('q') || '';
  const [tab, select] = useState(0);
  const [topic, filter] = useState('');
  const [subject, setSubject] = useState('');
  const [reverse, sort] = useState(false);
  const {data, error, reload} = useData(tasks);
  const attempts = useData(() => bank ? Promise.resolve([]) : history());
  const solved = new Set(attempts.data?.filter(s => s.verdict === 'Accepted').map(s => s.task_id));
  const list = data || [];
  const sections = bank
    ? [['Активные',list.filter(t => !t.archived)], ['Архив',list.filter(t => t.archived)]] as const
    : [['Все задания',list], ['Назначенные',list.filter(t => t.assignments.length)],
       ['Нерешённые',list.filter(t => !solved.has(t.task_id))], ['Решённые',list.filter(t => solved.has(t.task_id))]] as const;
  const visible = sections[tab][1].filter(t => (!subject || subject===t.discipline_id) && (!topic || topic === t.topic) &&
    (t.title + ' ' + t.topic).toLowerCase().includes(q.trim().toLowerCase()))
    .sort((a,b) => a.title.localeCompare(b.title,'ru',{numeric:true}) * (reverse ? -1 : 1));
  return <>
    <div className="row heading">
      <h1><span className="tile large">{bank ? <CodeXml/> : group[0]}</span>{bank ? 'Банк заданий' : group}</h1>
      <div className="actions">
        {bank ? <BankActions list={list} reload={reload}/> : <Link className="btn" to="/history">Мои решения</Link>}
        {bank && <Link className="primary btn" to="/constructor"><Plus/>Создать задание</Link>}
      </div>
    </div>
    <div className="tabs">{sections.map(([title,items],i) =>
      <button key={title} className={tab===i?'chosen':''} onClick={() => select(i)}>{title}<small>{items.length}</small></button>)}</div>
    <div className="tools">
      <div className="find"><Search/><input placeholder="Поиск по названию или теме" aria-label="Поиск по списку" value={q}
        onChange={e => setParams(e.target.value ? {q:e.target.value} : {}, {replace:true})}/>
        {q && <button className="icon" aria-label="Очистить" onClick={() => setParams({})}><X/></button>}</div>
      <select aria-label="Дисциплина" value={subject} onChange={e=>setSubject(e.target.value)}>
        <option value="">Все дисциплины</option>
        {[...new Map(list.map(t=>[t.discipline_id,t.discipline_name]))].map(([id,name])=><option key={id} value={id}>{name}</option>)}
      </select>
      <select aria-label="Тема" value={topic} onChange={e => filter(e.target.value)}>
        <option value="">Все темы</option>{[...new Set(list.map(t => t.topic))].map(x => <option key={x}>{x}</option>)}
      </select>
      <button onClick={() => sort(!reverse)} title="Изменить порядок">{reverse ? <ArrowUpAZ/> : <ArrowDownAZ/>} Название</button>
    </div>
    {error ? <p role="alert">{error} <button onClick={reload}>Повторить</button></p> : !data ? <p>Загружаем задания…</p> :
      !visible.length ? <div className="empty">{q || topic ? 'По вашему запросу ничего не найдено' : 'Здесь пока нет заданий'}</div> :
      visible.map((t,i) => <TaskCard key={t.task_id} task={t} index={i} bank={bank} solved={solved.has(t.task_id)} reload={reload}/>)}
    {attempts.error && <p role="alert">Статусы решений недоступны. <button onClick={attempts.reload}>Повторить</button></p>}
  </>;
}
