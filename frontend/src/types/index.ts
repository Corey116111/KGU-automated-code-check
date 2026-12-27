export type Example = { test_id?: number; input_data: string; expected_output: string; is_public: boolean; comment?: string | null };
export type Assignment = { kind: 'student' | 'group'; target: string; deadline: string };
export type Language = { code: string; name: string };
export interface Task {
  task_id: string;
  teacher_id: string;
  discipline_id: string;
  discipline_name: string;
  title: string;
  topic: string;
  difficulty: string;
  description: string;
  time_limit: number;
  memory_limit: number;
  archived: boolean;
  test_cases: Example[];
  test_count: number;
  allowed_languages: Language[];
  assignments: Assignment[];
}
export type Draft = Omit<Task, 'task_id' | 'teacher_id' | 'discipline_name' | 'test_count' | 'allowed_languages' | 'assignments'> & {language_codes: string[]};
export interface Output {
  verdict: string;
  time_ms: number | null;
  memory_kb: number | null;
  stdout: string | null;
  stderr: string | null;
}
export interface Summary {
  group_id: string;
  discipline_id: string;
  teacher_id: string;
  submission_id: string;
  student_id: string;
  task_id: string;
  task_title: string | null;
  language_code: string;
  status: 'pending' | 'running' | 'done' | 'error';
  verdict: string | null;
  created_at: string;
  total: number | null;
  appeal: string | null;
}
export interface Submission extends Summary {
  source_code: string;
  results: (Output & Omit<Example, 'test_id' | 'input_data' | 'expected_output'> & {
    test_id: number;
    input_data: string | null;
    expected_output: string | null;
  })[];
}
export type Role = 'student' | 'teacher' | 'admin';
export type Profile = {
  user_id: string; username: string; full_name: string; role: Role;
  group_id: string | null; group: string | null; active: boolean;
};
export type StudyGroup = {group_id: string; name: string};
export type Discipline = {discipline_id:string; name:string};
export type Teaching = {id:string; teacher_id:string; group_id:string; discipline_id:string};
export type Directory = {
  disciplines: Discipline[];
  teaching: Teaching[];
  groups: StudyGroup[];
  students: Pick<Profile,'user_id'|'username'|'full_name'|'group_id'>[];
};
