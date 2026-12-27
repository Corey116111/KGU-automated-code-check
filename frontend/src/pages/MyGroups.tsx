import { Link } from 'react-router-dom';
import { BookOpen, History, Users } from 'lucide-react';
import { directory, useData } from '../api/client';

export default function MyGroups() {
  const {data,error,reload} = useData(directory);
  return <>
    <div className="row heading"><h1><span className="tile large"><Users/></span>Мои группы</h1>
      <button onClick={reload}>Обновить</button>
    </div>
    {error ? <p role="alert">{error}</p> : !data ? <p>Загружаем группы…</p> :
      !data.teaching.length ? <div className="empty">Администратор пока не закрепил за вами ни одной группы.</div> :
      data.groups.map((group,i)=>{
        const members = data.students.filter(s=>s.group_id===group.group_id);
        const links = data.teaching.filter(l=>l.group_id===group.group_id);
        const history = '/history?group='+encodeURIComponent(group.group_id);
        return <section className="course" key={group.group_id}>
          <div className="taskrow">
            <span className={'tile tint'+i%5}>{group.name[0]}</span>
            <h2 className="grow">{group.name}</h2>
            <Link className="btn" to={history}><History/>Решения группы</Link>
          </div>
          <div className="actions course-line">
            {links.map(l=><div className="actions" key={l.id}>
              <Link to={history+'&discipline='+encodeURIComponent(l.discipline_id)}>
                {data.disciplines.find(d=>d.discipline_id===l.discipline_id)?.name}
              </Link>
              <Link className="btn" to={'/teacher/journal?'+new URLSearchParams({group:group.group_id,discipline:l.discipline_id})}>
                <BookOpen/>Журнал
              </Link>
            </div>)}
          </div>
          <details className="course-line" open={data.groups.length===1}>
            <summary>Состав группы · {members.length}</summary>
            {members.map(s=><div className="row entry roster" key={s.user_id}>
              <span>{s.full_name} {s.full_name!==s.username && <span className="muted">{s.username}</span>}</span>
              <Link to={history+'&student='+encodeURIComponent(s.user_id)}>Решения</Link>
            </div>)}
          </details>
        </section>;
      })}
  </>;
}
