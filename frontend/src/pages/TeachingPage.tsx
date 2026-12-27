import { FormEvent, useEffect, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { BookOpen, Pencil, Plus, Unlink, UserPlus, X } from 'lucide-react';
import { addTeaching, message, removeTeaching, saveDiscipline, teachingPlan, useData } from '../api/client';
import type { Discipline, Profile } from '../types';

type Editor = {kind:'subject'; subject?:Discipline} | {kind:'link'; subject?:Discipline};
type Plan = Awaited<ReturnType<typeof teachingPlan>>;
const label = (u:Profile) => u.full_name===u.username ? u.username : u.full_name+' ('+u.username+')';

export default function TeachingPage() {
  const {data,error,reload} = useData(teachingPlan);
  const [params,setParams] = useSearchParams();
  const group = params.get('group') || '';
  const [editor,edit] = useState<Editor>();
  const [problem,setProblem] = useState('');
  const [teacher,setTeacher] = useState('');
  const [busy,setBusy] = useState(false);
  async function unlink(id:string, details:string) {
    if (!confirm('Снять закрепление «'+details+'»? Преподаватель потеряет доступ к решениям по этой группе и дисциплине.')) return;
    setProblem('');
    setBusy(true);
    try {await removeTeaching(id);reload();}
    catch(e) {setProblem(message(e));}
    finally {setBusy(false);}
  }
  if (error) return <p role="alert">{error}<button onClick={reload}>Повторить</button></p>;
  if (!data) return <p>Загружаем дисциплины…</p>;
  const {subjects,links,teachers,groups} = data;
  const filtered = links.filter(l=>(!group || l.group_id===group) && (!teacher || l.teacher_id===teacher));
  return <>
    <div className="row heading">
      <h1><span className="tile large"><BookOpen/></span>Дисциплины</h1>
      <button onClick={()=>edit({kind:'subject'})}><Plus/>Создать дисциплину</button>
      <button className="primary" disabled={!subjects.length} onClick={()=>edit({kind:'link'})}><UserPlus/>Закрепить преподавателя</button>
    </div>
    <div className="tools">
      <select aria-label="Группа" value={group} onChange={e=>setParams(e.target.value?{group:e.target.value}:{})}>
        <option value="">Все группы</option>
        {groups.map(g=><option key={g.group_id} value={g.group_id}>{g.name}</option>)}
      </select>
      <select aria-label="Преподаватель" value={teacher} onChange={e=>setTeacher(e.target.value)}>
        <option value="">Все преподаватели</option>
        {teachers.map(u=><option key={u.user_id} value={u.user_id}>{label(u)}</option>)}
      </select>
      <span className="muted">Закреплений · {filtered.length}</span>
    </div>
    {problem && <p role="alert">{problem}</p>}
    {subjects.map((d,i)=>{
      const matches = filtered.filter(l=>l.discipline_id===d.discipline_id);
      return <section className="course" key={d.discipline_id}>
        <div className="taskrow">
          <span className={'tile tint'+i%5}>{d.name[0]}</span><h2 className="grow">{d.name}</h2>
          <button className="icon" title="Переименовать дисциплину" onClick={()=>edit({kind:'subject',subject:d})}><Pencil/></button>
          <button className="icon" title="Закрепить по дисциплине" onClick={()=>edit({kind:'link',subject:d})}><UserPlus/></button>
        </div>
        {!matches.length && <div className="course-line muted">{teacher || group ? 'По выбранным фильтрам закреплений нет' : 'Преподаватели ещё не закреплены'}</div>}
        {matches.map(l=>{
          const person = teachers.find(t=>t.user_id===l.teacher_id);
          const name = groups.find(g=>g.group_id===l.group_id)?.name;
          return <div className="row course-line" key={l.id}>
            <Link to={'/admin/users?group='+encodeURIComponent(l.group_id)}>{name}</Link>
            <span className="grow">{person && label(person)}{!person?.active && ' · Вход закрыт'}</span>
            <button disabled={busy} className="icon danger" title="Снять закрепление"
              onClick={()=>unlink(l.id,[person?.full_name,name,d.name].join(' · '))}><Unlink/></button>
          </div>;
        })}
      </section>;
    })}
    {editor && <CourseDialog data={data} editor={editor} group={group} teacher={teacher}
      close={()=>edit(undefined)} saved={()=>{edit(undefined);setProblem('');reload();}}/>}
  </>;
}

function CourseDialog({data,editor,group,teacher,close,saved}:{
  data:Plan; editor:Editor; group:string; teacher:string; close:()=>void; saved:()=>void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const [error,setError] = useState('');
  const [busy,setBusy] = useState(false);
  useEffect(()=>{ref.current?.showModal();},[]);
  const active = data.teachers.filter(t=>t.active);
  const unavailable = editor.kind==='link' && (!data.groups.length || !active.length);
  async function submit(event:FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const value = (key:string)=>String(form.get(key) || '').trim();
    setBusy(true);
    try {
      if (editor.kind==='subject') await saveDiscipline(value('name'),editor.subject?.discipline_id);
      else await addTeaching({teacher_id:value('teacher'),group_id:value('group'),discipline_id:value('discipline')});
      saved();
    } catch(e) {setError(message(e));}
    finally {setBusy(false);}
  }
  return <dialog ref={ref} onCancel={close}>
    <form className="stack" onSubmit={submit}>
      <div className="row">
        <h2>{editor.kind==='link'?'Закрепить преподавателя':editor.subject?'Изменить дисциплину':'Новая дисциплина'}</h2>
        <button type="button" className="icon" aria-label="Закрыть" onClick={close}><X/></button>
      </div>
      {editor.kind==='subject' ? <label>Название<input name="name" required maxLength={200} defaultValue={editor.subject?.name}/></label> :
        unavailable ? <p>Сначала создайте группу и активную учётную запись преподавателя.</p> : <>
          <label>Дисциплина<select name="discipline" required defaultValue={editor.subject?.discipline_id || ''}>
            <option disabled value="">Выберите дисциплину</option>
            {data.subjects.map(d=><option key={d.discipline_id} value={d.discipline_id}>{d.name}</option>)}
          </select></label>
          <label>Группа<select name="group" required defaultValue={group}>
            <option disabled value="">Выберите группу</option>
            {data.groups.map(g=><option key={g.group_id} value={g.group_id}>{g.name}</option>)}
          </select></label>
          <label>Преподаватель<select name="teacher" required defaultValue={teacher}>
            <option disabled value="">Выберите преподавателя</option>
            {active.map(t=><option key={t.user_id} value={t.user_id}>{label(t)}</option>)}
          </select></label>
        </>}
      {error && <div role="alert">{error}</div>}
      <button disabled={unavailable || busy} className="primary">{busy?'Сохраняем…':'Сохранить'}</button>
    </form>
  </dialog>;
}
