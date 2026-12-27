import { ReactNode } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { ChevronRight, CircleCheck, CircleDashed, History } from 'lucide-react';
import { date, groupTasks, history, journalApi, useData } from '../api/client';
import type { Discipline, Summary } from '../types';
import ProgressSummary from '../components/ProgressSummary';
import { attemptsPath } from './groupLinks';

interface Props {
  group: string;
  student: string;
  subjects: Discipline[];
  tools: ReactNode;
  matches: (title: string) => boolean;
  compare: (a: string, b: string) => number;
}

function CourseProgress({group, student, subject}: Pick<Props, 'group' | 'student'> & {subject: Discipline}) {
  const {data, error, reload} = useData(async () => {
    const {mode, threshold, rows} = await journalApi(subject.discipline_id, group).load();
    const row = rows.find(item => item.student_id === student);
    if (!row) throw new Error('Студент не найден в журнале группы');
    return {name: subject.name, mode, threshold, total: row.total, maximum: row.maximum, eligible: row.eligible};
  });
  return <div className="course-progress">
    <strong>{subject.name}</strong>
    {error ? <div role="alert">{error} <button onClick={reload}>Повторить</button></div> :
      !data ? <span className="muted">Загружаем журнал…</span> : <ProgressSummary data={data}/>}
  </div>;
}

async function progress(group: string, student: string, subjects: Discipline[]) {
  const [attempts, courses] = await Promise.all([
    history(undefined, group, subjects.length === 1 ? subjects[0].discipline_id : undefined, student),
    Promise.all(subjects.map(async subject => ({
      subject, tasks: await groupTasks(group, subject.discipline_id),
    }))),
  ]);
  const byTask = new Map<string, Summary[]>();
  for (const attempt of attempts) {
    const list = byTask.get(attempt.task_id) || [];
    list.push(attempt);
    byTask.set(attempt.task_id, list);
  }
  return courses.flatMap(({subject,tasks}) => tasks.flatMap(task => {
    const {deadlines,task_id} = task;
    const due = [deadlines.group, deadlines[student]].filter(Boolean).map(Date.parse);
    if (Object.keys(deadlines).length && !due.length) return [];
    const submissions = (byTask.get(task_id) || []).filter(s => s.discipline_id === subject.discipline_id);
    const accepted = submissions.find(s => s.status === 'done' && s.verdict === 'Accepted');
    return [{
      ...task, subject, due: due.length ? Math.max(...due) : null,
      solved: !!accepted, report: accepted || submissions[0], count: submissions.length,
    }];
  }));
}

export default function StudentProfile({group, student, subjects, tools, matches, compare}: Props) {
  const [params, setParams] = useSearchParams();
  const {data, error, reload} = useData(() => progress(group, student, subjects));
  const active = data?.filter(task => !task.archived) || [];
  const tabs = [
    {key:'all', title:'Все задания', tasks:active},
    {key:'done', title:'Выполненные', tasks:active.filter(task => task.solved)},
    {key:'todo', title:'Невыполненные', tasks:active.filter(task => !task.solved)},
    {key:'archive', title:'Архив', tasks:data?.filter(task => task.archived) || []},
  ];
  const selected = tabs.find(tab => tab.key === params.get('tab')) || tabs[0];
  const visible = selected.tasks.filter(task => matches(task.title))
    .sort((a,b) => compare(a.title,b.title));

  function changeTab(key:string) {
    const next = new URLSearchParams(params);
    next.set('tab',key);
    setParams(next, {replace:true});
  }
  return <>
    <section className="profile-progress">
      <h2>Успеваемость</h2>
      {subjects.map(subject => <CourseProgress key={subject.discipline_id}
        group={group} student={student} subject={subject}/>)}
    </section>
    <div className="tabs">
      {tabs.map(tab => <button key={tab.key} className={selected === tab ? 'chosen' : ''}
        aria-pressed={selected === tab} onClick={() => changeTab(tab.key)}>
        {tab.title}<small>{data ? tab.tasks.length : '…'}</small>
      </button>)}
    </div>
    {tools}
    {error ? <p role="alert">{error} <button onClick={reload}>Повторить</button></p> :
      !data ? <p>Загружаем задания…</p> :
      !visible.length ? <div className="empty">{selected.tasks.length ?
        'Задания не найдены' : 'В этом разделе пока нет заданий'}</div> :
      visible.map((task, index) => {
        const {report, solved, due, subject} = task;
        const label = <>
          {report && <ChevronRight/>}
          <span className={'tile tint'+index%5}>{task.title[0].toUpperCase()}</span>
          <div>
            <strong>{task.title}</strong>
            <div className="muted">{subject.name} · {due ? 'До '+date(due) : 'Практика'}</div>
          </div>
        </>;
        return <section className="entry taskrow profile-task" key={task.task_id}>
          {report ? <Link className="tasklink" to={'/history/'+report.submission_id}
            title={solved ? 'Открыть принятое решение' : 'Открыть последнюю попытку'}>{label}</Link> :
            <div className="tasklink no-attempt">{label}</div>}
          <div className="meta">
            {solved ? <span className="ok"><CircleCheck/>Выполнено</span> :
              <span className={due && due <= Date.now() ? 'danger' : 'muted'}><CircleDashed/>
                {due && due <= Date.now() ? 'Срок истёк' : 'Не выполнено'}
              </span>}
            {report ? <Link className="attempt-link" to={attemptsPath(group,subject.discipline_id,student,task.task_id)}>
              <History/>Все попытки ({task.count})
            </Link> : <div className="muted">Нет попыток</div>}
          </div>
        </section>;
      })}
  </>;
}
