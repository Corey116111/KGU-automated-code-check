import './assets/main.css'

import { createApp } from 'vue'
import { createPinia } from 'pinia'

import App from './App.vue'
import router from './router'

import PrimeVue from 'primevue/config'
import Lara from '@primeuix/themes/lara'
// import Aura from '@primeuix/themes/aura'
// import Nora from '@primeuix/themes/nora'
// import Material from '@primeuix/themes/material'
import 'primeicons/primeicons.css'

const app = createApp(App)

app.use(createPinia())
app.use(router)
app.use(PrimeVue, {
  theme: {
    preset: Lara
  }
})

app.mount('#app')
