import { createRouter, createWebHistory } from 'vue-router'
import Login from './components/Login.vue'
import Layout from './components/Layout.vue'
import MaterialFill from './components/MaterialFill.vue'
import Admin from './components/Admin.vue'
import StudentArchive from './components/StudentArchive.vue'

const routes = [
  { 
    path: '/', 
    redirect: '/login' 
  },
  { 
    path: '/login', 
    component: Login 
  },
  {
    path: '/layout',
    component: Layout,
    children: [
      { 
        path: 'fill', 
        component: MaterialFill 
      },
      { 
        path: 'admin', 
        component: Admin 
      },
      { 
        path: 'archive', 
        component: StudentArchive 
      }
    ]
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router