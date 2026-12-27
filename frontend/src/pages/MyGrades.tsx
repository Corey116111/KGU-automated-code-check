import { BookOpen, ChevronDown, History, RefreshCw } from 'lucide-react';
import { Link } from 'react-router-dom';
import { myJournal, useData } from '../api/client';
import ProgressSummary from '../components/ProgressSummary';
import type { MyCourse, MyGrade } from '../types';

function Grade({course, grade}: {course: MyCourse; grade: MyGrade}) {
  const {cell, limit} = grade;
  if (!cell) return <span className="muted">Не входит в расчёт</span>;
  if (cell.value === null) {
    const status = cell.accepted ? 'Ожидает оценки' : cell.overdue ? 'Срок истёк' :
      cell.attempts ? 'Нет принятого решения' : 'Нет попыток';
    return <>
      {course.mode === 'points' && <strong>— из {limit}</strong>}
      <div className={cell.overdue ? 'danger' : 'muted'}>{status}</div>
    </>;
  }
  if (course.threshold === null) return <strong className="ok">Решение принято</strong>;
  const score = course.mode === 'credit' ? (cell.value ? 'Зачёт' : 'Незачёт') : cell.value + ' из ' + limit;
  return <>
    <strong className={cell.value === limit ? 'ok' : cell.value === 0 ? 'danger' : ''}>{score}</strong>
    <div className="muted">{cell.manual ? 'Оценка преподавателя' : 'По принятому решению'}</div>
  </>;
}

function Course({course}: {course: MyCourse}) {
  return <section className="profile-progress my-course">
    <div className="course-progress">
      <div>
        <h2>{course.name}</h2>
        <div className="muted">{course.teacher}</div>
      </div>
      <ProgressSummary data={course}/>
    </div>
    {course.grades.length ? <details open>
      <summary><ChevronDown/>Задания <small>{course.grades.length}</small></summary>
      <ul>
        {course.grades.map(grade => <li className="row" key={grade.task_id}>
          <div className="grow">
            {grade.archived ? <strong>{grade.title} · Архив</strong> :
              <Link to={'/task/' + grade.task_id}>{grade.title}</Link>}
            {!!grade.cell?.attempts && <Link className="attempt-link" to={'/history?task=' + grade.task_id}>
              <History/>Мои попытки ({grade.cell.attempts})
            </Link>}
          </div>
          <div className="meta"><Grade course={course} grade={grade}/></div>
          {grade.cell?.comment && <div className="grade-comment">
            <strong>Комментарий преподавателя</strong>
            {grade.cell.comment}
          </div>}
        </li>)}
      </ul>
    </details> : <div className="muted">Заданий пока нет</div>}
  </section>;
}

export default function MyGrades() {
  const {data, error, reload} = useData(myJournal);
  return <>
    <div className="row heading">
      <h1><span className="tile large"><BookOpen/></span>Моя успеваемость</h1>
      <button onClick={reload}><RefreshCw/>Обновить</button>
    </div>
    {error ? <p role="alert">{error}</p> : !data ? <p role="status">Загружаем журнал…</p> :
      !data.length ? <div className="empty">Вам пока не назначены дисциплины</div> :
        data.map(course => <Course key={course.discipline_id + ':' + course.teacher_id} course={course}/>)}
  </>;
}
