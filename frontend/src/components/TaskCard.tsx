import { useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { Archive, ArchiveRestore, ChevronRight, CircleCheck, Clock3, FlaskConical, Pencil, Trash2, UserPlus, X } from 'lucide-react';
import { archive, assign, date, deadline, difficulty, message, remove } from '../api/client';
import { useStore } from '../store/useStore';
import type { Task } from '../types';

interface Props {task:Task; index:number; bank:boolean; solved:boolean; reload:()=>void}

export default function TaskCard({task:t,index,bank,solved,reload}:Props) {
  const {group,student} = useStore();
  const [kind,setKind] = useState<'student'|'group'>('group');
  const [error,setError] = useState('');
  const [busy,setBusy] = useState(false);
  const modal = useRef<HTMLDialogElement>(null);
  const due = deadline(t);
  const expired = due > 0 && due <= Date.now();
  const path = '/task/' + t.task_id + (bank ? '/edit' : '');
  async function act(action:()=>Promise<unknown>) {
    setError('');
    setBusy(true);
    try {
      await action();
      modal.current?.close();
      reload();
    } catch (e) {setError(message(e));}
    finally {setBusy(false);}
  }
  return <section className="entry">
    <div className="taskrow">
      <Link to={path} className="tasklink">
        <ChevronRight/><span className={'tile tint'+index%5}>{t.title[0].toUpperCase()}</span>
        <div><strong>{t.title}</strong><div className="muted">{t.topic} · {difficulty[t.difficulty] || t.difficulty}</div></div>
      </Link>
      <div className="meta">
        <div className="actions">
          {!bank && solved && <span className="ok"><CircleCheck/> Решено</span>}
          <span title="Количество тестов"><FlaskConical/> {t.test_count}</span>
          <span><Clock3/> {t.time_limit} с</span>
        </div>
        <div className="muted">{bank ? 'Назначений: '+t.assignments.length : expired ? 'Срок истёк' : due ? 'До '+date(due) : t.test_count ? 'Практика' : 'Нет тестов'}</div>
      </div>
      {bank && <div className="actions">
        {!t.archived && <button className="icon" title="Назначить" disabled={!t.test_count} onClick={() => {setError('');modal.current?.showModal();}}><UserPlus/></button>}
        <Link className="icon" to={path} title="Редактировать"><Pencil/></Link>
        <button className="icon" disabled={busy} title={t.archived?'Восстановить':'В архив'} onClick={() => {
          if (confirm((t.archived ? 'Восстановить' : 'Архивировать')+' «'+t.title+'»?')) act(() => archive(t));
        }}>{t.archived ? <ArchiveRestore/> : <Archive/>}</button>
        <button className="icon danger" disabled={busy} title="Удалить" onClick={() => {
          if (confirm('Удалить «'+t.title+'» вместе с тестами?')) act(() => remove(t.task_id));
        }}><Trash2/></button>
      </div>}
    </div>
    {error && !modal.current?.open && <p role="alert">{error}</p>}
    <dialog ref={modal} onClose={() => setError('')}>
      <form className="stack" onSubmit={e => {
        e.preventDefault();
        const data = new FormData(e.currentTarget);
        act(() => assign(t.task_id,{kind,target:String(data.get('target')).trim(),deadline:new Date(String(data.get('due'))).toISOString()}));
      }}>
        <div className="row"><h2>Назначить задание</h2><button type="button" aria-label="Закрыть" className="icon" onClick={() => modal.current?.close()}><X/></button></div>
        <strong>{t.title}</strong>
        {t.assignments.map(a => <div key={a.kind+a.target}>{a.target} · до {date(a.deadline)}</div>)}
        <label>Получатель<select value={kind} onChange={e => setKind(e.target.value === 'group' ? 'group':'student')}>
          <option value="group">Группа</option><option value="student">Студент</option></select></label>
        <label>{kind==='group'?'Название группы':'Идентификатор студента'}<input key={kind} required name="target" defaultValue={kind==='group'?group:student}/></label>
        <label>Срок сдачи<input name="due" required type="datetime-local"/></label>
        {error && <div role="alert">{error}</div>}
        <button disabled={busy} className="primary">Сохранить назначение</button>
      </form>
    </dialog>
  </section>;
}
