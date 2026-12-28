<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const authStore = useAuthStore()
const router = useRouter()
const profileMenu = ref()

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

<style scoped>
.site-header {
  display: flex;
  grid-column: 1 / -1;
  align-items: center;
  position: sticky;
  z-index: 100;
  top: 0;
  min-height: 84px;
  width: 100%;
  padding: 0 3.25rem 0 4.5rem;
  border: 1px solid #dfe5ee;
  border-radius: 12px;
  background: #ffffff;
  color: #111827;
  box-shadow: 0 1px 2px rgb(15 23 42 / 3%);
}

.brand {
  display: inline-flex;
  align-items: center;
  gap: 0.65rem;
  flex: 0 0 auto;
  color: #14213d;
  font-size: 1.1rem;
  font-weight: 700;
  letter-spacing: -0.02em;
  text-decoration: none;
}

.brand-code {
  display: inline-flex;
  align-items: center;
  min-height: 34px;
  padding: 0.17rem 0.46rem;
  border: 4px solid #2563eb;
  border-radius: 6px;
  color: #14213d;
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 2.88rem;
  font-weight: 700;
  letter-spacing: -0.08em;
  line-height: 1;
}

.brand-kgu {
  color: #2563eb;
  font-size: 1.5rem;
  font-weight: 800;
  letter-spacing: 0.02em;
  text-transform: uppercase;
}

.main-navigation,
.header-tools {
  display: flex;
  align-items: center;
}

.main-navigation {
  gap: 0.78rem;
  margin-left: 2.7rem;
}

.header-tools {
  gap: 0.95rem;
  margin-left: auto;
}

.avatar-trigger {
  display: inline-flex;
  padding: 0;
  border: 0;
  border-radius: 50%;
  background: transparent;
  cursor: pointer;
}

.avatar-trigger:focus-visible {
  outline: 2px solid #2563eb;
  outline-offset: 3px;
}

:deep(.logout-item .p-menu-item-link),
:deep(.logout-item .p-menu-item-icon) {
  color: #dc2626;
}

:deep(.header-action.p-button) {
  width: 2.2rem;
  height: 2.2rem;
  padding: 0;
  border-radius: 50%;
  color: #2563eb;
  transition:
    background-color 160ms ease,
    color 160ms ease;
}

:deep(.header-action.p-button:hover) {
  background: #e8faf5;
  color: #2563eb;
}

:deep(.header-action.p-button:focus-visible) {
  outline: 2px solid #2563eb;
  outline-offset: 3px;
}

:deep(.header-action .p-button-icon) {
  font-size: 1.08rem;
}

.availability {
  display: inline-flex;
  align-items: center;
  gap: 0.42rem;
  min-height: 2rem;
  padding: 0 0.72rem;
  border-radius: 7px;
  background: #effcf5;
  color: #00a66f;
  font-size: 0.9rem;
  font-weight: 600;
  white-space: nowrap;
}

.availability-dot {
  width: 0.42rem;
  height: 0.42rem;
  border-radius: 50%;
  background: currentColor;
}

:deep(.header-avatar.p-avatar) {
  width: 2.15rem;
  height: 2.15rem;
  background: #14213d;
  color: #ffffff;
  font-size: 0.78rem;
  font-weight: 700;
}

@media (max-width: 760px) {
  .site-header {
    min-height: 72px;
    padding: 0 1rem;
  }

  .brand {
    gap: 0.35rem;
  }

  .brand-code {
    min-height: 30px;
    padding: 0 0.35rem;
    font-size: 0.72rem;
  }

  .brand-kgu {
    font-size: 0.95rem;
  }

  .main-navigation {
    gap: 0.2rem;
    margin-left: 0.7rem;
  }

  .main-navigation .header-action:nth-child(n + 4),
  .header-tools .header-action:first-child,
  .availability {
    display: none;
  }

  .header-tools {
    gap: 0.2rem;
  }
}

@media (prefers-reduced-motion: reduce) {
  :deep(.header-action.p-button) {
    transition: none;
  }
}
</style>
