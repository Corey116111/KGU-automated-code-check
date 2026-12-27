import { FormEvent, useState } from 'react';
import { ArrowRight, Eye, EyeOff } from 'lucide-react';
import { login, message } from '../api/client';

export default function LoginPage() {
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [visible, setVisible] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setBusy(true);
    setError('');
    try {
      await login(String(form.get('username')).trim(), String(form.get('password')));
    } catch (e) {
      setError(message(e));
      setBusy(false);
    }
  }

  return <div className="signin">
    <main>
      <div className="brand"><i/>Костромской государственный университет</div>
      <h1>Вход в практикум</h1>
      <form className="stack" onSubmit={submit}>
        <label>Логин
          <input name="username" autoComplete="username" required maxLength={100} autoFocus/>
        </label>
        <div>
          <label htmlFor="password">Пароль</label>
          <div className="password">
            <input id="password" type={visible ? 'text' : 'password'} name="password"
              autoComplete="current-password" required maxLength={256}/>
            <button type="button" className="icon" aria-label={visible ? 'Скрыть пароль' : 'Показать пароль'}
              onClick={() => setVisible(!visible)}>{visible ? <EyeOff/> : <Eye/>}</button>
          </div>
        </div>
        {error && <p role="alert">{error}</p>}
        <button className="primary" disabled={busy}>{busy ? 'Входим…' : 'Войти'}<ArrowRight/></button>
      </form>
    </main>
  </div>;
}
