
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'
import { initializeTheme } from './stores/theme'
import './assets/styles/main.css'

initializeTheme()

createApp(App)
  .use(createPinia())
  .use(router)
  .mount('#app')
