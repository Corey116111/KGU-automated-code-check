import { useRef } from 'react';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import { ArrowDownAZ, ArrowUpAZ, BookOpen, ChevronRight, History, Search, Users, X } from 'lucide-react';
import { directory, useData } from '../api/client';
import type { Directory, Discipline, StudyGroup } from '../types';
import { attemptsPath, groupPath, groupsPath, studentPath } from './groupLinks';
import StudentProfile from './StudentProfile';

type Student = Directory['students'][number];

export default function MyGroups() {
  const {groupId, studentId} = useParams();
  const [params, setParams] = useSearchParams();
  const {data, error, reload} = useData(directory);

  if (error) return <p role="alert">{error} <button onClick={reload}>Повторить</button></p>;
  if (!data) return <p>Загружаем группы…</p>;

  const group = data.groups.find(g => g.group_id === groupId);
  const members = data.students.filter(s => s.group_id === groupId);
  const student = members.find(s => s.user_id === studentId);
  const subject = params.get('discipline') || '';
  const subjects = group ? subjectsFor(data, group) : data.disciplines;
  if ((groupId && !group) || (studentId && !student) ||
      (subject && !subjects.some(d => d.discipline_id === subject))) {
    return <p>Раздел недоступен. <Link to={groupsPath}>Вернуться к моим группам</Link></p>;
  }

  const query = params.get('q') || '';
  const reverse = params.get('order') === 'desc';
  const matches = (value: string) => value.toLowerCase().includes(query.trim().toLowerCase());
  const compare = (a: string, b: string) => a.localeCompare(b, 'ru', {numeric:true}) * (reverse ? -1 : 1);
  function change(key: string, value: string) {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    setParams(next, {replace:true});
  }

  const tools = <div className="tools">
    <div className="find">
      <Search/>
      <input aria-label="Поиск по списку" value={query} onChange={e => change('q', e.target.value)}
        placeholder={student ? 'Поиск по названию задания' : group ? 'Поиск по имени или логину' : 'Поиск по названию группы'}/>
      {query && <button className="icon" aria-label="Очистить" onClick={() => change('q','')}><X/></button>}
    </div>
    <select aria-label="Дисциплина" value={subject} onChange={e => change('discipline', e.target.value)}>
      <option value="">Все дисциплины</option>
      {subjects.map(d => <option key={d.discipline_id} value={d.discipline_id}>{d.name}</option>)}
    </select>
    <button onClick={() => change('order', reverse ? '' : 'desc')} title="Изменить порядок">
      {reverse ? <ArrowUpAZ/> : <ArrowDownAZ/>}{group && !student ? 'Имя' : 'Название'}
    </button>
  </div>;

  if (!group) {
    const groups = data.groups.filter(g => matches(g.name) && (!subject || data.teaching.some(t =>
      t.group_id === g.group_id && t.discipline_id === subject))).sort((a,b) => compare(a.name,b.name));
    const sizes = new Map<string, number>();
    for (const member of data.students) {
      if (member.group_id) sizes.set(member.group_id, (sizes.get(member.group_id) || 0) + 1);
    }
    return <>
      <div className="row heading">
        <h1><span className="tile large"><Users/></span>Мои группы</h1>
        <button onClick={reload}>Обновить</button>
      </div>
      {tools}
      {!groups.length && <div className="empty">{data.groups.length ? 'Группы не найдены' :
        'Администратор пока не закрепил за вами ни одной группы.'}</div>}
      {groups.map((item, index) =>
        <Link key={item.group_id} className="entry taskrow directory-row" to={groupPath(item.group_id, subject)}>
          <RowName index={index} title={item.name} subtitle={subjectsFor(data,item).map(d => d.name).join(', ')}/>
          <div className="meta"><span><Users/>Студентов — {sizes.get(item.group_id) || 0}</span></div>
        </Link>)}
    </>;
  }

  const groupIdValue = group.group_id;
  const selectedSubjects = subjects.filter(d => !subject || d.discipline_id === subject);
  const visible = members.filter(s => matches(s.full_name+' '+s.username))
    .sort((a,b) => compare(a.full_name,b.full_name));
  return <>
    <div className="row heading">
      <h1><span className="tile large">{(student?.full_name || group.name)[0].toUpperCase()}</span>
        {student?.full_name || group.name}
      </h1>
      <GroupJournal group={groupIdValue} subjects={selectedSubjects}/>
      <Link className="btn" to={attemptsPath(groupIdValue, subject, student?.user_id)}>
        <History/>{student ? 'Все решения' : 'Решения группы'}
      </Link>
    </div>
    {student ? <>
      <div className="profile-caption muted">
        <Link to={groupPath(groupIdValue, subject)}>{group.name}</Link> · Логин {student.username}
      </div>
      <StudentProfile key={subject} group={groupIdValue} student={student.user_id}
        subjects={selectedSubjects}
        tools={tools} matches={matches} compare={compare}/>
    </> : <>
      <div className="profile-caption muted">Студентов — {members.length} · {selectedSubjects.map(d => d.name).join(', ')}</div>
      {tools}
      {!visible.length && <div className="empty">{members.length ? 'Студенты не найдены' :
        'В группе пока нет активных студентов.'}</div>}
      {visible.map((member, index) => <StudentRow key={member.user_id} member={member}
        index={index} group={groupIdValue} subject={subject}/>)}
    </>}
  </>;
}

function subjectsFor(data: Directory, group: StudyGroup): Discipline[] {
  const ids = new Set(data.teaching.filter(t => t.group_id === group.group_id).map(t => t.discipline_id));
  return data.disciplines.filter(d => ids.has(d.discipline_id));
}

function StudentRow({member, index, group, subject}: {
  member: Student; index: number; group: string; subject: string;
}) {
  return <section className="entry taskrow">
    <Link className="tasklink" to={studentPath(group, member.user_id, subject)}>
      <RowName index={index} title={member.full_name} subtitle={'Логин '+member.username}/>
    </Link>
    <Link className="btn" to={attemptsPath(group, subject, member.user_id)}><History/>Решения</Link>
  </section>;
}

function GroupJournal({group, subjects}: {group:string; subjects:Discipline[]}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const path = (discipline: string) => '/teacher/journal?' + new URLSearchParams({group, discipline});
  if (subjects.length === 1) {
    return <Link className="btn" to={path(subjects[0].discipline_id)}><BookOpen/>Журнал</Link>;
  }
  return <>
    <button onClick={() => dialog.current?.showModal()}><BookOpen/>Журнал</button>
    <dialog ref={dialog} aria-label="Выбор дисциплины">
      <div className="stack">
        <div className="row">
          <h2>Выберите дисциплину</h2>
          <button className="icon" aria-label="Закрыть" onClick={() => dialog.current?.close()}><X/></button>
        </div>
        {subjects.map(d => <Link key={d.discipline_id} to={path(d.discipline_id)}>{d.name}</Link>)}
      </div>
    </dialog>
  </>;
}

function RowName({index, title, subtitle}: {index:number; title:string; subtitle:string}) {
  return <>
    <ChevronRight/>
    <span className={'tile tint'+index%5}>{title[0].toUpperCase()}</span>
    <div className="grow"><strong>{title}</strong><div className="muted">{subtitle}</div></div>
  </>;
}
