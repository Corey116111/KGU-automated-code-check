import axios from 'axios';
import { useEffect, useState } from 'react';
import { useStore } from '../store/useStore';
import type { Journal, JournalRules, MyCourse } from '../types';
import type { Assignment, Directory, Discipline, Draft, Language, Output, Profile, StudyGroup, Submission, Summary, Task, Teaching } from '../types';

const api = axios.create({ baseURL: '/api', timeout: 15000 });
api.interceptors.response.use(undefined, error => {
  if (error.response?.status === 401 && error.config?.url !== '/auth/login') {
    useStore.setState({profile:null});
  }
  return Promise.reject(error);
});

const authEvents = new BroadcastChannel('kgu-auth');
authEvents.onmessage = () => window.location.reload();

export async function restoreSession() {
  const {data} = await api.get<Profile>('/auth/me');
  useStore.setState({profile:data});
}

export async function login(username:string, password:string) {
  const {data} = await api.post<Profile>('/auth/login', {username,password});
  useStore.setState({profile:data});
  authEvents.postMessage('login');
}

export async function logout() {
  await api.post('/auth/logout');
  useStore.setState({profile:null});
  authEvents.postMessage('logout');
}

export function message(e: unknown) {
  if (axios.isAxiosError(e)) {
    const detail = e.response?.data?.detail;
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail)) return 'Проверьте заполнение полей и допустимую длину значений.';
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

export const directory = async (discipline_id?:string) =>
  (await api.get<Directory>('/directory', {params:{discipline_id}})).data;
export interface GroupTask {
  task_id: string;
  title: string;
  archived: boolean;
  deadlines: Record<string, string>;
}
export const groupTasks = async (group_id: string, discipline_id: string) =>
  (await api.get<GroupTask[]>('/tasks/journal', {params:{group_id, discipline_id}})).data;
export const myJournal = async () => (await api.get<MyCourse[]>('/submissions/journal/me')).data;

export function journalApi(discipline_id: string, group_id: string) {
  const config = {params: {discipline_id, group_id}};
  const url = '/submissions/journal';
  return {
    load: async () => (await api.get<Journal>(url, config)).data,
    rules: (rules: JournalRules) => api.put(url + '/rules', rules, config),
    mark: (revision: number, student_id: string, task_id: string, value: number | null, comment: string | null) =>
      api.put(url + '/mark', {revision, student_id, task_id, value, comment}, config),
  };
}
export const disciplines = async () => (await api.get<Discipline[]>('/disciplines')).data;
export const saveDiscipline = (name:string, id?:string) => id
  ? api.patch('/disciplines/'+encodeURIComponent(id),{name}) : api.post('/disciplines',{name});
export const addTeaching = (link:Omit<Teaching,'id'>) => api.post('/teacher-groups',link);
export const removeTeaching = (id:string) => api.delete('/teacher-groups/'+encodeURIComponent(id));
export async function teachingPlan() {
  const [people, subjects, links] = await Promise.all([accounts(),disciplines(),api.get<Teaching[]>('/teacher-groups')]);
  return {...people, subjects, links:links.data, teachers:people.users.filter(u=>u.role==='teacher')};
}
export async function accounts() {
  const [users, groups] = await Promise.all([api.get<Profile[]>('/users'), api.get<StudyGroup[]>('/groups')]);
  return {users: users.data, groups: groups.data};
}
type UserFields = Partial<Omit<Profile,'user_id'|'group'>> & {password?:string};
export const saveUser = (fields:UserFields, id?:string) => id
  ? api.patch('/users/'+encodeURIComponent(id),fields) : api.post('/users',fields);
export const saveGroup = (name:string, id?:string) => id
  ? api.patch('/groups/'+encodeURIComponent(id),{name}) : api.post('/groups',{name});
export const deleteGroup = (id:string) => api.delete('/groups/'+encodeURIComponent(id));

export const tasks = async () => (await api.get<Task[]>('/tasks')).data;
export const task = async (id: string) => (await api.get<Task>('/tasks/' + id)).data;
export const languages = async () => (await api.get<Language[]>('/tasks/languages')).data;
export const save = async (draft: Draft, id?: string) => id
  ? (await api.patch<Task>('/tasks/' + id + '/edit', draft)).data
  : (await api.post<Task>('/tasks', draft)).data;
export const archive = (t: Task) => api.patch('/tasks/' + t.task_id + '/edit', {archived: !t.archived});
export const remove = (id: string) => api.delete('/tasks/' + id);
export const assign = (id: string, value: Assignment) => api.post('/tasks/' + id + '/assignments', value);
export const loadBank = async (items: Draft[], copies: boolean) =>
  (await api.post<{created:number; skipped:number}>('/tasks/import', items, {params:{copies}})).data;

export function toDraft(t: Task, all: Language[]): Draft {
  const {title, topic, difficulty, description, time_limit, memory_limit, archived, test_cases} = t;
  return {title, topic, difficulty, description, time_limit, memory_limit, archived, test_cases,discipline_id:t.discipline_id,
    language_codes: (t.allowed_languages.length ? t.allowed_languages : all).map(l => l.code)};
}
export function solution(task_id: string, language_code: string, source_code: string) {
  return {task_id, language_code, source_code};
}
export const run = async (body: ReturnType<typeof solution>, stdin: string) =>
  (await api.post<Output>('/submissions/run', {...body, stdin}, {timeout: 95000})).data;
export const submit = async (body: ReturnType<typeof solution>) =>
  (await api.post<Submission>('/submissions', body)).data;
export const history = async (task_id?: string,group_id?:string,discipline_id?:string,student_id?:string) =>
  (await api.get<Summary[]>('/submissions', {params: {task_id,group_id,discipline_id,student_id}})).data;
export const report = async (id: string) =>
  (await api.get<Submission>('/submissions/' + id)).data;
export const appeal = async (id: string, comment: string) =>
  api.post('/submissions/' + id + '/appeal', {comment});
export function deadline(t: Task) {
  return Math.max(0, ...t.assignments.map(a => Date.parse(a.deadline)));
}
export function date(value: number | string) {
  return new Date(value).toLocaleString('ru-RU', {day:'2-digit', month:'short', year:'numeric', hour:'2-digit', minute:'2-digit'});
}
export const difficulty: Record<string,string> = {Easy:'Лёгкая', Medium:'Средняя', Hard:'Сложная'};
