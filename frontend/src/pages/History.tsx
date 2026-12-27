import { Link, useSearchParams } from 'react-router-dom';
import { ChevronRight, History } from 'lucide-react';
import { date, history, useData } from '../api/client';
import type { Summary } from '../types';
import { useProfile } from '../store/useStore';

export function Status({item}:{item:Summary}) {
  if (item.status === 'pending') return <span>В очереди</span>;
  if (item.status === 'running') return <span>Проверяется…</span>;
  if (item.status === 'error') return <span className="danger">Ошибка проверки</span>;
  return <span className={item.verdict==='Accepted'?'ok':'danger'}>{item.verdict}</span>;
}

export default function HistoryPage() {
  const teacher = useProfile().role === 'teacher';
  const [params] = useSearchParams();
  const id = params.get('task') || undefined;
  const {data,error,reload} = useData(() => history(id),id);
  return <>
    <div className="row heading"><h1><span className="tile large"><History/></span>{teacher ? 'Решения студентов' : 'Мои решения'}</h1>
      {id && <Link className="btn" to="/history">Все задания</Link>}
      <button onClick={reload}>Обновить</button>
    </div>
    {error ? <p role="alert">{error}</p> : !data ? <p>Загружаем решения…</p> : !data.length ?
      <div className="empty">Отправок пока нет. <Link to={teacher ? '/teacher' : '/tasks'}>Перейти к заданиям</Link></div> :
      data.map(s => <Link className="taskrow entry" to={'/history/'+s.submission_id} key={s.submission_id}>
        <ChevronRight/><div className="grow"><strong>{s.task_title || 'Задание '+s.task_id.slice(0,8)}</strong>
          <div className="muted">{teacher && 'Студент ' + s.student_id + ' · '}{date(s.created_at+'Z')} · {s.language_code}</div>
        </div><Status item={s}/>
      </Link>)}
  </>;
}
