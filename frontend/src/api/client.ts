import axios from 'axios';
import { useEffect, useState } from 'react';
import { useStore } from '../store/useStore';
import type { Assignment, Draft, Language, Output, Submission, Summary, Task } from '../types';

const api = axios.create({ baseURL: '/api', timeout: 15000 });
const teacher = { headers: { 'X-Mode': 'teacher' } };
function profile() {
  const {student, group} = useStore.getState();
  return {student, group};
}

export function message(e: unknown) {
  if (axios.isAxiosError(e)) {
    const detail = e.response?.data?.detail;
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail)) return 'Проверьте обязательные поля, лимиты и заполнение тестов.';
    return 'Сервис недоступен. Повторите попытку позже.';
  }
  return e instanceof Error ? e.message : 'Не удалось выполнить действие.';
}

export function useData<T>(get: () => Promise<T>, key = '') {
  const [data, setData] = useState<T>();
  const [error, setError] = useState('');
  const [revision, update] = useState(0);
  useEffect(() => {
    let current = true;
    setError('');
    get().then(value => { if (current) setData(value); })
      .catch(e => { if (current) setError(message(e)); });
    return () => { current = false; };
  }, [key, revision]);
  return {data, error, reload: () => update(n => n + 1)};
}

export const tasks = async (bank = false) =>
  (await api.get<Task[]>('/tasks', bank ? teacher : {params: profile()})).data;
export const task = async (id: string, bank = false) =>
  (await api.get<Task>('/tasks/' + id, bank ? teacher : {params: profile()})).data;
export const languages = async () => (await api.get<Language[]>('/tasks/languages')).data;
export const save = async (draft: Draft, id?: string) => id
  ? (await api.patch<Task>('/tasks/' + id + '/edit', draft, teacher)).data
  : (await api.post<Task>('/tasks', draft, teacher)).data;
export const archive = (t: Task) => api.patch('/tasks/' + t.task_id + '/edit', {archived: !t.archived}, teacher);
export const remove = (id: string) => api.delete('/tasks/' + id, teacher);
export const assign = (id: string, value: Assignment) => api.post('/tasks/' + id + '/assignments', value, teacher);
export const loadBank = async (items: Draft[], copies: boolean) =>
  (await api.post<{created:number; skipped:number}>('/tasks/import', items, {...teacher, params:{copies}})).data;

export function toDraft(t: Task, all: Language[]): Draft {
  const {title, topic, difficulty, description, time_limit, memory_limit, archived, test_cases} = t;
  return {title, topic, difficulty, description, time_limit, memory_limit, archived, test_cases,
    language_codes: (t.allowed_languages.length ? t.allowed_languages : all).map(l => l.code)};
}
export function solution(task_id: string, language_code: string, source_code: string) {
  return {task_id, language_code, source_code, student_id: profile().student, group: profile().group};
}
export const run = async (body: ReturnType<typeof solution>, stdin: string) =>
  (await api.post<Output>('/submissions/run', {...body, stdin}, {timeout: 95000})).data;
export const submit = async (body: ReturnType<typeof solution>) =>
  (await api.post<Submission>('/submissions', body)).data;
export const history = async (task_id?: string) =>
  (await api.get<Summary[]>('/submissions', {params: {student_id: profile().student, task_id}})).data;
export const report = async (id: string) =>
  (await api.get<Submission>('/submissions/' + id, {params: {student_id: profile().student}})).data;
export const appeal = async (id: string, comment: string) =>
  api.post('/submissions/' + id + '/appeal', {comment}, {params: {student_id: profile().student}});
export function deadline(t: Task) {
  return Math.max(0, ...t.assignments.map(a => Date.parse(a.deadline)));
}
export function date(value: number | string) {
  return new Date(value).toLocaleString('ru-RU', {day:'2-digit', month:'short', year:'numeric', hour:'2-digit', minute:'2-digit'});
}
export const difficulty: Record<string,string> = {Easy:'Лёгкая', Medium:'Средняя', Hard:'Сложная'};
