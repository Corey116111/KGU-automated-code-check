export const groupsPath = '/teacher/groups';

export function groupPath(group: string, subject = '') {
  const path = groupsPath + '/' + encodeURIComponent(group);
  return subject ? path + '?' + new URLSearchParams({discipline: subject}) : path;
}

export function studentPath(group: string, student: string, subject = '') {
  const path = groupPath(group) + '/students/' + encodeURIComponent(student);
  return subject ? path + '?' + new URLSearchParams({discipline: subject}) : path;
}

export function attemptsPath(group: string, subject: string, student?: string, task?: string) {
  const params = new URLSearchParams({group});
  if (subject) params.set('discipline', subject);
  if (student) params.set('student', student);
  if (task) params.set('task', task);
  return '/history?' + params;
}
