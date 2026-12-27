export type Example = { test_id?: number; input_data: string; expected_output: string; is_public: boolean; comment?: string | null };
export type Assignment = { kind: 'student' | 'group'; target: string; deadline: string };
export type Language = { code: string; name: string };
export interface Task {
  task_id: string;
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
export type Draft = Omit<Task, 'task_id' | 'test_count' | 'allowed_languages' | 'assignments'> & {language_codes: string[]};
export interface Output {
  verdict: string;
  time_ms: number | null;
  memory_kb: number | null;
  stdout: string | null;
  stderr: string | null;
}
export interface Summary {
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
export type Profile = {user_id: string; username: string} & (
  {role: 'student'; group: string} | {role: 'teacher'; group: null}
);
