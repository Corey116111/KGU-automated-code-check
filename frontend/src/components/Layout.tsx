import { useEffect, useRef, useState } from 'react';
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { BookOpen, ChevronDown, CircleHelp, CodeXml, Files, History, Menu, PanelLeftClose, PanelLeftOpen, Plus, Search, X, GraduationCap, LibraryBig } from 'lucide-react';
import { useProfile } from '../store/useStore';
import { Users, Contact } from 'lucide-react';
import { logout, message } from '../api/client';

export default function Layout() {
  const {username, user_id, role, group, full_name} = useProfile();
  const teacher = role === 'teacher';
  const admin = role === 'admin';
  const title = admin ? 'Администратор' : teacher ? 'Преподаватель' : 'Студент';
  const home = admin ? '/admin/users' : teacher ? '/teacher' : '/tasks';
  const searchLabel = admin ? 'Найти пользователя…' : 'Найти задание…';
  const historyTitle = teacher ? 'Решения студентов' : 'Мои решения';
  const [error,setError] = useState('');
  const {pathname} = useLocation();
  const inGroups = pathname.startsWith('/teacher/groups');
  const navigate = useNavigate();
  const [small, collapse] = useState(false);
  const [mobile, show] = useState(false);
  const search = useRef<HTMLInputElement>(null);
  const profile = useRef<HTMLDialogElement>(null);
  const help = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    function focus(e: KeyboardEvent) {
      if (e.key === '/' && !['INPUT','TEXTAREA','SELECT'].includes(document.activeElement?.tagName || '')) {
        e.preventDefault();
        search.current?.focus();
      }
    }
    window.addEventListener('keydown', focus);
    return () => window.removeEventListener('keydown', focus);
  }, []);
  return <div className={'shell' + (small ? ' small' : '') + (mobile ? ' open' : '')}>
    <header>
      <button className="mobile icon" aria-label="Меню" onClick={() => show(!mobile)}><Menu /></button>
      <Link to="/" className="brand"><i />КГУ</Link>
      <form className="quick" onSubmit={e => {
        e.preventDefault();
        navigate(home + '?q=' + encodeURIComponent(search.current!.value.trim()));
        search.current!.value = '';
      }}>
        <Search/><input ref={search} aria-label={searchLabel} placeholder={searchLabel} /><kbd>/</kbd>
      </form>
      <div className="actions">
        {teacher && <Link className="icon" title="Создать задание" to="/constructor"><Plus/></Link>}
        {!admin && <Link className="icon" title={historyTitle} to="/history"><History/></Link>}
        <button className="avatar" title="Профиль практикума" onClick={() => profile.current?.showModal()}>{username.slice(0,2).toUpperCase()}</button>
      </div>
    </header>
    {mobile && <button className="shade" aria-label="Закрыть меню" onClick={() => show(false)}/>}
    <aside onClick={() => show(false)}>
      <b className="caption">{title}</b>
      <button className="group" title={group || username} onClick={() => profile.current?.showModal()}><span className="tile">{(group || username)[0].toUpperCase()}</span><span>{group || username}</span><ChevronDown/></button>
      <nav>
        {admin ? <>
          <NavLink to="/admin/users" title="Пользователи"><Contact/><span>Пользователи</span></NavLink>
          <NavLink to="/admin/groups" title="Учебные группы"><Users/><span>Учебные группы</span></NavLink>
          <NavLink to="/admin/disciplines" title="Дисциплины"><BookOpen/><span>Дисциплины</span></NavLink>
        </> : teacher ? <>
          <NavLink to="/teacher/groups" title="Мои группы"><Users/><span>Мои группы</span></NavLink>
          <NavLink to="/teacher/journal" title="Журнал"><BookOpen/><span>Журнал</span></NavLink>
          <NavLink end to="/teacher" title="Банк заданий"><LibraryBig/><span>Банк заданий</span></NavLink>
          <NavLink to="/constructor" title="Создать задание"><Files/><span>Создать задание</span></NavLink>
        </> : <>
          <NavLink to="/tasks" title="Задания" className={() => pathname.startsWith('/task') ? 'active' : ''}><CodeXml/><span>Задания</span></NavLink>
          <NavLink to="/grades" title="Моя успеваемость"><BookOpen/><span>Моя успеваемость</span></NavLink>
        </>}
        {!admin && <NavLink to="/history" title={historyTitle}><History/><span>{historyTitle}</span></NavLink>}
      </nav>
      <div className="bottom">
        <button onClick={() => help.current?.showModal()} title="Помощь"><CircleHelp/><span>Помощь</span></button>
        <button className="collapse" onClick={() => collapse(!small)} title="Переключить панель">{small ? <PanelLeftOpen/> : <PanelLeftClose/>}<span>Свернуть панель</span></button>
      </div>
    </aside>
    <main>
      <div className="crumb"><GraduationCap/>Костромской государственный университет <span>/</span>
        {inGroups ? <Link to="/teacher/groups">Мои группы</Link> :
          <Link to={home}>{admin ? 'Администрирование' : teacher ? 'Банк заданий' : group || 'Задания'}</Link>}
      </div>
      <article key={user_id + pathname}><Outlet /></article>
    </main>
    <dialog ref={profile}>
      <div className="stack">
        <div className="row"><h2>{username}</h2><button type="button" className="icon" aria-label="Закрыть" onClick={() => profile.current?.close()}><X/></button></div>
        <p className="account-name">{full_name!==title && full_name!==username && full_name+' · '}{title} · ID {user_id}{group && ' · ' + group}</p>
        {error && <p role="alert">{error}</p>}
        <button onClick={() => logout().catch(e => setError(message(e)))}>Выйти</button>
      </div>
    </dialog>
    <dialog ref={help}><div className="row"><h2><BookOpen/> Практикум КГУ</h2><button className="icon" onClick={() => help.current?.close()} aria-label="Закрыть"><X/></button></div>
      {admin ? <p>Создайте группу и добавьте в неё студентов. В разделе «Дисциплины» создайте предмет и закрепите преподавателя за группой по этому предмету.</p>
        : teacher ? <p>В разделе «Мои группы» выберите группу, дисциплину или студента, чтобы увидеть решения ваших заданий. В банке заданий можно назначить работу всей группе или одному студенту.</p>
        : <p>Откройте задание и выберите язык. «Запустить» выполняет код на вашем вводе. «Отправить» проверяет решение на всех тестах и сохраняет отчёт.</p>}
    </dialog>
  </div>;
}
