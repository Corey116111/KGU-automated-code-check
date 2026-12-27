import { lazy, Suspense, useEffect, useState } from 'react';
import { Navigate, Routes, Route } from 'react-router-dom';
import Layout from './components/Layout';
import StudentDashboard from './pages/StudentDashboard';
import TaskPage from './pages/TaskPage';
import TaskConstructor from './pages/TaskConstructor';
import History from './pages/History';
import Report from './components/VerdictPanel';
import AntiCheatPage from './pages/AntiCheatPage';
import LoginPage from './pages/LoginPage';
import AdminPage from './pages/AdminPage';
import TeachingPage from './pages/TeachingPage';
import MyGroups from './pages/MyGroups';
import JournalPage from './pages/JournalPage';
import MyGrades from './pages/MyGrades';
import { useStore } from './store/useStore';
import { message, restoreSession } from './api/client';

const AnalyticsPage = lazy(() => import('./pages/AnalyticsPage'));

export default function App() {
  const profile = useStore(s => s.profile);
  const [error,setError] = useState('');
  useEffect(() => {
    restoreSession().catch(e => setError(message(e)));
  }, []);
  if (profile === undefined) return <div className="signin">
    {error ? <div className="stack"><p role="alert">{error}</p>
      <button onClick={() => window.location.reload()}>Повторить</button></div> : 'Проверяем сессию…'}
  </div>;
  if (!profile) return <Routes>
    <Route path="/login" element={<LoginPage/>}/>
    <Route path="*" element={<Navigate to="/login" replace/>}/>
  </Routes>;
  const teacher = profile.role === 'teacher';
  const admin = profile.role === 'admin';
  return <Routes>
    <Route path="/" element={<Layout />}>
      {admin ? <>
        <Route path="admin/users" element={<AdminPage/>} />
        <Route path="admin/groups" element={<AdminPage groupsTab/>} />
        <Route path="admin/disciplines" element={<TeachingPage/>} />
      </> : teacher ? <>
        <Route path="task/:id/edit" element={<TaskConstructor />} />
        <Route path="teacher" element={<StudentDashboard bank />} />
        <Route path="teacher/groups" element={<MyGroups/>} />
        <Route path="teacher/groups/:groupId" element={<MyGroups/>} />
        <Route path="teacher/groups/:groupId/students/:studentId" element={<MyGroups/>} />
        <Route path="teacher/journal" element={<JournalPage/>} />
        <Route path="constructor" element={<TaskConstructor />} />
        <Route path="anticheat" element={<AntiCheatPage />} />
        <Route path="analytics" element={
          <Suspense fallback={<p role="status">Загружаем аналитику…</p>}>
            <AnalyticsPage />
          </Suspense>
        } />
      </> : <>
        <Route path="tasks" element={<StudentDashboard />} />
        <Route path="grades" element={<MyGrades />} />
        <Route path="task/:id" element={<TaskPage />} />
      </>}
      {!admin && <>
        <Route path="history" element={<History />} />
        <Route path="history/:id" element={<Report />} />
      </>}
      <Route path="*" element={<Navigate to={admin ? '/admin/users' : teacher ? '/teacher' : '/tasks'} replace/>} />
    </Route>
  </Routes>;
}
