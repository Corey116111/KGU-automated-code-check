import { useEffect, useRef, useState } from 'react';
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { BookOpen, ChevronDown, CircleHelp, CodeXml, Files, History, Menu, PanelLeftClose, PanelLeftOpen, Plus, Search, X, GraduationCap, LibraryBig } from 'lucide-react';
import { useStore } from '../store/useStore';

export default function Layout() {
  const {student, group, change} = useStore();
  const {pathname} = useLocation();
  const navigate = useNavigate();
  const [small, collapse] = useState(false);
  const [mobile, show] = useState(false);
  const search = useRef<HTMLInputElement>(null);
  const profile = useRef<HTMLDialogElement>(null);
  const help = useRef<HTMLDialogElement>(null);
  const bank = ['/teacher','/constructor'].includes(pathname) || pathname.endsWith('/edit');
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
        navigate((bank ? '/teacher' : '/tasks') + '?q=' + encodeURIComponent(search.current!.value.trim()));
        search.current!.value = '';
      }}>
        <Search/><input ref={search} aria-label="Поиск заданий" placeholder="Найти задание…" /><kbd>/</kbd>
      </form>
      <div className="actions">
        <Link className="icon" title="Создать задание" to="/constructor"><Plus/></Link>
        <Link className="icon" title="Мои решения" to="/history"><History/></Link>
        <button className="avatar" title="Профиль практикума" onClick={() => profile.current?.showModal()}>{student.slice(0,2).toUpperCase()}</button>
      </div>
    </header>
    {mobile && <button className="shade" aria-label="Закрыть меню" onClick={() => show(false)}/>}
    <aside onClick={() => show(false)}>
      <b className="caption">Учебная группа</b>
      <button className="group" title={group} onClick={() => profile.current?.showModal()}><span className="tile">{group[0]}</span><span>{group}</span><ChevronDown/></button>
      <nav>
        <NavLink to="/tasks" title="Задания" className={() => !bank && (pathname==='/' || pathname.startsWith('/task')) ? 'active' : ''}><CodeXml/><span>Задания</span></NavLink>
        <NavLink to="/history" title="Мои решения"><History/><span>Мои решения</span></NavLink>
        <hr/><b className="caption">Преподавателю</b>
        <NavLink to="/teacher" title="Банк заданий"><LibraryBig/><span>Банк заданий</span></NavLink>
        <NavLink to="/constructor" title="Создать задание"><Files/><span>Создать задание</span></NavLink>
      </nav>
      <div className="bottom">
        <button onClick={() => help.current?.showModal()} title="Помощь"><CircleHelp/><span>Помощь</span></button>
        <button className="collapse" onClick={() => collapse(!small)} title="Переключить панель">{small ? <PanelLeftOpen/> : <PanelLeftClose/>}<span>Свернуть панель</span></button>
      </div>
    </aside>
    <main>
      <div className="crumb"><GraduationCap/>Костромской государственный университет <span>/</span> <Link to={bank ? '/teacher' : '/'}>{bank ? 'Банк заданий' : group}</Link></div>
      <article key={[student,group,pathname].join('/')}><Outlet /></article>
    </main>
    <dialog ref={profile}>
      <form className="stack" onSubmit={e => {
        e.preventDefault();
        const data = new FormData(e.currentTarget);
        change({student: String(data.get('student')).trim(), group: String(data.get('group')).trim()});
        profile.current?.close();
      }}>
        <div className="row"><h2>Локальный профиль</h2><button type="button" className="icon" aria-label="Закрыть" onClick={() => profile.current?.close()}><X/></button></div>
        <label>Идентификатор студента<input name="student" defaultValue={student} required pattern=".*\S.*" maxLength={200}/></label>
        <label>Учебная группа<input name="group" defaultValue={group} required pattern=".*\S.*" maxLength={200}/></label>
        <button className="primary">Применить</button>
      </form>
    </dialog>
    <dialog ref={help}><div className="row"><h2><BookOpen/> Практикум КГУ</h2><button className="icon" onClick={() => help.current?.close()} aria-label="Закрыть"><X/></button></div>
      <p>Откройте задание и выберите язык. «Запустить» выполняет код на вашем вводе. «Отправить» проверяет решение на всех тестах и сохраняет отчёт.</p>
      <p>В банке преподаватель может назначить задание группе или студенту. Для просмотра назначений выберите соответствующий локальный профиль по значку справа вверху.</p>
    </dialog>
  </div>;
}
