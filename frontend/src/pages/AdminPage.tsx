import { FormEvent, useEffect, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { Contact, Pencil, Plus, Search, Trash2, UserPlus, Users, X } from 'lucide-react';
import { accounts, deleteGroup, message, restoreSession, saveGroup, saveUser, useData } from '../api/client';
import { useProfile } from '../store/useStore';
import type { Profile, Role, StudyGroup } from '../types';

const roles: Record<Role,string> = {
  student:'Студент', teacher:'Преподаватель', admin:'Администратор',
};
type Editor = {kind:'user'; user?:Profile} | {kind:'group'; group?:StudyGroup}
  | {kind:'member'; group:StudyGroup};

export default function AdminPage({groupsTab=false}:{groupsTab?:boolean}) {
  const {data,error,reload} = useData(accounts);
  const [params,setParams] = useSearchParams();
  const [editor,edit] = useState<Editor>();
  const [problem,setProblem] = useState('');
  const [role,filter] = useState('');
  const [busy,setBusy] = useState(false);
  const query = params.get('q') || '';
  const groupId = params.get('group') || '';
  const matches = (text:string) => text.toLocaleLowerCase().includes(query.trim().toLocaleLowerCase());
  const users = data?.users || [];
  const groups = data?.groups || [];
  const current = groups.find(g => g.group_id === groupId);
  const visible = users.filter(u => (!role || u.role === role) && (!groupId || u.group_id === groupId)
    && matches([u.full_name,u.username,u.group].join(' ')));
  const listed = groups.filter(g => matches(g.name));

  function changeParam(name:string,value:string) {
    const next = new URLSearchParams(params);
    if (value) next.set(name,value); else next.delete(name);
    setParams(next,{replace:true});
  }
  async function remove(group:StudyGroup) {
    if (!confirm('Удалить пустую группу «'+group.name+'»?')) return;
    setBusy(true);
    setProblem('');
    try { await deleteGroup(group.group_id); reload(); }
    catch(e) { setProblem(message(e)); }
    finally { setBusy(false); }
  }

  return <>
    <div className="row heading">
      <h1><span className="tile large">{groupsTab ? <Users/> : <Contact/>}</span>
        {groupsTab ? 'Учебные группы' : current?.name || 'Пользователи'}</h1>
      {current && <button onClick={()=>edit({kind:'member',group:current})}><UserPlus/>Добавить студента</button>}
      <button disabled={!data} className="primary" onClick={()=>edit(groupsTab?{kind:'group'}:{kind:'user'})}>
        <Plus/>{groupsTab ? 'Создать группу' : 'Создать пользователя'}
      </button>
    </div>
    <div className="tools">
      <div className="find"><Search/><input aria-label="Поиск по списку" value={query}
        placeholder={groupsTab ? 'Название группы' : 'ФИО, логин или группа'}
        onChange={e=>changeParam('q',e.target.value)}/>
        {query && <button className="icon" aria-label="Сбросить поиск" onClick={()=>changeParam('q','')}><X/></button>}
      </div>
      {!groupsTab && <>
        <select aria-label="Фильтр по роли" value={role} onChange={e=>filter(e.target.value)}>
          <option value="">Все роли</option>
          {Object.entries(roles).map(([key,name])=><option key={key} value={key}>{name}</option>)}
        </select>
        <select aria-label="Фильтр по группе" value={groupId} onChange={e=>changeParam('group',e.target.value)}>
          <option value="">Все группы</option>
          {groups.map(g=><option key={g.group_id} value={g.group_id}>{g.name}</option>)}
        </select>
      </>}
    </div>
    {problem && <p role="alert">{problem}</p>}
    {error ? <p role="alert">{error}<button onClick={reload}>Повторить</button></p> :
      !data ? <p>Загрузка…</p> : groupsTab ? listed.length ? listed.map((g,i)=>{
        const count = users.filter(u=>u.group_id===g.group_id).length;
        return <section className="entry taskrow" key={g.group_id}>
          <Link className="tasklink" to={'/admin/users?group='+encodeURIComponent(g.group_id)}>
            <span className={'tile tint'+i%5}>{g.name[0]}</span>
            <div><strong>{g.name}</strong><div className="muted">Студентов в группе · {count}</div></div>
          </Link>
          <div className="actions">
            <Link className="btn" to={'/admin/disciplines?group='+encodeURIComponent(g.group_id)}>Преподаватели</Link>
            <button className="icon" title="Добавить студента" onClick={()=>edit({kind:'member',group:g})}><UserPlus/></button>
            <button className="icon" title="Переименовать" onClick={()=>edit({kind:'group',group:g})}><Pencil/></button>
            <button className="icon danger" disabled={busy || count>0} title={count?'Сначала переведите студентов':'Удалить группу'}
              onClick={()=>remove(g)}><Trash2/></button>
          </div>
        </section>;
      }) : <div className="empty">Группы не найдены</div> : visible.length ? visible.map((u,i)=>
        <section className="entry taskrow" key={u.user_id}>
          <span className={'tile tint'+i%5}>{u.full_name[0].toUpperCase()}</span>
          <div className="grow"><strong>{u.full_name}</strong>{u.full_name!==u.username && <div className="muted account-name">{u.username}</div>}</div>
          <div className="meta">{roles[u.role]}{!u.active && <strong className="danger"> · Вход закрыт</strong>}
            {u.role==='student' && <div className="muted">{u.group || 'Без группы'}</div>}
          </div>
          <button className="icon" title={'Изменить пользователя '+u.username}
            onClick={()=>edit({kind:'user',user:u})}><Pencil/></button>
        </section>) : <div className="empty">Пользователи не найдены</div>}
    {editor && <EditDialog editor={editor} groups={groups} users={users} selectedGroup={current}
      close={()=>edit(undefined)} saved={()=>{edit(undefined);setProblem('');reload();}}/>}
  </>;
}

function EditDialog({editor,users,groups,selectedGroup,close,saved}:{
  editor:Editor; users:Profile[]; groups:StudyGroup[]; selectedGroup?:StudyGroup; close:()=>void; saved:()=>void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const profile = useProfile();
  const user = editor.kind==='user' ? editor.user : undefined;
  const self = profile.user_id===user?.user_id;
  const [role,setRole] = useState<Role>(user?.role || 'student');
  const [busy,setBusy] = useState(false);
  const [error,setError] = useState('');
  useEffect(()=>{dialog.current?.showModal();},[]);
  const title = editor.kind==='group' ? (editor.group?'Переименовать группу':'Новая группа') :
    editor.kind==='member' ? 'Добавить студента' : user ? 'Изменить пользователя' : 'Новый пользователь';
  const candidates = editor.kind==='member'
    ? users.filter(u=>u.role==='student' && u.active && u.group_id!==editor.group.group_id) : [];

  async function submit(event:FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const value = (key:string) => String(data.get(key) || '').trim();
    setBusy(true);
    setError('');
    try {
      if (editor.kind==='group') await saveGroup(value('name'),editor.group?.group_id);
      else if (editor.kind==='member') {
        const student = candidates.find(u=>u.user_id===value('student'));
        if (!student) throw new Error('Выберите студента');
        if (student.group && !confirm('Перевести «'+student.full_name+'» из «'+student.group+'» в «'+editor.group.name+'»?')) return;
        await saveUser({group_id:editor.group.group_id}, student.user_id);
      } else {
        const password = String(data.get('password') || '');
        await saveUser({username:value('username'),full_name:value('full_name'),role,
          group_id:role==='student' ? value('group_id') || null : null,
          ...(password ? {password} : {}), ...(user && !self ? {active:data.has('active')} : {})}, user?.user_id);
        if (self) await restoreSession();
      }
      saved();
    } catch(e) {setError(message(e));}
    finally {setBusy(false);}
  }
  return <dialog ref={dialog} onCancel={close}>
    <form className="stack" onSubmit={submit}>
      <div className="row"><h2>{title}</h2><button className="icon" type="button" aria-label="Закрыть" onClick={close}><X/></button></div>
      {editor.kind==='group' ? <label>Название группы
        <input name="name" required maxLength={200} defaultValue={editor.group?.name}/></label> :
        editor.kind==='member' ? <>
          <strong>{editor.group.name}</strong>
          {candidates.length ? <label>Студент<select name="student" required defaultValue="">
            <option value="" disabled>Выберите студента</option>
            {candidates.map(u=><option key={u.user_id} value={u.user_id}>{u.full_name} ({u.username}) · {u.group || 'Без группы'}</option>)}
          </select></label> : <p>Нет доступных студентов. Создайте аккаунт в разделе «Пользователи».</p>}
        </> : <>
          <label>ФИО<input required maxLength={200} name="full_name" defaultValue={user?.full_name}/></label>
          <label>Логин<input required name="username" autoComplete="off" maxLength={100} defaultValue={user?.username}/></label>
          <label>Роль<select disabled={self} value={role} onChange={e=>setRole(e.target.value as Role)}>
            {Object.entries(roles).map(([key,name])=><option key={key} value={key}>{name}</option>)}
          </select></label>
          {role==='student' && <label>Учебная группа<select name="group_id" defaultValue={user?.group_id ?? selectedGroup?.group_id ?? ''}>
            <option value="">Без группы</option>
            {groups.map(g=><option key={g.group_id} value={g.group_id}>{g.name}</option>)}
          </select></label>}
          <label>{user?'Новый пароль':'Пароль'}<input name="password" type="password" autoComplete="new-password"
            required={!user} minLength={8} maxLength={256} placeholder="Минимум 8 символов"/></label>
          {user && <div className="muted">Оставьте поле пустым, чтобы сохранить пароль. Смена пароля завершит все сеансы пользователя.</div>}
          {user && !self && <label className="check"><input type="checkbox" name="active" defaultChecked={user.active}/>Разрешить вход</label>}
        </>}
      {error && <div role="alert">{error}</div>}
      <button className="primary" disabled={busy || (editor.kind==='member' && !candidates.length)}>
        {busy?'Сохраняем…':'Сохранить'}</button>
    </form>
  </dialog>;
}
