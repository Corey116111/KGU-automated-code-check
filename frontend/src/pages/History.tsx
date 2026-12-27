import { Link, useSearchParams } from 'react-router-dom';
import { ChevronRight, History } from 'lucide-react';
import { date, directory, history, useData } from '../api/client';
import type { Summary } from '../types';
import { useProfile } from '../store/useStore';
import { studentPath } from './groupLinks';

export function Status({item}:{item:Summary}) {
  if (item.status === 'pending') return <span>В очереди</span>;
  if (item.status === 'running') return <span>Проверяется…</span>;
  if (item.status === 'error') return <span className="danger">Ошибка проверки</span>;
  return <span className={item.verdict==='Accepted'?'ok':'danger'}>{item.verdict}</span>;
}

export default function HistoryPage() {
  const teacher = useProfile().role === 'teacher';
  const [params,setParams] = useSearchParams();
  const id = params.get('task') || undefined;
  const group = teacher ? params.get('group') || undefined : undefined;
  const subject = teacher ? params.get('discipline') || undefined : undefined;
  const student = teacher ? params.get('student') || undefined : undefined;
  const {data,error,reload} = useData(async () => {
    const [items,people] = await Promise.all([history(id,group,subject,student),teacher ? directory() : undefined]);
    return {items,people};
  },params.toString());
  const people = data?.people;
  const labels = new Map(people?.students.map(s=>[s.user_id,s.full_name===s.username ? s.username : s.full_name+' ('+s.username+')']));
  const groups = new Map(people?.groups.map(g=>[g.group_id,g.name]));
  const subjects = new Map(people?.disciplines.map(d=>[d.discipline_id,d.name]));
  const allowed = new Set(people?.teaching.filter(t=>!group || t.group_id===group).map(t=>t.discipline_id));
  const members = people?.students.filter(s=>(!group || group===s.group_id) &&
    (!subject || people.teaching.some(l=>l.group_id===s.group_id && l.discipline_id===subject)));
  function filter(key:string,value:string) {
    const next = new URLSearchParams(params);
    if (key==='group') next.delete('discipline');
    if (key!=='student') next.delete('student');
    if (value) next.set(key,value); else next.delete(key);
    setParams(next);
  }
  return <>
    <div className="row heading"><h1><span className="tile large"><History/></span>{teacher ? 'Решения студентов' : 'Мои решения'}</h1>
      {group && student && labels.has(student) ?
        <Link className="btn" to={studentPath(group,student,subject)}>Профиль студента</Link> :
        id && <Link className="btn" to="/history">Все задания</Link>}
      <button onClick={reload}>Обновить</button>
    </div>
    {teacher && people && <div className="tools">
      <select aria-label="Группа" value={group || ''} onChange={e=>filter('group',e.target.value)}>
        <option value="">Все группы</option>
        {[...groups].map(([key,name])=><option key={key} value={key}>{name}</option>)}
      </select>
      <select aria-label="Дисциплина" value={subject || ''} onChange={e=>filter('discipline',e.target.value)}>
        <option value="">Все дисциплины</option>
        {[...subjects].filter(([key])=>allowed.has(key)).map(([key,name])=><option key={key} value={key}>{name}</option>)}
      </select>
      <select aria-label="Студент" value={student || ''} onChange={e=>filter('student',e.target.value)}>
        <option value="">Все студенты</option>
        {members?.map(s=><option key={s.user_id} value={s.user_id}>{labels.get(s.user_id)}</option>)}
      </select>
      {(group || subject || student) && <Link to="/history">Сбросить фильтры</Link>}
    </div>}
    {error ? <p role="alert">{error}</p> : !data ? <p>Загружаем решения…</p> : !data.items.length ?
      <div className="empty">Отправок пока нет. <Link to={teacher ? '/teacher' : '/tasks'}>Перейти к заданиям</Link></div> :
      data.items.map(s => <Link className="taskrow entry" to={'/history/'+s.submission_id} key={s.submission_id}>
        <ChevronRight/><div className="grow"><strong>{s.task_title || 'Задание '+s.task_id.slice(0,8)}</strong>
          <div className="muted">{teacher && [labels.get(s.student_id),groups.get(s.group_id),subjects.get(s.discipline_id),''].join(' · ')}{date(s.created_at+'Z')} · {s.language_code}</div>
        </div><Status item={s}/>
      </Link>)}
  </>;
}
