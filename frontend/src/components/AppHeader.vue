<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const authStore = useAuthStore()
const router = useRouter()
const profileMenu = ref()

const navigationByRole = {
  student: [
    { label: 'Перейти к заданиям', icon: 'pi pi-arrow-right' },
    { label: 'Открыть мой журнал', icon: 'pi pi-book' },
    { label: 'История решений', icon: 'pi pi-history' },
  ],
  teacher: [
    { label: 'Создать задание', icon: 'pi pi-plus' },
    { label: 'Открыть журнал', icon: 'pi pi-book' },
    { label: 'Управление заданиями', icon: 'pi pi-sliders-h' },
  ],
  admin: [
    { label: 'Пользователи', icon: 'pi pi-user' },
    { label: 'Группы', icon: 'pi pi-users' },
    { label: 'Дисциплины', icon: 'pi pi-book' },
    { label: 'Назначения', icon: 'pi pi-link' },
  ],
}

const navigationItems = computed(() => [
  { label: 'Главная', icon: 'pi pi-home', active: true },
  ...(navigationByRole[authStore.user?.role] || []),
])

const handleLogout = async () => {
  try {
    await authStore.logout()
  } finally {
    await router.replace({ name: 'login' })
  }
}

const profileMenuItems = [
  {
    label: 'Выйти',
    icon: 'pi pi-sign-out',
    class: 'logout-item',
    command: handleLogout,
  },
]

const toggleProfileMenu = (event) => {
  profileMenu.value?.toggle(event)
}
</script>

<template>
  <header class="site-header">
    <BrandLogo />

    <div v-if="authStore.isAuthenticated" class="header-tools">
      <nav class="role-navigation" aria-label="Разделы dashboard">
        <Button
          v-for="item in navigationItems"
          :key="item.label"
          class="header-action"
          :class="{ active: item.active }"
          :label="item.label"
          :icon="item.icon"
          :aria-label="item.label"
          text
          rounded
          type="button"
        />
      </nav>
      <Button class="header-action" icon="pi pi-bell" text rounded aria-label="Уведомления" />
      <Button class="header-action" icon="pi pi-cog" text rounded aria-label="Настройки" />

      <button
        class="avatar-trigger"
        type="button"
        aria-label="Открыть меню профиля"
        aria-haspopup="true"
        @click="toggleProfileMenu"
      >
        <Avatar class="header-avatar" label="К" shape="circle" />
      </button>
      <Menu ref="profileMenu" :model="profileMenuItems" popup />
    </div>
  </header>
</template>
