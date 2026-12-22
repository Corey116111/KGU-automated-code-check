import { lazy, Suspense } from 'react';
import { Navigate, Routes, Route } from 'react-router-dom';
import Layout from './components/Layout';
import StudentDashboard from './pages/StudentDashboard';
import TaskPage from './pages/TaskPage';
import TaskConstructor from './pages/TaskConstructor';
import History from './pages/History';
import Report from './components/VerdictPanel';
import AntiCheatPage from './pages/AntiCheatPage';

const AnalyticsPage = lazy(() => import('./pages/AnalyticsPage'));

export default function App() {
  return <Routes>
    <Route path="/" element={<Layout />}>
      <Route index element={<StudentDashboard />} />
      <Route path="tasks" element={<StudentDashboard />} />
      <Route path="test-zone" element={<Navigate to="/tasks" replace />} />
      <Route path="task/:id" element={<TaskPage />} />
      <Route path="task/:id/edit" element={<TaskConstructor />} />
      <Route path="teacher" element={<StudentDashboard bank />} />
      <Route path="constructor" element={<TaskConstructor />} />
      <Route path="history" element={<History />} />
      <Route path="history/:id" element={<Report />} />
      <Route path="anticheat" element={<AntiCheatPage />} />
      <Route path="analytics" element={
        <Suspense fallback={<p role="status">Загружаем аналитику…</p>}>
          <AnalyticsPage />
        </Suspense>
      } />
    </Route>
  </Routes>;
}
