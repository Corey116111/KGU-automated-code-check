import { FormEvent, ReactNode, useEffect, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { BookOpen, CheckCircle2, History, MessageSquareText, RefreshCw, SlidersHorizontal, X } from 'lucide-react';
import { directory, journalApi, message, useData } from '../api/client';
import { studentPath } from './groupLinks';
import type { Journal, JournalCell, JournalRow, JournalWork } from '../types';

type Selection = { discipline: string; group: string };
type Entry = { row: JournalRow; work: JournalWork; cell: JournalCell };
type Save = (request: () => Promise<unknown>) => void;

export default function JournalPage() {
  const [params, setParams] = useSearchParams();
  const {data, error, reload} = useData(directory);
  const discipline = params.get('discipline') || data?.disciplines[0]?.discipline_id;
  const groups = data?.groups.filter(g => data.teaching.some(t =>
    t.discipline_id === discipline && t.group_id === g.group_id)) || [];
  const group = params.get('group') || groups[0]?.group_id;
  const valid = discipline && group && groups.some(g => g.group_id === group);
  const [refresh, setRefresh] = useState(0);

  return <>
    <div className="row heading">
      <h1><span className="tile large"><BookOpen/></span>Электронный журнал</h1>
      <button onClick={() => {reload(); setRefresh(n => n + 1);}}><RefreshCw/>Обновить</button>
    </div>
    {error ? <p role="alert">{error}</p> : !data ? <p>Загружаем группы…</p> :
      !data.teaching.length ? <div className="empty">У вас пока нет закреплённых групп.</div> :
      !valid ? <p>Журнал недоступен. <Link to="/teacher/journal">Открыть свои группы</Link></p> : <>
        <div className="journal-select">
          <label>Дисциплина
            <select value={discipline} onChange={e => setParams({discipline:e.target.value})}>
              {data.disciplines.map(d => <option key={d.discipline_id} value={d.discipline_id}>{d.name}</option>)}
            </select>
          </label>
          <label>Группа
            <select value={group} onChange={e => setParams({discipline, group:e.target.value})}>
              {groups.map(g => <option key={g.group_id} value={g.group_id}>{g.name}</option>)}
            </select>
          </label>
        </div>
        <Gradebook key={JSON.stringify([discipline,group,refresh])} discipline={discipline} group={group}/>
      </>}
  </>;
}

function Gradebook({discipline, group}: Selection) {
  const api = journalApi(discipline, group);
  const {data, error, reload} = useData(api.load);
  const [editor, edit] = useState<'rules' | Entry>();
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState('');
  const [filter, setFilter] = useState('all');
  const [search, setSearch] = useState('');
  const close = () => {edit(undefined); setProblem('');};
  const save: Save = async request => {
    setBusy(true);
    setProblem('');
    try {
      await request();
      close();
      reload();
    } catch (e) {
      setProblem(message(e));
    } finally {
      setBusy(false);
    }
  };

  if (error) return <p role="alert">{error} <button onClick={reload}>Повторить</button></p>;
  if (!data) return <p>Загружаем журнал…</p>;
  if (!data.works.length) return <div className="empty">
    Для этой группы пока нет работ. <Link to="/constructor">Создать задание</Link>
  </div>;

  const credit = data.mode === 'credit';
  const works = data.works.filter(w => w.task_id in data.limits);
  const qualified = data.rows.filter(row => row.eligible).length;
  const visible = data.rows.filter(row => row.name.toLowerCase().includes(search.toLowerCase().trim()) &&
    (filter === 'all' || row.eligible === (filter === 'eligible')));
  const threshold = data.threshold;
  const impossible = threshold && data.rows.some(row => row.maximum < threshold);
  const entry = editor && editor !== 'rules' ? editor : undefined;
  return <>
    <div className="row journal-policy">
      <div>
        <h2>{threshold ? (credit ? 'Зачёты' : 'Баллы') : 'Правила автомата не заданы'}</h2>
        {threshold ? <span>Порог — {threshold} {credit ? 'зач.' : 'б.'} · {data.accept_solutions
          ? 'Accepted даёт максимум' : 'Оценки выставляются вручную'}</span> :
          <span>Выберите работы и порог. Сейчас показаны результаты проверки кода.</span>}
      </div>
      <button className={threshold ? '' : 'primary'} onClick={() => edit('rules')}>
        <SlidersHorizontal/>{threshold ? 'Изменить правила' : 'Настроить журнал'}
      </button>
    </div>
    {impossible && <p role="alert">У части студентов доступный максимум ниже порога. Проверьте личные назначения и состав работ.</p>}
    <div className="row journal-filter">
      <strong>{threshold ? 'На автомат выходят '+qualified+' из '+data.rows.length : 'Студентов в группе — '+data.rows.length}</strong>
      <div className="actions">
        <input type="search" aria-label="Поиск студента" placeholder="Найти студента" value={search}
          onChange={e => setSearch(e.target.value)}/>
        {threshold && <select aria-label="Право на автомат" value={filter} onChange={e => setFilter(e.target.value)}>
          <option value="all">Все студенты</option>
          <option value="eligible">Выходят на автомат</option>
          <option value="below">Ниже порога</option>
        </select>}
      </div>
    </div>
    {!visible.length ? <div className="empty">{data.rows.length ? 'Нет студентов по выбранным фильтрам' : 'В группе пока нет активных студентов'}</div> :
      <div className="journal-scroll">
        <table className="gradebook">
          <thead><tr>
            <th scope="col">Студент</th>
            <th scope="col">Итог</th>
            <th scope="col">Автомат</th>
            {works.map(work => <th key={work.task_id} scope="col">
              <Link to={'/task/'+work.task_id+'/edit'}>{work.title}</Link>
              <small>{!credit && 'до '+data.limits[work.task_id]+' б. '}{work.individual && 'Лично '}{work.archived && 'Архив'}</small>
            </th>)}
          </tr></thead>
          <tbody>{visible.map(row => <tr key={row.student_id}>
            <th scope="row"><Link to={studentPath(group,row.student_id,discipline)}>{row.name}</Link></th>
            <td><strong>{row.total}</strong> / {row.maximum}</td>
            <td>{!threshold ? '—' : row.eligible ? <span className="ok actions"><CheckCircle2/>Да</span> :
              <span className={row.maximum < threshold ? 'danger' : 'muted'}>Не хватает {threshold-row.total}</span>}</td>
            {works.map(work => {
              const cell = row.cells[work.task_id];
              if (!cell) return <td className="muted" key={work.task_id}>Не назначено</td>;
              const label = markLabel(cell, credit);
              return <td key={work.task_id}>
                <button className="grade" title={cell.comment || undefined}
                  aria-label={row.name+', '+work.title+', '+label+(cell.comment ? ', есть комментарий' : '')}
                  onClick={() => edit({row, work, cell})}>
                  <span className={'actions ' + (cell.value ? 'ok' : cell.overdue || cell.value === 0 ? 'danger' : '')}>
                    {label}{cell.comment && <MessageSquareText/>}
                  </span>
                  <small>{cell.manual ? 'Вручную' : cell.accepted ? 'Accepted' : cell.attempts ? 'Попыток — '+cell.attempts : ''}</small>
                </button>
              </td>;
            })}
          </tr>)}</tbody>
        </table>
      </div>}
    {editor && <JournalDialog title={entry ? entry.work.title : 'Правила автомата'} close={close} busy={busy} problem={problem}>
      {entry ? <GradeEditor entry={entry} data={data} busy={busy} group={group} discipline={discipline}
        submit={(value, comment) => save(() => api.mark(data.revision, entry.row.student_id, entry.work.task_id, value, comment))}
        configure={() => {setProblem(''); edit('rules');}}/> :
        <RulesEditor data={data} api={api} save={save} busy={busy}/>}
    </JournalDialog>}
  </>;
}

function markLabel(cell: JournalCell, credit: boolean) {
  if (cell.value !== null) {
    if (credit) return cell.value ? 'Зачёт' : 'Незачёт';
    return String(cell.value);
  }
  if (cell.accepted) return 'На оценку';
  if (cell.overdue) return 'Просрочено';
  return cell.attempts ? 'Без Accepted' : '—';
}

function JournalDialog({title, close, busy, problem, children}: {
  title: string; close: () => void; busy: boolean; problem: string; children: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {ref.current?.showModal();}, []);
  return <dialog className="journal-dialog" ref={ref} onCancel={e => busy ? e.preventDefault() : close()}>
    <div className="row">
      <h2 className="grow">{title}</h2>
      <button disabled={busy} className="icon" aria-label="Закрыть" onClick={close}><X/></button>
    </div>
    {children}
    {problem && <p role="alert">{problem}</p>}
  </dialog>;
}

function RulesEditor({data, api, save, busy}: {
  data: Journal; api: ReturnType<typeof journalApi>; save: Save; busy: boolean;
}) {
  const [mode, setMode] = useState(data.mode);
  const credit = mode === 'credit';
  const [included, setIncluded] = useState(() => new Set(Object.keys(data.limits)));
  const [points, setPoints] = useState<Record<string, number>>(data.mode === 'points' ? data.limits : {});
  const [threshold, setThreshold] = useState(data.threshold?.toString() || '');
  const [auto, setAuto] = useState(data.accept_solutions);
  const limits = Object.fromEntries([...included].map(id => [id, credit ? 1 : points[id] ?? 10]));
  const maximum = Object.values(limits).reduce((a,b) => a+b, 0);
  function submit(e: FormEvent) {
    e.preventDefault();
    save(() => api.rules({revision:data.revision, mode, threshold:Number(threshold), accept_solutions:auto, limits}));
  }
  return <form className="stack" onSubmit={submit}>
    <div className="pair">
      <label>Система оценивания
        <select value={mode} onChange={e => {setMode(e.target.value as Journal['mode']); setThreshold('');}}>
          <option value="credit">Зачёты</option>
          <option value="points">Баллы</option>
        </select>
      </label>
      <label>{credit ? 'Нужно зачётов' : 'Нужно баллов'}
        <input type="number" required min={1} max={Math.min(maximum,1000000)} value={threshold}
          onChange={e => setThreshold(e.target.value)} placeholder={'Максимум '+maximum}/>
      </label>
    </div>
    <label className="check"><input type="checkbox" checked={auto} onChange={e => setAuto(e.target.checked)}/>
      {credit ? 'Ставить зачёт за Accepted' : 'Ставить максимум баллов за Accepted'}
    </label>
    <div>
      <div className="row"><strong>Учитываемые работы</strong><span>Максимум — {maximum}</span></div>
      {data.works.map(work => {
        const id = work.task_id;
        const checked = included.has(id);
        return <div className="row journal-work" key={id}>
          <label className="check grow"><input type="checkbox" checked={checked} onChange={() => {
            const next = new Set(included);
            if (checked) next.delete(id); else next.add(id);
            setIncluded(next);
          }}/>{work.title}{work.individual && ' (личное задание)'}{work.archived && ' (архив)'}</label>
          {!credit && checked && <input type="number" aria-label={'Максимум за '+work.title}
            min={1} max={1000000} required value={points[id] === 0 ? '' : points[id] ?? 10}
            onChange={e => setPoints({...points,[id]:Number(e.target.value)})}/>}
        </div>;
      })}
    </div>
    <span className="muted">У каждого режима свои ручные оценки. Они сохраняются при переключении и имеют приоритет над проверкой кода.</span>
    <button className="primary" disabled={busy || !included.size}>Сохранить правила</button>
  </form>;
}

function GradeEditor({entry, data, group, discipline, submit, configure, busy}: Selection & {
  entry: Entry; data: Journal; submit: (value: number | null, comment: string | null) => void; configure: () => void; busy: boolean;
}) {
  const {row, work, cell} = entry;
  const [comment, setComment] = useState(cell.comment ?? '');
  const maximum = data.limits[work.task_id];
  const query = new URLSearchParams({group,discipline,student:row.student_id,task:work.task_id});
  return <div className="stack">
    <strong>{row.name}</strong>
    <div className="row">
      <span>Попыток — {cell.attempts}{cell.accepted && ' · Есть Accepted'}</span>
      {cell.attempts > 0 && <Link className="btn" to={'/history?'+query}><History/>Все попытки</Link>}
    </div>
    {!data.threshold ? <button className="primary" onClick={configure}>Настроить журнал</button> :
      <form className="stack" onSubmit={e => {
        e.preventDefault();
        submit(Number(new FormData(e.currentTarget).get('points')), comment.trim() || null);
      }}>
        {data.mode === 'credit' ? <label>Оценка
          <select required name="points" defaultValue={cell.value ?? ''}>
            <option disabled value="">Выберите оценку</option>
            <option value="1">Зачёт</option>
            <option value="0">Незачёт</option>
          </select>
        </label> : <label>Баллы из {maximum}
          <input required autoFocus name="points" type="number" min={0} max={maximum} defaultValue={cell.value ?? ''}/>
        </label>}
        <label>Комментарий для студента
          <textarea rows={3} maxLength={2000} value={comment} disabled={busy}
            placeholder="Например, не обработан случай пустого массива"
            onChange={event => setComment(event.target.value)}/>
        </label>
        <button className="primary" disabled={busy}>Сохранить оценку</button>
      </form>}
    {cell.manual && <button disabled={busy} onClick={() => submit(null, null)}>
      Сбросить ручную оценку{cell.comment && ' и комментарий'}
    </button>}
  </div>;
}
