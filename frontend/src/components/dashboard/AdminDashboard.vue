<template>
  <section class="dashboard-grid admin-grid">
    <Card class="metric-card"
      ><template #content
        ><b>Количество пользователей</b><strong>1,248</strong
        ><small>1,080 студентов • 168 преподавателей</small></template
      ></Card
    >
    <Card class="metric-card"
      ><template #content
        ><b>Количество групп</b><strong>42</strong
        ><small>32 бакалавриата • 10 магистратур</small></template
      ></Card
    >
    <Card class="metric-card"
      ><template #content
        ><b>Количество дисциплин</b><strong>68</strong
        ><small>54 активных • 14 архивных</small></template
      ></Card
    >
    <Card class="metric-card"
      ><template #content
        ><b>Связи преподаватель-группа</b><strong>184</strong
        ><small>Назначено курсов и потоков</small></template
      ></Card
    >
    <Card class="actions-card"
      ><template #content>
        <Button label="Пользователи" icon="pi pi-user" class="primary" />
        <Button label="Группы" icon="pi pi-users" outlined />
        <Button label="Дисциплины" icon="pi pi-book" outlined />
        <Button label="Назначения" icon="pi pi-link" outlined /> </template
    ></Card>
    <Card class="results-card"
      ><template #title>Последние изменения и назначения</template
      ><template #content>
        <table>
          <thead>
            <tr>
              <th>Объект</th>
              <th>Действие</th>
              <th>Группа / дисциплина</th>
              <th>Администратор</th>
              <th>Время</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>Петров С. В.</td>
              <td>Назначена дисциплина</td>
              <td>Математический анализ (ИБ-21)</td>
              <td>Константин А.</td>
              <td>12:45</td>
            </tr>
            <tr>
              <td>Новая группа</td>
              <td>Создана группа</td>
              <td>ИБ-24</td>
              <td>Система</td>
              <td>11:15</td>
            </tr>
            <tr>
              <td>Иванов А. М.</td>
              <td>Добавлен пользователь</td>
              <td>Студент (ИБ-22)</td>
              <td>Константин А.</td>
              <td>10:30</td>
            </tr>
            <tr>
              <td>Архитектура ЭВМ</td>
              <td>Добавлена дисциплина</td>
              <td>Кафедра ИТ</td>
              <td>Константин А.</td>
              <td>Вчера</td>
            </tr>
          </tbody>
        </table>
      </template></Card
    >
    <Card class="deadlines-card"
      ><template #title>Связи преподаватель-группа</template
      ><template #content>
        <div class="deadline">
          <b>Математический анализ</b
          ><small>Петров С. В. → ИБ-21 • Лекции и практика (сегодня)</small>
        </div>
        <div class="deadline">
          <b>Базы данных</b><small>Смирнова О. И. → ИБ-22 • Лекции (вчера)</small>
        </div>
        <div class="deadline">
          <b>Программирование Python</b><small>Козлов А. П. → ИБ-23 • Практика (26 дек)</small>
        </div>
        <div class="deadline">
          <b>Дискретная математика</b><small>Васильев Д. Н. → ИБ-21 • Семинары (25 дек)</small>
        </div>
      </template></Card
    >
  </section>
</template>
